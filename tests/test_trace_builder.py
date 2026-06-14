from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core.keyword_utils import get_jieba_custom_words
from core.text_processing import setup_jieba
from core.trace_builder import build_agent_trace_markdown
from workflows.job_application_workflow import JobApplicationWorkflow


class TraceBuilderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        setup_jieba(get_jieba_custom_words())
        jd_text = (ROOT_DIR / "samples" / "jd_ai_engineer.txt").read_text(encoding="utf-8")
        resume_text = (ROOT_DIR / "samples" / "resume_sample.txt").read_text(encoding="utf-8")
        cls.workflow_result = JobApplicationWorkflow(llm_enabled=False).run(jd_text, resume_text, "AI 提效工程师实习")

    def test_build_agent_trace_markdown(self) -> None:
        markdown = build_agent_trace_markdown(self.workflow_result)
        self.assertTrue(markdown.strip())
        self.assertIn("Agent Trace", markdown)
        self.assertIn("Resume Agent", markdown)
        self.assertIn("Match Agent", markdown)
        self.assertIn("综合匹配度", markdown)


if __name__ == "__main__":
    unittest.main()
