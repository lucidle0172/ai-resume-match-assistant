from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core.keyword_utils import get_jieba_custom_words
from core.text_processing import setup_jieba
from storage.application_store import ApplicationStore
from workflows.job_application_workflow import JobApplicationWorkflow


class ApplicationStoreTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "applications_test.db"
        self.store = ApplicationStore(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_init_db_creates_database(self) -> None:
        self.store.init_db()
        self.assertTrue(self.db_path.exists())

    def test_save_list_get_update_and_delete_record(self) -> None:
        record_id = self.store.save_record(sample_record())
        self.assertGreater(record_id, 0)

        records = self.store.list_records()
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["id"], record_id)
        self.assertEqual(records[0]["company_name"], "测试公司")
        self.assertEqual(records[0]["missing_keywords"], ["RAG", "测试"])

        record = self.store.get_record(record_id)
        self.assertIsNotNone(record)
        self.assertEqual(record["job_title"], "AI 实习生")

        updated = self.store.update_status(record_id, "已投递", notes="已在官网投递")
        self.assertTrue(updated)
        updated_record = self.store.get_record(record_id)
        self.assertEqual(updated_record["status"], "已投递")
        self.assertEqual(updated_record["notes"], "已在官网投递")

        deleted = self.store.delete_record(record_id)
        self.assertTrue(deleted)
        self.assertIsNone(self.store.get_record(record_id))

    def test_export_records_to_markdown(self) -> None:
        self.store.save_record(sample_record())
        markdown = self.store.export_records_to_markdown(self.store.list_records())
        self.assertTrue(markdown.strip())
        self.assertIn("Application History", markdown)
        self.assertIn("测试公司", markdown)

    def test_default_workflow_scores_are_unchanged(self) -> None:
        setup_jieba(get_jieba_custom_words())
        jd_text = (ROOT_DIR / "samples" / "jd_ai_engineer.txt").read_text(encoding="utf-8")
        resume_text = (ROOT_DIR / "samples" / "resume_sample.txt").read_text(encoding="utf-8")
        workflow_result = JobApplicationWorkflow(llm_enabled=False).run(jd_text, resume_text, "AI 提效工程师实习")
        match_result = workflow_result["match_result"]

        self.assertAlmostEqual(float(match_result["score"]), 49.2, places=2)
        self.assertAlmostEqual(float(match_result["tfidf_score"]), 31.93, places=2)
        self.assertAlmostEqual(float(match_result["core_coverage_score"]), 60.71, places=2)
        self.assertEqual(match_result["level"], "中等匹配")


def sample_record() -> dict[str, object]:
    return {
        "company_name": "测试公司",
        "job_title": "AI 实习生",
        "role_type": "AI 提效工程师实习",
        "workflow_type": "rule_based",
        "llm_enabled": False,
        "score": 49.2,
        "tfidf_score": 31.93,
        "core_coverage_score": 60.71,
        "level": "中等匹配",
        "matched_keywords_count": 17,
        "total_core_keywords": 28,
        "missing_keywords": ["RAG", "测试"],
        "jd_preview": "岗位 JD 预览",
        "resume_preview": "简历预览",
        "analysis_report": "# 分析报告",
        "agent_trace_report": "# Agent Trace",
        "status": "待投递",
        "notes": "测试备注",
    }


if __name__ == "__main__":
    unittest.main()

