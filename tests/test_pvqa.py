import tempfile
import unittest
from pathlib import Path
from uuid import uuid4

from pvqa import load_notes, retrieve


class RetrievalTests(unittest.TestCase):
    def setUp(self):
        self.notes = Path(tempfile.gettempdir()) / f"光伏示例-{uuid4().hex}"
        self.notes.mkdir()
        self.addCleanup(self.notes.rmdir)
        weather = self.notes / "weather.md"
        temperature = self.notes / "temperature.md"
        self.addCleanup(weather.unlink, missing_ok=True)
        self.addCleanup(temperature.unlink, missing_ok=True)

        weather.write_text(
            "# 气象条件\n\n"
            "## 晴空指数\n\n"
            "晴空指数描述实测辐照度相对晴空参考值的大小。\n\n"
            "## 气象站部署\n\n"
            "部署气象站时需要记录传感器的位置。\n",
            encoding="utf-8",
        )
        temperature.write_text(
            "# 组件温度\n\n组件温度升高通常会使转换效率下降。\n",
            encoding="utf-8",
        )
        self.passages = load_notes(self.notes)

    def test_retrieves_passage_with_citation_metadata(self):
        matches = retrieve("如何理解晴空指数？", self.passages, top_k=1)

        self.assertEqual(len(matches), 1)
        passage = matches[0]
        self.assertEqual(Path(passage.source).name, "weather.md")
        self.assertEqual(passage.title, "气象条件")
        self.assertEqual(passage.heading, "晴空指数")
        self.assertEqual(passage.text, "晴空指数描述实测辐照度相对晴空参考值的大小。")

    def test_preserves_body_of_note_without_section_headings(self):
        matches = retrieve("组件温度怎样影响转换效率？", self.passages)

        self.assertTrue(matches)
        passage = matches[0]
        self.assertEqual(Path(passage.source).name, "temperature.md")
        self.assertEqual(passage.title, "组件温度")
        self.assertEqual(passage.text, "组件温度升高通常会使转换效率下降。")

    def test_does_not_return_evidence_for_unrelated_or_blank_questions(self):
        for question in ("怎么做红烧排骨？", "  \t\n"):
            with self.subTest(question=question):
                self.assertFalse(retrieve(question, self.passages))

    def test_top_k_limits_multiple_relevant_passages(self):
        question = "晴空指数和组件温度"
        self.assertGreaterEqual(len(retrieve(question, self.passages, top_k=3)), 2)
        self.assertEqual(len(retrieve(question, self.passages, top_k=1)), 1)


if __name__ == "__main__":
    unittest.main()
