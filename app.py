from __future__ import annotations

from pathlib import Path

import streamlit as st

from core.history_report_builder import build_application_history_markdown
from core.keyword_utils import DOMAIN_CATEGORIES, ROLE_OPTIONS, get_jieba_custom_words, keyword_table
from core.report_builder import build_markdown_report
from core.text_processing import setup_jieba
from core.trace_builder import build_agent_trace_markdown
from llm.llm_client import LLMClient
from storage.application_store import APPLICATION_STATUSES, ApplicationStore
from tools.document_parser_tool import DocumentParserTool
from workflows.job_application_workflow import JobApplicationWorkflow
from workflows.langgraph_workflow import LangGraphJobApplicationWorkflow, LangGraphUnavailableError


APP_TITLE = "AI Resume Match Assistant｜AI 简历岗位匹配助手"
RULE_BASED_WORKFLOW = "Rule-based Workflow"
LANGGRAPH_WORKFLOW = "LangGraph Workflow"
WORKFLOW_MODE_OPTIONS = [RULE_BASED_WORKFLOW, LANGGRAPH_WORKFLOW]
SAMPLE_DIR = Path(__file__).parent / "samples"
JD_SAMPLE_PATH = SAMPLE_DIR / "jd_ai_engineer.txt"
RESUME_SAMPLE_PATH = SAMPLE_DIR / "resume_sample.txt"


def read_sample(path: Path) -> str:
    if path.exists():
        return path.read_text(encoding="utf-8")
    return ""


def init_session_state() -> None:
    if "jd_text" not in st.session_state:
        st.session_state.jd_text = read_sample(JD_SAMPLE_PATH)
    if "resume_text" not in st.session_state:
        st.session_state.resume_text = read_sample(RESUME_SAMPLE_PATH)
    if "latest_workflow_result" not in st.session_state:
        st.session_state.latest_workflow_result = None
    if "latest_jd_text" not in st.session_state:
        st.session_state.latest_jd_text = ""
    if "latest_resume_text" not in st.session_state:
        st.session_state.latest_resume_text = ""


def reset_to_samples() -> None:
    st.session_state.jd_text = read_sample(JD_SAMPLE_PATH)
    st.session_state.resume_text = read_sample(RESUME_SAMPLE_PATH)


