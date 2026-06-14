from __future__ import annotations

import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core.keyword_utils import get_jieba_custom_words
from core.report_builder import build_markdown_report
from core.text_processing import setup_jieba
from core.trace_builder import build_agent_trace_markdown
from workflows.job_application_workflow import JobApplicationWorkflow


EXPECTED_SCORE = 49.2
EXPECTED_TFIDF_SCORE = 31.93
EXPECTED_CORE_COVERAGE_SCORE = 60.71
EXPECTED_LEVEL = "中等匹配"
ROLE_TYPE = "AI 提效工程师实习"
TOLERANCE = 0.01


def main() -> int:
    try:
        jd_text = (ROOT_DIR / "samples" / "jd_ai_engineer.txt").read_text(encoding="utf-8")
        resume_text = (ROOT_DIR / "samples" / "resume_sample.txt").read_text(encoding="utf-8")
        setup_jieba(get_jieba_custom_words())
        workflow_result = JobApplicationWorkflow().run(jd_text, resume_text, ROLE_TYPE)
        match_result = workflow_result["match_result"]
        analysis_report = build_markdown_report(match_result)
        agent_trace_report = build_agent_trace_markdown(workflow_result)

        print(f"综合匹配度: {match_result['score']:.2f}")
        print(f"TF-IDF 文本相似度: {match_result['tfidf_score']:.2f}")
        print(f"核心能力覆盖率: {match_result['core_coverage_score']:.2f}")
        print(f"匹配等级: {match_result['level']}")
        print(f"Agent Trace 步数: {len(workflow_result.get('agent_trace', []))}")
        print(f"analysis_report.md 是否可构造: {bool(analysis_report.strip())}")
        print(f"agent_trace.md 是否可构造: {bool(agent_trace_report.strip())}")

        assert_close(float(match_result["score"]), EXPECTED_SCORE, "综合匹配度")
        assert_close(float(match_result["tfidf_score"]), EXPECTED_TFIDF_SCORE, "TF-IDF 文本相似度")
        assert_close(float(match_result["core_coverage_score"]), EXPECTED_CORE_COVERAGE_SCORE, "核心能力覆盖率")
        if match_result["level"] != EXPECTED_LEVEL:
            raise AssertionError(f"匹配等级 expected={EXPECTED_LEVEL!r}, actual={match_result['level']!r}")
        if len(workflow_result.get("agent_trace", [])) < 5:
            raise AssertionError("agent_trace 至少应包含 5 个步骤。")
        if not analysis_report.strip():
            raise AssertionError("analysis_report.md 构造结果为空。")
        if not agent_trace_report.strip():
            raise AssertionError("agent_trace.md 构造结果为空。")

    except Exception as exc:
        print(f"Sample validation failed: {exc}", file=sys.stderr)
        return 1

    print("Sample validation passed.")
    return 0


def assert_close(actual: float, expected: float, label: str) -> None:
    if abs(actual - expected) > TOLERANCE:
        raise AssertionError(f"{label} expected≈{expected}, actual={actual}")


if __name__ == "__main__":
    raise SystemExit(main())
