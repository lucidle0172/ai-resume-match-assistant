from __future__ import annotations


def build_agent_trace_markdown(workflow_result: dict[str, object]) -> str:
    match_result = workflow_result.get("match_result", {})
    agent_trace = workflow_result.get("agent_trace", [])
    role_type = str(match_result.get("target_role", "未指定岗位类型")) if isinstance(match_result, dict) else "未指定岗位类型"
    workflow_type = str(workflow_result.get("workflow_type", "rule_based"))
    workflow_label = "LangGraph Workflow" if workflow_type == "langgraph" else "Rule-based Workflow"
    llm_status = workflow_result.get("llm_status", {})
    llm_summary = _format_llm_status(llm_status)

    lines = [
        "# AI Resume Match & Application Agent Trace",
        "",
        "## 1. 项目信息",
        "",
        "- 项目名称：AI Resume Match & Application Agent｜AI 求职投递智能体系统",
        f"- 本次分析岗位类型：{role_type}",
        f"- 当前工作流：{workflow_label}",
        f"- LLM 增强：{llm_summary}",
        "",
        "## 2. Agent 执行流程",
        "",
        "Resume Agent -> JD Agent -> Match Agent -> Application Agent -> Interview Agent",
        "",
        "## 3. Agent 执行轨迹",
        "",
    ]

    if not agent_trace:
        lines.append("暂无 Agent Trace。")
    else:
        for index, trace_item in enumerate(agent_trace, start=1):
            if not isinstance(trace_item, dict):
                continue
            lines.extend(
                [
                    f"### {index}. {trace_item.get('step', 'Unknown Agent')}",
                    "",
                    f"- 状态：{trace_item.get('status', 'unknown')}",
                    f"- 输入摘要：{trace_item.get('input_summary', '')}",
                    f"- 输出摘要：{trace_item.get('output_summary', '')}",
                    "- 关键细节：",
                ]
            )
            details = trace_item.get("details", {})
            if isinstance(details, dict) and details:
                for key, value in details.items():
                    lines.append(f"  - {key}: {_format_detail_value(value)}")
            else:
                lines.append("  - 暂无")
            lines.append("")

    if isinstance(match_result, dict):
        lines.extend(
            [
                "## 4. 匹配度结果摘要",
                "",
                f"- 综合匹配度：{float(match_result.get('score', 0.0)):.2f} / 100",
                f"- TF-IDF 文本相似度：{float(match_result.get('tfidf_score', 0.0)):.2f} / 100",
                f"- 核心能力覆盖率：{float(match_result.get('core_coverage_score', 0.0)):.2f} / 100",
                f"- 匹配等级：{match_result.get('level', '未知')}",
                "",
            ]
        )

    lines.extend(
        [
            "## 5. Human-in-the-loop 说明",
            "",
            "当前系统采用 human-in-the-loop 方式：Agent 负责解析、分析和生成建议，用户保留对简历修改、投递内容和最终投递行为的确认权。系统不会自动批量投递岗位，而是作为求职准备和决策辅助工具。",
            "",
        ]
    )

    return "\n".join(lines)


def _format_detail_value(value: object) -> str:
    if isinstance(value, dict):
        if not value:
            return "无"
        return "；".join(f"{key}={item}" for key, item in value.items())
    if isinstance(value, list):
        return "、".join(str(item) for item in value) if value else "无"
    return str(value)


def _format_llm_status(value: object) -> str:
    if not isinstance(value, dict) or not value.get("enabled", False):
        return "未启用"
    application_status = value.get("application_agent", "disabled")
    interview_status = value.get("interview_agent", "disabled")
    return f"已启用；Application Agent={application_status}；Interview Agent={interview_status}"