def render_header() -> None:
    st.set_page_config(
        page_title=APP_TITLE,
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(
        """
        <style>
        .main .block-container {padding-top: 2rem; padding-bottom: 2rem;}
        div[data-testid="stMetric"] {
            background: #f8fafc;
            border: 1px solid #e5e7eb;
            border-radius: 8px;
            padding: 14px 16px;
        }
        .section-note {
            color: #475569;
            font-size: 0.95rem;
            margin-top: -0.35rem;
            margin-bottom: 0.65rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.title(APP_TITLE)
    st.subheader("面向实习求职场景的 JD-简历匹配分析与投递材料生成工具")
    st.caption("基于 Python、Streamlit、TF-IDF、余弦相似度和岗位核心能力覆盖率实现；默认全程本地运行，可选启用 LLM 表达增强。")


def render_sidebar() -> None:
    with st.sidebar:
        st.header("使用说明")
        st.write("1. 粘贴目标岗位 JD。")
        st.write("2. 粘贴个人简历或项目经历。")
        st.write("3. 点击“开始分析”，查看匹配度、能力缺口、简历建议和面试问题。")
        st.divider()
        st.button("加载示例文本", on_click=reset_to_samples, use_container_width=True)
        st.info("适合求职实习前快速定位简历缺口，也适合截图放入项目 README 或作品集。")
        st.divider()
        st.header("项目亮点")
        highlights = [
            "默认本地运行，不依赖外部 API",
            "支持 JD 与简历匹配度分析",
            "支持岗位核心能力覆盖率计算",
            "支持能力缺口分类和简历优化建议",
            "支持投递话术和面试自我介绍生成",
            "支持可选 LLM 表达增强，评分逻辑保持规则版",
            "支持本地投递记录与分析历史",
            "支持 Markdown 分析报告下载",
            "适合作为 AI-assisted coding 求职项目展示",
        ]
        for highlight in highlights:
            st.markdown(f"- {highlight}")


def render_inputs() -> tuple[str, str, str, str, bool, dict[str, str], bool]:
    st.subheader("输入材料")
    st.markdown(
        '<p class="section-note">建议保留 JD 中的职责、任职要求和技术栈；简历中重点放项目经历、技能和量化成果。</p>',
        unsafe_allow_html=True,
    )
    st.caption("Human-in-the-loop：Agent 负责解析、分析和生成建议，简历修改、投递内容和最终投递行为仍由用户确认。")

    workflow_mode = st.radio(
        "Workflow 模式",
        WORKFLOW_MODE_OPTIONS,
        index=0,
        horizontal=True,
        help="默认使用稳定的规则版 Workflow；LangGraph Workflow 使用 StateGraph 编排同一批规则版 Agent。",
    )
    enable_llm_enhancement = st.checkbox(
        "启用 LLM 增强生成（可选）",
        value=False,
        help="仅增强简历建议、投递话术、自我介绍和面试问答，不参与匹配度评分。",
    )
    if enable_llm_enhancement:
        config_warning = get_llm_config_warning()
        if config_warning:
            st.warning(config_warning)
        else:
            st.info("LLM 增强已启用：评分、关键词和匹配等级仍由规则版结果决定。")

    target_role = st.selectbox(
        "目标岗位类型",
        ROLE_OPTIONS,
        index=0,
        help="岗位类型会影响简历项目经历、打招呼语和自我介绍的表达风格。",
    )
    application_metadata = render_application_record_inputs()

    left, right = st.columns(2, gap="large")
    with left:
        jd_text = st.text_area(
            "岗位 JD",
            key="jd_text",
            height=360,
            placeholder="请粘贴岗位职责、任职要求、技术栈等内容...",
        )
    with right:
        uploaded_resume_file = st.file_uploader(
            "上传简历文件（支持 TXT / PDF / DOCX，可选）",
            type=["txt", "pdf", "docx"],
        )
        resume_text = st.text_area(
            "个人简历",
            key="resume_text",
            height=360,
            placeholder="请粘贴简历中的教育背景、技能、项目经历、实习经历等内容...",
        )
        if uploaded_resume_file is not None:
            try:
                parsed_resume_text = DocumentParserTool().parse_uploaded_file(uploaded_resume_file)
            except ValueError as exc:
                st.error(f"简历文件解析失败：{exc} 你仍然可以改用下方手动粘贴的简历文本。")
            else:
                resume_text = parsed_resume_text
                st.success(f"已成功解析简历文件，提取文本约 {len(parsed_resume_text)} 字。")

    analyze_clicked = st.button("开始分析", type="primary", use_container_width=True)
    return workflow_mode, target_role, jd_text, resume_text, enable_llm_enhancement, application_metadata, analyze_clicked


def render_application_record_inputs() -> dict[str, str]:
    with st.expander("投递记录信息（可选）", expanded=False):
        st.caption("这些信息只用于本地 SQLite 投递记录，不影响匹配评分。")
        company_name = st.text_input("公司名称", key="company_name", placeholder="例如：某某科技")
        job_title = st.text_input("岗位名称", key="job_title", placeholder="例如：AI 产品实习生")
        status = st.selectbox("当前投递状态", APPLICATION_STATUSES, index=0, key="application_status")
        notes = st.text_area("备注", key="application_notes", height=80, placeholder="例如：待补充项目截图、HR 已沟通等")
    return {
        "company_name": company_name,
        "job_title": job_title,
        "status": status,
        "notes": notes,
    }


def get_llm_config_warning() -> str | None:
    client = LLMClient.from_env(enabled_override=True)
    missing_items: list[str] = []
    if not client.api_key:
        missing_items.append("LLM_API_KEY")
    if not client.model:
        missing_items.append("LLM_MODEL")
    if client.provider.lower() != "openai" and not client.base_url:
        missing_items.append("LLM_BASE_URL")
    if not missing_items:
        return None
    return (
        "已勾选 LLM 增强，但环境变量未完整配置："
        f"{'、'.join(missing_items)}。本次运行会自动回退到规则版内容。"
    )


def render_metric_summary(result: dict[str, object]) -> None:
    target_role = str(result["target_role"])
    score = float(result["score"])
    level = str(result["level"])
    core_hit_count = int(result["core_hit_count"])
    jd_core_count = int(result["jd_core_count"])

    st.subheader("分析概览")
    st.caption(f"目标岗位类型：{target_role}")
    score_col, level_col, gap_col = st.columns(3)
    score_col.metric("最终综合匹配度", f"{score:.2f} / 100")
    level_col.metric("匹配等级", level)
    gap_col.metric("核心命中数量", f"{core_hit_count} / {jd_core_count}")
    st.progress(min(max(score / 100, 0.0), 1.0))

    level_type = str(result["level_type"])
    message = str(result["match_description"])
    if level_type == "success":
        st.success(message)
    elif level_type == "warning":
        st.warning(message)
    else:
        st.error(message)


def render_agent_workflow_status(workflow_result: dict[str, object] | None) -> None:
    if not workflow_result:
        return

    agent_trace = workflow_result.get("agent_trace", [])
    workflow_label = format_workflow_label(workflow_result.get("workflow_type", "rule_based"))

    with st.expander("Agent 工作流执行过程", expanded=False):
        st.caption(f"当前工作流：{workflow_label}")
        if agent_trace:
            for trace_item in agent_trace:
                status = trace_item.get("status", "unknown")
                marker = "✅" if status == "completed" else "待执行"
                st.markdown(f"{marker} {trace_item.get('step', 'Unknown Agent')}：{trace_item.get('output_summary', '')}")
        else:
            st.caption("暂无 Agent 工作流状态。")


def render_llm_status(workflow_result: dict[str, object] | None) -> None:
    if not workflow_result:
        return

    llm_status = workflow_result.get("llm_status", {})
    if not isinstance(llm_status, dict) or not llm_status.get("enabled", False):
        st.caption("LLM 增强：未启用")
        return

    application_status = str(llm_status.get("application_agent", "disabled"))
    interview_status = str(llm_status.get("interview_agent", "disabled"))
    if application_status == "success" and interview_status == "success":
        st.success("LLM 增强：已启用，调用成功。评分、关键词和匹配等级仍由规则版计算。")
    elif "success" in {application_status, interview_status}:
        st.info("LLM 增强：已启用，部分内容生成成功；失败部分已回退规则版。")
    else:
        st.warning("LLM 增强：调用失败，已回退规则版。请检查 API Key、模型名和 Base URL 配置。")

    errors = collect_llm_errors(workflow_result)
    if errors:
        with st.expander("查看 LLM 调用提示", expanded=False):
            for error in errors:
                st.caption(error)


def collect_llm_errors(workflow_result: dict[str, object]) -> list[str]:
    errors: list[str] = []
    for section_name in ["application_materials", "interview_preparation"]:
        section = workflow_result.get(section_name, {})
        if isinstance(section, dict):
            error = section.get("llm_error")
            if error:
                errors.append(str(error))
    return errors


def render_agent_trace(workflow_result: dict[str, object] | None) -> None:
    if not workflow_result:
        return

    agent_trace = workflow_result.get("agent_trace", [])
    workflow_label = format_workflow_label(workflow_result.get("workflow_type", "rule_based"))
    with st.expander("Agent 执行轨迹 / Agent Trace", expanded=False):
        st.caption(f"当前工作流：{workflow_label}")
        st.caption("Trace 仅记录每个 Agent 的输入摘要、输出摘要和关键数字，不保存完整简历或完整 JD。")
        if not agent_trace:
            st.info("暂无 Agent Trace。")
        else:
            for index, trace_item in enumerate(agent_trace, start=1):
                st.markdown(f"#### {index}. {trace_item.get('step', 'Unknown Agent')}")
                st.markdown(f"- 状态：{trace_item.get('status', 'unknown')}")
                st.markdown(f"- 输入摘要：{trace_item.get('input_summary', '')}")
                st.markdown(f"- 输出摘要：{trace_item.get('output_summary', '')}")
                details = trace_item.get("details", {})
                if details:
                    st.markdown("- 关键细节：")
                    for key, value in details.items():
                        st.markdown(f"  - `{key}`：{format_trace_detail(value)}")
                st.divider()

        trace_markdown = build_agent_trace_markdown(workflow_result)
        st.download_button(
            label="下载 agent_trace.md",
            data=trace_markdown,
            file_name="agent_trace.md",
            mime="text/markdown",
            use_container_width=True,
        )


def format_trace_detail(value: object) -> str:
    if isinstance(value, dict):
        if not value:
            return "无"
        return "；".join(f"{key}={item}" for key, item in value.items())
    if isinstance(value, list):
        return "、".join(str(item) for item in value) if value else "无"
    return str(value)


def render_score_breakdown(result: dict[str, object]) -> None:
    st.subheader("匹配度构成")
    st.markdown(
        '<p class="section-note">综合匹配度 = 0.6 × 核心能力覆盖率 + 0.4 × TF-IDF 文本相似度。</p>',
        unsafe_allow_html=True,
    )
    tfidf_col, coverage_col, final_col = st.columns(3)
    tfidf_col.metric("TF-IDF 文本相似度", f"{float(result['tfidf_score']):.2f} / 100")
    coverage_col.metric("核心能力覆盖率", f"{float(result['core_coverage_score']):.2f} / 100")
    final_col.metric("最终综合匹配度", f"{float(result['score']):.2f} / 100")


def render_keywords(result: dict[str, object]) -> None:
    st.subheader("关键词分析")
    st.markdown(
        '<p class="section-note">关键词表格会优先展示领域关键词，再展示普通 TF-IDF 关键词。</p>',
        unsafe_allow_html=True,
    )

    jd_keywords = result["jd_keywords"]
    resume_keywords = result["resume_keywords"]

    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("#### 岗位关键词 Top 20")
        st.dataframe(keyword_table(jd_keywords), hide_index=True, use_container_width=True)
    with right:
        st.markdown("#### 简历关键词 Top 20")
        st.dataframe(keyword_table(resume_keywords), hide_index=True, use_container_width=True)


def render_missing_keywords(result: dict[str, object]) -> None:
    st.subheader("能力缺口分类")
    st.markdown(
        '<p class="section-note">缺失关键词只展示领域关键词白名单中的核心能力，减少泛词干扰。</p>',
        unsafe_allow_html=True,
    )

    categorized_missing = result["missing_keyword_categories"]
    if not result["missing_keywords"]:
        st.success("暂未发现明显核心能力缺口。")
        return

    columns = st.columns(len(DOMAIN_CATEGORIES))
    for index, category in enumerate(DOMAIN_CATEGORIES):
        with columns[index]:
            st.markdown(f"#### {category}")
            keywords = categorized_missing.get(category, [])
            if keywords:
                for keyword in keywords:
                    st.markdown(f"- {keyword}")
            else:
                st.caption("暂无")


def render_suggestions_and_questions(result: dict[str, object]) -> None:
    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("简历优化建议")
        for suggestion in result["suggestions"]:
            st.markdown(f"- {suggestion}")

        st.markdown("#### 简历项目经历改写建议")
        for suggestion in result["rewrite_suggestions"]:
            st.markdown(f"- {suggestion}")

    with right:
        st.subheader("预测面试问题")
        for question in result["questions"]:
            st.markdown(f"- {question}")


def render_job_search_materials(
    result: dict[str, object],
    workflow_result: dict[str, object] | None = None,
) -> None:
    st.subheader("针对该岗位的简历项目经历改写示例")
    st.markdown(
        '<p class="section-note">以下 bullet 由岗位类型、JD 关键词、简历关键词和核心缺口通过规则模板生成，可作为简历项目经历初稿。</p>',
        unsafe_allow_html=True,
    )
    for bullet in result["project_experience_bullets"]:
        st.markdown(f"- {bullet}")

    st.divider()
    left, right = st.columns(2, gap="large")
    greeting_messages = result["greeting_messages"]
    with left:
        st.subheader("投递平台打招呼语")
        for title, message in greeting_messages.items():
            st.markdown(f"#### {title}")
            st.write(message)

    with right:
        st.subheader("60 秒面试自我介绍草稿")
        st.write(result["self_intro"])

    render_llm_enhanced_materials(workflow_result)
    render_llm_enhanced_interview(workflow_result)


def render_llm_enhanced_materials(workflow_result: dict[str, object] | None) -> None:
    if not workflow_result:
        return
    application_materials = workflow_result.get("application_materials", {})
    if not isinstance(application_materials, dict):
        return
    enhanced = application_materials.get("llm_enhanced_materials") or application_materials.get("llm_enhanced")
    if not _has_llm_content(enhanced):
        return

    with st.expander("LLM 增强版求职材料", expanded=False):
        if isinstance(enhanced, dict):
            resume_material = str(enhanced.get("resume_material", "")).strip()
            greeting_material = str(enhanced.get("greeting_material", "")).strip()
            if resume_material:
                st.markdown(resume_material)
            if greeting_material:
                st.markdown("### LLM 增强版打招呼语")
                st.markdown(greeting_material)


def render_llm_enhanced_interview(workflow_result: dict[str, object] | None) -> None:
    if not workflow_result:
        return
    interview_preparation = workflow_result.get("interview_preparation", {})
    if not isinstance(interview_preparation, dict):
        return
    enhanced = interview_preparation.get("llm_enhanced_interview") or interview_preparation.get("llm_enhanced")
    if not _has_llm_content(enhanced):
        return

    with st.expander("LLM 增强版面试准备", expanded=False):
        if isinstance(enhanced, dict):
            interview_material = str(enhanced.get("interview_material", "")).strip()
            self_intro = str(enhanced.get("self_intro", "")).strip()
            if interview_material:
                st.markdown(interview_material)
            if self_intro:
                st.markdown("### LLM 增强版 60 秒自我介绍")
                st.write(self_intro)


def _has_llm_content(value: object) -> bool:
    if isinstance(value, dict):
        return any(str(item).strip() for item in value.values())
    return bool(str(value).strip()) if value is not None else False


def render_download_report(result: dict[str, object]) -> None:
    report = build_markdown_report(result)
    st.divider()
    st.subheader("下载分析报告")
    st.markdown('<p class="section-note">报告包含匹配度、关键词、能力缺口、简历建议和面试问题，可作为投递前复盘材料。</p>', unsafe_allow_html=True)
    st.download_button(
        label="下载 analysis_report.md",
        data=report,
        file_name="analysis_report.md",
        mime="text/markdown",
        use_container_width=True,
    )


def render_save_application_record(
    result: dict[str, object],
    workflow_result: dict[str, object] | None,
    jd_text: str,
    resume_text: str,
    application_metadata: dict[str, str],
) -> None:
    if not workflow_result:
        return

    st.divider()
    st.subheader("保存投递记录")
    st.markdown(
        '<p class="section-note">保存后会写入本地 SQLite 数据库，仅用于个人投递复盘，不会自动投递。</p>',
        unsafe_allow_html=True,
    )
    company_name = application_metadata.get("company_name", "").strip() or "未填写公司"
    job_title = application_metadata.get("job_title", "").strip() or "未填写岗位"
    status = application_metadata.get("status", "待投递")
    st.caption(f"待保存：{company_name}｜{job_title}｜状态：{status}")
    if st.button("保存本次分析到投递记录", use_container_width=True):
        try:
            record_id = ApplicationStore().save_record(
                build_application_record(result, workflow_result, jd_text, resume_text, application_metadata)
            )
        except Exception as exc:
            st.error(f"保存投递记录失败：{exc}")
        else:
            st.success(f"已保存到本地投递记录，记录 ID：{record_id}")


def build_application_record(
    result: dict[str, object],
    workflow_result: dict[str, object],
    jd_text: str,
    resume_text: str,
    application_metadata: dict[str, str],
) -> dict[str, object]:
    llm_status = workflow_result.get("llm_status", {})
    llm_enabled = bool(llm_status.get("enabled", False)) if isinstance(llm_status, dict) else False
    return {
        "company_name": application_metadata.get("company_name", ""),
        "job_title": application_metadata.get("job_title", ""),
        "role_type": result.get("target_role", ""),
        "workflow_type": workflow_result.get("workflow_type", "rule_based"),
        "llm_enabled": llm_enabled,
        "score": result.get("score", 0.0),
        "tfidf_score": result.get("tfidf_score", 0.0),
        "core_coverage_score": result.get("core_coverage_score", 0.0),
        "level": result.get("level", ""),
        "matched_keywords_count": result.get("core_hit_count", 0),
        "total_core_keywords": result.get("jd_core_count", 0),
        "missing_keywords": result.get("missing_keywords", []),
        "jd_preview": compact_preview(jd_text),
        "resume_preview": compact_preview(resume_text),
        "analysis_report": build_markdown_report(result),
        "agent_trace_report": build_agent_trace_markdown(workflow_result),
        "status": application_metadata.get("status", "待投递"),
        "notes": application_metadata.get("notes", ""),
    }


def compact_preview(text: str, limit: int = 500) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= limit:
        return cleaned
    return f"{cleaned[:limit]}..."


def render_application_history() -> None:
    with st.expander("历史投递记录 / Application History", expanded=False):
        try:
            store = ApplicationStore()
            records = store.list_records(limit=20)
        except Exception as exc:
            st.error(f"读取历史投递记录失败：{exc}")
            return

        st.caption("最近 20 条本地记录。历史记录不会影响当前分析流程，也不会触发自动投递。")
        history_markdown = build_application_history_markdown(records)
        st.download_button(
            label="下载 application_history.md",
            data=history_markdown,
            file_name="application_history.md",
            mime="text/markdown",
            use_container_width=True,
        )

        if not records:
            st.info("暂无历史投递记录。完成一次分析后，可以将结果保存到本地记录。")
            return

        st.dataframe(
            format_history_rows(records),
            hide_index=True,
            use_container_width=True,
        )

        record_options = {format_record_label(record): int(record["id"]) for record in records}
        selected_label = st.selectbox("选择记录", list(record_options.keys()), key="history_selected_record")
        selected_record_id = record_options[selected_label]

        update_col, delete_col = st.columns(2, gap="large")
        with update_col:
            st.markdown("#### 更新状态")
            new_status = st.selectbox("新状态", APPLICATION_STATUSES, key="history_new_status")
            new_notes = st.text_area(
                "更新备注（留空则不覆盖原备注）",
                key="history_new_notes",
                height=90,
            )
            if st.button("更新状态", use_container_width=True):
                try:
                    updated = store.update_status(
                        selected_record_id,
                        new_status,
                        notes=new_notes.strip() or None,
                    )
                except Exception as exc:
                    st.error(f"更新投递状态失败：{exc}")
                else:
                    if updated:
                        st.success("投递状态已更新。")
                        st.rerun()
                    else:
                        st.warning("未找到对应记录，可能已被删除。")

        with delete_col:
            st.markdown("#### 删除记录")
            st.warning("删除记录不可恢复，请确认后再操作。")
            confirm_delete = st.checkbox("我确认删除所选记录", key="history_confirm_delete")
            if st.button("删除记录", use_container_width=True, disabled=not confirm_delete):
                try:
                    deleted = store.delete_record(selected_record_id)
                except Exception as exc:
                    st.error(f"删除投递记录失败：{exc}")
                else:
                    if deleted:
                        st.success("投递记录已删除。")
                        st.rerun()
                    else:
                        st.warning("未找到对应记录，可能已被删除。")


def format_history_rows(records: list[dict]) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for record in records:
        rows.append(
            {
                "时间": record.get("created_at", ""),
                "公司": record.get("company_name") or "未填写公司",
                "岗位": record.get("job_title") or "未填写岗位",
                "匹配度": f"{float(record.get('score', 0.0)):.2f}",
                "匹配等级": record.get("level", ""),
                "状态": record.get("status", "待投递"),
                "备注": record.get("notes", ""),
            }
        )
    return rows


def format_record_label(record: dict) -> str:
    company_name = record.get("company_name") or "未填写公司"
    job_title = record.get("job_title") or "未填写岗位"
    score = f"{float(record.get('score', 0.0)):.2f}"
    status = record.get("status", "待投递")
    return f"#{record.get('id')}｜{company_name}｜{job_title}｜{score}｜{status}"


def render_report(
    result: dict[str, object],
    workflow_result: dict[str, object] | None = None,
    jd_text: str = "",
    resume_text: str = "",
    application_metadata: dict[str, str] | None = None,
) -> None:
    metadata = application_metadata or {}
    st.divider()
    render_metric_summary(result)
    render_llm_status(workflow_result)
    render_agent_workflow_status(workflow_result)
    render_agent_trace(workflow_result)
    st.divider()
    st.subheader("求职材料生成")
    render_job_search_materials(result, workflow_result)
    st.divider()
    st.subheader("能力缺口与优化建议")
    render_missing_keywords(result)
    st.divider()
    render_suggestions_and_questions(result)
    st.divider()
    with st.expander("查看详细关键词分析与匹配度构成", expanded=False):
        render_keywords(result)
        st.divider()
        render_score_breakdown(result)
    render_download_report(result)
    render_save_application_record(result, workflow_result, jd_text, resume_text, metadata)


def format_workflow_label(workflow_type: object) -> str:
    if str(workflow_type) == "langgraph":
        return LANGGRAPH_WORKFLOW
    return RULE_BASED_WORKFLOW


def run_workflow(
    workflow_mode: str,
    jd_text: str,
    resume_text: str,
    target_role: str,
    llm_enabled: bool = False,
) -> dict[str, object]:
    if workflow_mode == LANGGRAPH_WORKFLOW:
        return LangGraphJobApplicationWorkflow(llm_enabled=llm_enabled).run(jd_text, resume_text, target_role)
    return JobApplicationWorkflow(llm_enabled=llm_enabled).run(jd_text, resume_text, target_role)


def main() -> None:
    setup_jieba(get_jieba_custom_words())
    render_header()
    init_session_state()
    render_sidebar()

    (
        workflow_mode,
        target_role,
        jd_text,
        resume_text,
        enable_llm_enhancement,
        application_metadata,
        analyze_clicked,
    ) = render_inputs()
    if analyze_clicked:
        if not jd_text.strip() or not resume_text.strip():
            st.warning("请先填写岗位 JD 和个人简历后再开始分析。")
            return

        with st.spinner("正在分析关键词、综合匹配度、能力缺口和优化建议..."):
            try:
                workflow_result = run_workflow(
                    workflow_mode,
                    jd_text,
                    resume_text,
                    target_role,
                    llm_enabled=enable_llm_enhancement,
                )
                result = workflow_result["match_result"]
            except LangGraphUnavailableError as exc:
                st.error(str(exc))
                st.info("你可以先切换回 Rule-based Workflow 继续使用；安装 langgraph 后再尝试 LangGraph Workflow。")
                return
            except ValueError as exc:
                st.warning(str(exc))
                return
            except Exception as exc:
                if workflow_mode == LANGGRAPH_WORKFLOW:
                    st.error(f"LangGraph Workflow 运行失败：{exc}")
                    st.info("请切换回 Rule-based Workflow 继续使用，或检查 langgraph 依赖与本地环境。")
                    return
                raise
        st.session_state.latest_workflow_result = workflow_result
        st.session_state.latest_jd_text = jd_text
        st.session_state.latest_resume_text = resume_text
        render_report(
            result,
            workflow_result,
            jd_text=jd_text,
            resume_text=resume_text,
            application_metadata=application_metadata,
        )
    elif st.session_state.latest_workflow_result:
        workflow_result = st.session_state.latest_workflow_result
        result = workflow_result["match_result"]
        render_report(
            result,
            workflow_result,
            jd_text=st.session_state.latest_jd_text,
            resume_text=st.session_state.latest_resume_text,
            application_metadata=application_metadata,
        )
    else:
        st.info("点击“开始分析”后，将生成综合匹配度、能力缺口分类、简历建议、预测面试问题和可下载 Markdown 报告。")
    render_application_history()


if __name__ == "__main__":
    main()
