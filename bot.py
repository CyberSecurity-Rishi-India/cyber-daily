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
    data = json.dumps(payload).encode() if payload is not None else None
    with urlopen(Request(url, data, headers), timeout=45) as response:
        if url.endswith("/ugcPosts"):
            if response.status != 201:
                raise RuntimeError("Check LinkedIn before retrying")
            return response.headers.get("x-restli-id", "accepted")
        return json.load(response)


def generate(day, history, infer):
    topic = TOPICS[day.weekday()]
    angle = ANGLES[(day.toordinal() // 7) % len(ANGLES)]
    recent = [item["text"].splitlines()[0] for item in list(history.values())[-21:]]
    example = [
        "Group repeated failed logins by identity and source. Preserve raw events so analysts can investigate distinct attempts.",
        "Enrich a reported email with sender history. Require analyst approval before removing similar messages from other mailboxes.",
        "For an unusual outbound transfer, collect the device timeline and recent sign-ins for the analyst. Confirm asset ownership before isolating the device.",
        "Use time-limited administrator role activation. Check that access expires and review extensions separately.",
        "Link privileged session records to approved change tickets. Restrict access to recordings because they may contain sensitive data.",
        "Flag stale alert enrichment data. Route the case to a human when the reputation service is offline.",
        "Test the incident contact list in a tabletop exercise. Verify the fallback contact when the primary responder is unavailable."
    ][day.weekday()]
    prompt = f"""Write a plain text LinkedIn post for security teams on {topic}.
Use only this factual guidance: {example}
Illustrate with a fictional case involving {angle}. Start directly with the incident.
Write three short paragraphs, about 100 words. End with a specific question.
No headings, hashtags, markdown, introductory phrases, invented features, guarantees,
statistics or product names. Avoid these previous openings: {recent}"""
    result = infer(prompt)
    choice = result["choices"][0]
    body = choice["message"]["content"].replace("**", "").strip()
    if (choice["finish_reason"] != "stop" or not 60 <= len(body.split()) <= 200
            or not body.endswith("?") or re.search(r"https?:|www\.|[@#*]|defensive automation feature|::", body, re.I)):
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


def run(day, live, text):
    history = json.loads(LOG.read_text())
    key = day.isoformat()
    if key in history:
        print("Already reserved or posted today")
        return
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
        os.getenv("LIVE") == "true" and os.getenv("GITHUB_EVENT_NAME") == "schedule",
        Path("/tmp/draft.txt").read_text())
