from __future__ import annotations

from datetime import datetime


def build_application_history_markdown(records: list[dict]) -> str:
    exported_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        "# Application History｜投递记录与分析历史",
        "",
        f"- 导出时间：{exported_at}",
        f"- 记录总数：{len(records)}",
        "",
        "该记录由本地 Agent Workflow 分析生成，仅作为求职辅助参考。系统不会自动投递岗位，最终简历修改、投递话术和投递动作仍由用户确认。",
        "",
    ]

    if not records:
        lines.append("暂无投递记录。")
        return "\n".join(lines)

    for index, record in enumerate(records, start=1):
        company_name = _text(record.get("company_name"), "未填写公司")
        job_title = _text(record.get("job_title"), "未填写岗位")
        status = _text(record.get("status"), "待投递")
        level = _text(record.get("level"), "未知")
        notes = _text(record.get("notes"), "无")
        created_at = _text(record.get("created_at"), "未知时间")
        role_type = _text(record.get("role_type"), "未指定岗位类型")
        workflow_type = _text(record.get("workflow_type"), "rule_based")
        score = _format_score(record.get("score"))
        tfidf_score = _format_score(record.get("tfidf_score"))
        core_coverage_score = _format_score(record.get("core_coverage_score"))
        matched_keywords_count = _text(record.get("matched_keywords_count"), "0")
        total_core_keywords = _text(record.get("total_core_keywords"), "0")
        missing_keywords = _format_missing_keywords(record.get("missing_keywords"))

        lines.extend(
            [
                f"## {index}. {company_name}｜{job_title}",
                "",
                f"- 创建时间：{created_at}",
                f"- 投递状态：{status}",
                f"- 目标岗位类型：{role_type}",
                f"- Workflow：{workflow_type}",
                f"- 综合匹配度：{score} / 100",
                f"- TF-IDF 文本相似度：{tfidf_score} / 100",
                f"- 核心能力覆盖率：{core_coverage_score} / 100",
                f"- 匹配等级：{level}",
                f"- 核心命中数量：{matched_keywords_count} / {total_core_keywords}",
                f"- 缺失关键词：{missing_keywords}",
                f"- 备注：{notes}",
                "",
            ]
        )

    return "\n".join(lines)


def _text(value: object, fallback: str) -> str:
    text = "" if value is None else str(value).strip()
    return text if text else fallback


def _format_score(value: object) -> str:
    try:
        return f"{float(value):.2f}"
    except (TypeError, ValueError):
        return "0.00"


def _format_missing_keywords(value: object) -> str:
    if value is None:
        return "暂无"
    if isinstance(value, list):
        return "、".join(str(item) for item in value) if value else "暂无"
    text = str(value).strip()
    return text if text else "暂无"

