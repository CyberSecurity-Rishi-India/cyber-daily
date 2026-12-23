import unittest
from unittest.mock import patch
import datetime
import bot

day = datetime.date(2026, 1, 5)
text = "Example " * 85 + "What would you check?"

class Tests(unittest.TestCase):
    @patch("bot.api")
    def test_week(self, api):
        api.return_value = {"choices":[{"finish_reason":"stop","message":{"content":"How do you handle an exception?"}}]}
        with patch.dict(bot.os.environ, GITHUB_TOKEN="test"):
            self.assertEqual(len({bot.generate(day + datetime.timedelta(days=i), {}, api)
                                  for i in range(7)}), 7)

    @patch("bot.LOG")
    @patch("bot.generate", return_value=text)
    @patch("bot.api", return_value={"sub":"abc"})
    @patch("bot.save")
    @patch("bot.publish", return_value="post")
    @patch.dict(bot.os.environ, LINKEDIN_TOKEN="test")
    @patch("builtins.print")
    def test_flow(self, output, publish, save, api, generate, log):
        log.read_text.return_value = "{}"
        bot.run(day, False, text)
        api.assert_not_called()
        publish.assert_not_called()
        save.side_effect = RuntimeError
        with self.assertRaises(RuntimeError):
            bot.run(day, True, text)
        publish.assert_not_called()
        save.side_effect = None
        bot.run(day, True, text)
        publish.assert_called_once_with("test","abc",text)
        log.read_text.return_value = '{"2026-01-05":{}}'
        bot.run(day, True, text)
        publish.assert_called_once()
        log.read_text.return_value = bot.json.dumps({"prior":{"text":text}})
        with self.assertRaises(ValueError):
            bot.run(day, True, text)
