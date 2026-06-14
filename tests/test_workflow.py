from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core.keyword_utils import get_jieba_custom_words
from core.text_processing import setup_jieba
from workflows.job_application_workflow import JobApplicationWorkflow


class WorkflowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        setup_jieba(get_jieba_custom_words())
        jd_text = (ROOT_DIR / "samples" / "jd_ai_engineer.txt").read_text(encoding="utf-8")
        resume_text = (ROOT_DIR / "samples" / "resume_sample.txt").read_text(encoding="utf-8")
        cls.workflow_result = JobApplicationWorkflow(llm_enabled=False).run(jd_text, resume_text, "AI 提效工程师实习")

    def test_workflow_returns_expected_sections(self) -> None:
        expected_keys = {
            "resume_profile",
            "jd_profile",
            "match_result",
            "application_materials",
            "interview_preparation",
            "llm_status",
            "agent_trace",
        }
        self.assertTrue(expected_keys.issubset(self.workflow_result.keys()))

    def test_llm_status_is_disabled_by_default(self) -> None:
        llm_status = self.workflow_result["llm_status"]
        self.assertFalse(llm_status["enabled"])
        self.assertEqual(llm_status["application_agent"], "disabled")
        self.assertEqual(llm_status["interview_agent"], "disabled")

    def test_sample_scores_are_stable(self) -> None:
        match_result = self.workflow_result["match_result"]
        self.assertAlmostEqual(float(match_result["score"]), 49.2, places=2)
        self.assertAlmostEqual(float(match_result["tfidf_score"]), 31.93, places=2)
        self.assertAlmostEqual(float(match_result["core_coverage_score"]), 60.71, places=2)
        self.assertEqual(match_result["level"], "中等匹配")

    def test_agent_trace_has_all_rule_agents(self) -> None:
        agent_trace = self.workflow_result["agent_trace"]
        self.assertGreaterEqual(len(agent_trace), 5)
        self.assertEqual(
            [item["step"] for item in agent_trace[:5]],
            ["Resume Agent", "JD Agent", "Match Agent", "Application Agent", "Interview Agent"],
        )


if __name__ == "__main__":
    unittest.main()
