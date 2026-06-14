from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core.keyword_utils import get_jieba_custom_words
from core.report_builder import build_markdown_report
from core.text_processing import setup_jieba
from core.trace_builder import build_agent_trace_markdown
from storage.application_store import ApplicationStore
from workflows.job_application_workflow import JobApplicationWorkflow
from workflows.langgraph_workflow import LangGraphJobApplicationWorkflow, LangGraphUnavailableError


EXPECTED_SCORE = 49.2
EXPECTED_TFIDF_SCORE = 31.93
EXPECTED_CORE_COVERAGE_SCORE = 60.71
EXPECTED_LEVEL = "中等匹配"
ROLE_TYPE = "AI 提效工程师实习"
TOLERANCE = 0.01


def main() -> int:
    args = parse_args()
    workflow_name = normalize_workflow_name(args.workflow)

    try:
        jd_text = (ROOT_DIR / "samples" / "jd_ai_engineer.txt").read_text(encoding="utf-8")
        resume_text = (ROOT_DIR / "samples" / "resume_sample.txt").read_text(encoding="utf-8")
        setup_jieba(get_jieba_custom_words())
        workflow_result = run_selected_workflow(workflow_name, jd_text, resume_text, llm_enabled=args.llm)
        match_result = workflow_result["match_result"]
        analysis_report = build_markdown_report(match_result)
        agent_trace_report = build_agent_trace_markdown(workflow_result)

        print(f"Workflow 模式: {workflow_name}")
        print(f"workflow_type: {workflow_result.get('workflow_type', 'rule_based')}")
        print(f"综合匹配度: {match_result['score']:.2f}")
        print(f"TF-IDF 文本相似度: {match_result['tfidf_score']:.2f}")
        print(f"核心能力覆盖率: {match_result['core_coverage_score']:.2f}")
        print(f"匹配等级: {match_result['level']}")
        print(f"LLM 状态: {workflow_result.get('llm_status', {})}")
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

        if workflow_name == "langgraph":
            if workflow_result.get("workflow_type") != "langgraph":
                raise AssertionError("LangGraph 模式应返回 workflow_type=langgraph。")
            assert_consistent_with_rule_based(jd_text, resume_text, match_result, llm_enabled=args.llm)

        if args.save_history:
            record_id = save_sample_history(
                workflow_result,
                match_result,
                jd_text,
                resume_text,
                analysis_report,
                agent_trace_report,
                llm_enabled=args.llm,
            )
            print(f"已保存样例分析到投递记录，记录 ID: {record_id}")

    except Exception as exc:
        print(f"Sample validation failed: {exc}", file=sys.stderr)
        return 1

    print("Sample validation passed.")
    return 0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate sample workflow outputs.")
    parser.add_argument(
        "--workflow",
        choices=["rule", "rule-based", "langgraph"],
        default="rule",
        help="Workflow to validate. Default: rule.",
    )
    parser.add_argument(
        "--llm",
        action="store_true",
        help="Try optional LLM enhancement. Default validation keeps LLM disabled.",
    )
    parser.add_argument(
        "--save-history",
        action="store_true",
        help="Save the sample analysis into local application history. Default validation does not write DB.",
    )
    return parser.parse_args()


def normalize_workflow_name(workflow: str) -> str:
    if workflow in {"rule", "rule-based"}:
        return "rule-based"
    return workflow


def run_selected_workflow(
    workflow_name: str,
    jd_text: str,
    resume_text: str,
    llm_enabled: bool = False,
) -> dict[str, object]:
    if workflow_name == "langgraph":
        try:
            return LangGraphJobApplicationWorkflow(llm_enabled=llm_enabled).run(jd_text, resume_text, ROLE_TYPE)
        except LangGraphUnavailableError as exc:
            raise RuntimeError(
                "LangGraph Workflow 暂不可用。请先运行 pip install -r requirements.txt，"
                "或使用默认规则版验证：python scripts/validate_sample.py。"
            ) from exc
    return JobApplicationWorkflow(llm_enabled=llm_enabled).run(jd_text, resume_text, ROLE_TYPE)


def assert_close(actual: float, expected: float, label: str) -> None:
    if abs(actual - expected) > TOLERANCE:
        raise AssertionError(f"{label} expected≈{expected}, actual={actual}")


def assert_consistent_with_rule_based(
    jd_text: str,
    resume_text: str,
    langgraph_match_result: dict[str, object],
    llm_enabled: bool = False,
) -> None:
    rule_based_result = JobApplicationWorkflow(llm_enabled=llm_enabled).run(jd_text, resume_text, ROLE_TYPE)
    rule_based_match_result = rule_based_result["match_result"]

    assert_close(
        float(langgraph_match_result["score"]),
        float(rule_based_match_result["score"]),
        "LangGraph 综合匹配度与规则版一致性",
    )
    assert_close(
        float(langgraph_match_result["tfidf_score"]),
        float(rule_based_match_result["tfidf_score"]),
        "LangGraph TF-IDF 与规则版一致性",
    )
    assert_close(
        float(langgraph_match_result["core_coverage_score"]),
        float(rule_based_match_result["core_coverage_score"]),
        "LangGraph 核心能力覆盖率与规则版一致性",
    )
    if langgraph_match_result["level"] != rule_based_match_result["level"]:
        raise AssertionError(
            "LangGraph 匹配等级与规则版不一致："
            f"langgraph={langgraph_match_result['level']!r}, rule_based={rule_based_match_result['level']!r}"
        )


def save_sample_history(
    workflow_result: dict[str, object],
    match_result: dict[str, object],
    jd_text: str,
    resume_text: str,
    analysis_report: str,
    agent_trace_report: str,
    llm_enabled: bool = False,
) -> int:
    return ApplicationStore().save_record(
        {
            "company_name": "样例公司",
            "job_title": "AI 提效工程师实习样例岗位",
            "role_type": ROLE_TYPE,
            "workflow_type": workflow_result.get("workflow_type", "rule_based"),
            "llm_enabled": llm_enabled,
            "score": match_result.get("score", 0.0),
            "tfidf_score": match_result.get("tfidf_score", 0.0),
            "core_coverage_score": match_result.get("core_coverage_score", 0.0),
            "level": match_result.get("level", ""),
            "matched_keywords_count": match_result.get("core_hit_count", 0),
            "total_core_keywords": match_result.get("jd_core_count", 0),
            "missing_keywords": match_result.get("missing_keywords", []),
            "jd_preview": compact_preview(jd_text),
            "resume_preview": compact_preview(resume_text),
            "analysis_report": analysis_report,
            "agent_trace_report": agent_trace_report,
            "status": "待投递",
            "notes": "由 scripts/validate_sample.py --save-history 生成的样例记录。",
        }
    )


def compact_preview(text: str, limit: int = 500) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= limit:
        return cleaned
    return f"{cleaned[:limit]}..."


if __name__ == "__main__":
    raise SystemExit(main())
