from __future__ import annotations

import sys
import unittest
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core.history_report_builder import build_application_history_markdown


class HistoryReportBuilderTest(unittest.TestCase):
    def test_build_application_history_markdown(self) -> None:
        markdown = build_application_history_markdown(
            [
                {
                    "created_at": "2026-06-14T16:20:00",
                    "company_name": "测试公司",
                    "job_title": "AI 实习生",
                    "role_type": "AI 提效工程师实习",
                    "workflow_type": "rule_based",
                    "score": 49.2,
                    "tfidf_score": 31.93,
                    "core_coverage_score": 60.71,
                    "level": "中等匹配",
                    "matched_keywords_count": 17,
                    "total_core_keywords": 28,
                    "missing_keywords": ["RAG", "测试"],
                    "status": "待投递",
                    "notes": "准备补充项目截图",
                }
            ]
        )

        self.assertTrue(markdown.strip())
        self.assertIn("Application History", markdown)
        self.assertIn("测试公司", markdown)
        self.assertIn("待投递", markdown)
        self.assertIn("49.20", markdown)


if __name__ == "__main__":
    unittest.main()

