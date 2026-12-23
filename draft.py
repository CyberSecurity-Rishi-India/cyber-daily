import bot
import json
from pathlib import Path

day = bot.dt.datetime.now(bot.ZoneInfo("Asia/Kolkata")).date()
history = json.loads(bot.LOG.read_text())

def infer(prompt):
    from urllib.request import urlopen
    data = {"messages":[{"role":"user","content":prompt}], "max_tokens":420, "temperature":0.7}
    with urlopen("http://127.0.0.1:8082/v1/chat/completions", json.dumps(data).encode(), timeout=90) as response:
        return json.load(response)

for attempt in range(4):
    try:
        draft = bot.generate(day, history, infer)
        Path("/tmp/draft.txt").write_text(draft)
        break
    except ValueError:
        if attempt == 3:
            raise
