import datetime as dt
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

TOPICS = ["SIEM detection tuning", "SOAR playbooks", "XDR investigations",
          "PIM just-in-time privilege", "PAM session oversight",
          "SOC automation", "cybersecurity incident readiness"]
ANGLES = ["a failed handoff", "a noisy alert", "a missing log source",
          "a risky exception", "a rollback test", "a useful metric",
          "an approval bottleneck", "a tabletop exercise"]
LOG = Path("history.json")


def api(url, token, payload=None):
    if not token:
        raise ValueError("Missing API token")
    headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
    if url.endswith("/ugcPosts"):
        headers["X-Restli-Protocol-Version"] = "2.0.0"
    if "models.github.ai" in url:
        headers.update({"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
    data = json.dumps(payload).encode() if payload is not None else None
    with urlopen(Request(url, data, headers), timeout=45) as response:
        if url.endswith("/ugcPosts"):
            if response.status != 201:
                raise RuntimeError("Check LinkedIn before retrying")
            return response.headers.get("x-restli-id", "accepted")
        raw = response.read()
        if "models.github.ai" in url:
            print(response.status, response.headers.get("Content-Type"), len(raw), raw[:60] if len(raw) < 60 else "")
        return json.loads(raw)


def generate(day, history):
    topic = TOPICS[day.weekday()]
    angle = ANGLES[(day.toordinal() // 7) % len(ANGLES)]
    recent = [item["text"].splitlines()[0] for item in list(history.values())[-21:]]
    prompt = f"""Write a standalone plain text LinkedIn post for SOC practitioners
and managers on {topic}, exploring {angle}. Use a fresh concrete hypothetical
example, a practical defensive automation step, and a safeguard or tradeoff.
Use short paragraphs, 90 to 155 words and end with one specific question.
No hashtags, links, markdown, personal claims, statistics, news, vendor claims,
offensive instructions or secrets. Avoid these previous openings: {recent}"""
    result = api("https://models.github.ai/inference/chat/completions",
                 os.environ["GITHUB_TOKEN"],
                 {"stream": False, "model": os.getenv("MODEL") or "openai/gpt-4.1-mini",
                  "messages": [{"role": "user", "content": prompt}], "max_tokens": 450})
    choice = result["choices"][0]
    body = choice["message"]["content"].strip()
    if (choice["finish_reason"] != "stop" or not 60 <= len(body.split()) <= 200
            or not body.endswith("?") or re.search(r"https?:|www\.|[@#]|::", body, re.I)):
        raise ValueError("Draft failed format checks")
    return body + "\n\n#CyberSecurity #SecurityAutomation #" + (
        topic.split()[0] if day.weekday() < 6 else "IncidentResponse")


def save(history):
    LOG.write_text(json.dumps(history, indent=2, ensure_ascii=False) + "\n")
    for args in [["add", "history.json"], ["commit", "-m", "Update publication history"],
                 ["push", "origin", "HEAD:main"]]:
        subprocess.run(["git", *args], check=True)


def publish(token, member, text):
    share = {"shareCommentary": {"text": text}, "shareMediaCategory": "NONE"}
    return api("https://api.linkedin.com/v2/ugcPosts", token, {
        "author": "urn:li:person:" + member, "lifecycleState": "PUBLISHED",
        "specificContent": {"com.linkedin.ugc.ShareContent": share},
        "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"}})


def run(day, live):
    history = json.loads(LOG.read_text())
    key = day.isoformat()
    if key in history:
        print("Already reserved or posted today")
        return
    text = generate(day, history)
    normalize = lambda s: re.sub(r"\W", "", s.split("#")[0].casefold())
    if any(normalize(text) == normalize(row["text"]) for row in history.values()):
        raise ValueError("Duplicate draft")
    print(text, flush=True)
    if not live:
        return
    token = os.environ["LINKEDIN_TOKEN"]
    member = api("https://api.linkedin.com/v2/userinfo", token)["sub"]
    if not member:
        raise ValueError("Missing LinkedIn member ID")
    history[key] = {"text": text, "state": "reserved"}
    save(history)
    post_id = publish(token, member, text)
    history[key].update(state="published", id=post_id)
    save(history)


if __name__ == "__main__":
    run(dt.datetime.now(ZoneInfo("Asia/Kolkata")).date(),
        os.getenv("LIVE") == "true" and os.getenv("GITHUB_EVENT_NAME") == "schedule")
