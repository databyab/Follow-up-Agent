from tests.base import Agent
from unittest.mock import patch
from app.llm import classifier
from evaluation import evaluate


class TestClassifier(Agent):
    def test_model_failure(self):
        with patch.object(classifier,"ENGINE","gemini"),patch.object(classifier,"model",side_effect=TimeoutError):
            self.reply("Payment soon")
        self.assertEqual(self.row()["state"],"Review")

    def test_bad_json(self):
        class Response:
            def raise_for_status(self):
                return self
            def json(self):
                return {"candidates":[{"content":{"parts":[{"text":'{"intent":"paid"}'}]}}]}
        with patch.object(classifier,"ENGINE","gemini"),patch("httpx.post",return_value=Response()):
            self.reply("Paid")
        self.assertEqual(self.row()["state"],"Review")

    def test_partial(self):
        self.reply("Paid Rs 2,000")
        self.assertEqual(self.row()["state"],"Review")

    def test_cases(self):
        with patch("builtins.print"):
            self.assertEqual(evaluate.run(),41)
