from llama_cpp import Llama
import bot
import json
from pathlib import Path

day = bot.dt.datetime.now(bot.ZoneInfo("Asia/Kolkata")).date()
history = json.loads(bot.LOG.read_text())
model = Llama(model_path="/tmp/model.gguf", n_ctx=3072, n_threads=2,
              chat_format="chatml", verbose=False)

def infer(prompt):
    return model.create_chat_completion(messages=[{"role":"user","content":prompt}], max_tokens=420,
                                        temperature=0.7, repeat_penalty=1.12)

for attempt in range(4):
    try:
        draft = bot.generate(day, history, infer)
        Path("/tmp/draft.txt").write_text(draft)
        break
    except ValueError:
        if attempt == 3:
            raise
