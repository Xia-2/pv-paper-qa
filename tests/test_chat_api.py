import json
import os
import unittest
from io import BytesIO
from unittest.mock import patch
from urllib.error import HTTPError

from chat_api import ChatError, INSUFFICIENT, generated_answer
from pvqa import Passage


class ChatApiTests(unittest.TestCase):
    def setUp(self):
        self.question = "怎样理解晴空指数？"
        self.passage = Passage(
            "weather.md", "气象条件", "晴空指数", "晴空指数描述实测辐照度相对晴空参考值的大小。"
        )
        self.url = "https://example.invalid/v1/chat/completions"
        self.env = {"PVQA_API_URL": self.url, "PVQA_MODEL": "test-model", "PVQA_API_KEY": "test-key"}
        environment = patch.dict(os.environ, self.env, clear=True)
        transport = patch("chat_api.urlopen")
        environment.start()
        self.urlopen = transport.start()
        self.addCleanup(environment.stop)
        self.addCleanup(transport.stop)

    def respond_with(self, answer):
        payload = {"choices": [{"message": {"content": answer}}]}
        self.urlopen.return_value = BytesIO(json.dumps(payload, ensure_ascii=False).encode("utf-8"))

    def test_sends_numbered_evidence_and_returns_cited_answer(self):
        second = Passage("temperature.md", "温度", "组件效率", "温度较高时，组件效率通常下降。")
        expected = "晴空指数衡量实测值与晴空参考值的相对关系。[1]"
        self.respond_with(expected)

        self.assertEqual(generated_answer(self.question, [self.passage, second]), expected)
        self.urlopen.assert_called_once()
        request = self.urlopen.call_args.args[0]
        self.assertEqual(self.urlopen.call_args.kwargs["timeout"], 30)
        self.assertEqual(request.full_url, self.url)
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(request.get_header("Authorization"), "Bearer test-key")
        self.assertNotIn(b"test-key", request.data)

        payload = json.loads(request.data)
        self.assertEqual(payload["model"], "test-model")
        self.assertEqual([message["role"] for message in payload["messages"]], ["system", "user"])
        user_message = json.loads(payload["messages"][1]["content"])
        self.assertEqual(user_message["question"], self.question)
        self.assertEqual(
            user_message["evidence"],
            [
                {"id": 1, "file": "weather.md", "section": "晴空指数", "text": self.passage.text},
                {"id": 2, "file": "temperature.md", "section": "组件效率", "text": second.text},
            ],
        )

    def test_missing_settings_fail_before_network(self):
        with patch.dict(os.environ, {"PVQA_API_KEY": ""}):
            with self.assertRaisesRegex(ChatError, "PVQA_API_KEY"):
                generated_answer(self.question, [self.passage])

        self.urlopen.assert_not_called()

    def test_http_error_reports_status_without_remote_error_text(self):
        self.urlopen.side_effect = HTTPError(self.url, 401, "private remote diagnostics", None, None)

        with self.assertRaisesRegex(ChatError, "HTTP 401") as raised:
            generated_answer(self.question, [self.passage])

        self.assertNotIn("private remote diagnostics", str(raised.exception))

    def test_malformed_and_incomplete_responses_have_clear_errors(self):
        for response, message in (
            (b"invalid JSON", "无法解析"),
            (b'{"choices":[]}', "未返回文本回答"),
        ):
            with self.subTest(response=response):
                self.urlopen.return_value = BytesIO(response)
                with self.assertRaisesRegex(ChatError, message):
                    generated_answer(self.question, [self.passage])

    def test_rejects_uncited_answers_and_out_of_range_citations(self):
        invalid_answers = (
            "没有引用的回答。",
            "引用了不存在的资料。[0]",
            "引用了不存在的资料。[2]",
            "同时使用了有效引用和无效引用。[1] [1000]",
        )
        for answer in invalid_answers:
            with self.subTest(answer=answer):
                self.respond_with(answer)
                with self.assertRaisesRegex(ChatError, "段落编号"):
                    generated_answer(self.question, [self.passage])

    def test_insufficient_evidence_can_bypass_network_or_be_returned_by_model(self):
        self.assertEqual(generated_answer(self.question, []), INSUFFICIENT)
        self.urlopen.assert_not_called()

        self.respond_with(INSUFFICIENT)
        self.assertEqual(generated_answer(self.question, [self.passage]), INSUFFICIENT)


if __name__ == "__main__":
    unittest.main()
