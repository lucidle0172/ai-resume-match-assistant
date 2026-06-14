from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core.keyword_utils import get_jieba_custom_words
from core.text_processing import setup_jieba
from llm.llm_client import LLMClient
from workflows.job_application_workflow import JobApplicationWorkflow
from workflows.langgraph_workflow import LANGGRAPH_AVAILABLE, LangGraphJobApplicationWorkflow


class LLMFallbackWorkflowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        setup_jieba(get_jieba_custom_words())
        cls.jd_text = (ROOT_DIR / "samples" / "jd_ai_engineer.txt").read_text(encoding="utf-8")
        cls.resume_text = (ROOT_DIR / "samples" / "resume_sample.txt").read_text(encoding="utf-8")
        cls.role_type = "AI 提效工程师实习"

    def test_rule_based_workflow_falls_back_without_api_key(self) -> None:
        workflow_result = JobApplicationWorkflow(llm_client=self._enabled_client_without_key()).run(
            self.jd_text,
            self.resume_text,
            self.role_type,
        )

        match_result = workflow_result["match_result"]
        self.assertAlmostEqual(float(match_result["score"]), 49.2, places=2)
        self.assertAlmostEqual(float(match_result["tfidf_score"]), 31.93, places=2)
        self.assertAlmostEqual(float(match_result["core_coverage_score"]), 60.71, places=2)
        self.assertEqual(match_result["level"], "中等匹配")
        self.assertEqual(
            workflow_result["llm_status"],
            {"enabled": True, "application_agent": "failed", "interview_agent": "failed"},
        )
        self.assertIsNone(workflow_result["application_materials"]["llm_enhanced_materials"])
        self.assertIsNone(workflow_result["interview_preparation"]["llm_enhanced_interview"])
        self.assertTrue(workflow_result["application_materials"]["suggestions"])
        self.assertTrue(workflow_result["interview_preparation"]["questions"])

    @unittest.skipUnless(LANGGRAPH_AVAILABLE, "langgraph is not installed")
    def test_langgraph_workflow_falls_back_without_api_key(self) -> None:
        workflow_result = LangGraphJobApplicationWorkflow(llm_client=self._enabled_client_without_key()).run(
            self.jd_text,
            self.resume_text,
            self.role_type,
        )

        match_result = workflow_result["match_result"]
        self.assertAlmostEqual(float(match_result["score"]), 49.2, places=2)
        self.assertAlmostEqual(float(match_result["tfidf_score"]), 31.93, places=2)
        self.assertAlmostEqual(float(match_result["core_coverage_score"]), 60.71, places=2)
        self.assertEqual(match_result["level"], "中等匹配")
        self.assertEqual(
            workflow_result["llm_status"],
            {"enabled": True, "application_agent": "failed", "interview_agent": "failed"},
        )

    @staticmethod
    def _enabled_client_without_key() -> LLMClient:
        return LLMClient(
            enabled=True,
            provider="custom",
            model="demo-model",
            api_key=None,
            base_url="https://example.test/v1",
        )


if __name__ == "__main__":
    unittest.main()

