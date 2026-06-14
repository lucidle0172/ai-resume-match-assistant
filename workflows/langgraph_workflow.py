from __future__ import annotations

from typing import TypedDict

from agents.application_agent import ApplicationAgent
from agents.interview_agent import InterviewAgent
from agents.jd_agent import JDAgent
from agents.match_agent import MatchAgent
from agents.resume_agent import ResumeAgent
from llm.llm_client import LLMClient

try:
    from langgraph.graph import END, START, StateGraph
except ImportError as exc:  # pragma: no cover - exercised when optional dependency is absent.
    END = "__end__"
    START = "__start__"
    StateGraph = None  # type: ignore[assignment]
    LANGGRAPH_IMPORT_ERROR: ImportError | None = exc
else:
    LANGGRAPH_IMPORT_ERROR = None


LANGGRAPH_AVAILABLE = LANGGRAPH_IMPORT_ERROR is None


class LangGraphUnavailableError(RuntimeError):
    """Raised when the optional LangGraph dependency is not available."""


class JobApplicationState(TypedDict, total=False):
    jd_text: str
    resume_text: str
    role_type: str
    resume_profile: dict[str, object]
    jd_profile: dict[str, object]
    match_result: dict[str, object]
    application_materials: dict[str, object]
    interview_preparation: dict[str, object]
    llm_status: dict[str, object]
    agent_trace: list[dict[str, object]]
    workflow_type: str


class LangGraphJobApplicationWorkflow:
    """Coordinate the existing rule-based agents through a LangGraph StateGraph."""

    def __init__(
        self,
        resume_agent: ResumeAgent | None = None,
        jd_agent: JDAgent | None = None,
        match_agent: MatchAgent | None = None,
        application_agent: ApplicationAgent | None = None,
        interview_agent: InterviewAgent | None = None,
        llm_client: LLMClient | None = None,
        llm_enabled: bool | None = None,
    ) -> None:
        if StateGraph is None:
            raise LangGraphUnavailableError(
                "LangGraph Workflow 暂不可用：未安装 langgraph。请运行 pip install -r requirements.txt，"
                "或在页面中切换回 Rule-based Workflow。"
            ) from LANGGRAPH_IMPORT_ERROR

        self.llm_client = llm_client or LLMClient.from_env(enabled_override=llm_enabled)
        self.resume_agent = resume_agent or ResumeAgent()
        self.jd_agent = jd_agent or JDAgent()
        self.match_agent = match_agent or MatchAgent()
        self.application_agent = application_agent or ApplicationAgent(llm_client=self.llm_client)
        self.interview_agent = interview_agent or InterviewAgent(llm_client=self.llm_client)
        self.graph = self._build_graph()

    def _build_graph(self):
        graph = StateGraph(JobApplicationState)
        graph.add_node("resume_node", self._resume_node)
        graph.add_node("jd_node", self._jd_node)
        graph.add_node("match_node", self._match_node)
        graph.add_node("application_node", self._application_node)
        graph.add_node("interview_node", self._interview_node)

        graph.add_edge(START, "resume_node")
        graph.add_edge("resume_node", "jd_node")
        graph.add_edge("jd_node", "match_node")
        graph.add_edge("match_node", "application_node")
        graph.add_edge("application_node", "interview_node")
        graph.add_edge("interview_node", END)
        return graph.compile()

    def run(self, jd_text: str, resume_text: str, role_type: str) -> dict[str, object]:
        initial_state: JobApplicationState = {
            "jd_text": jd_text,
            "resume_text": resume_text,
            "role_type": role_type,
            "agent_trace": [],
            "llm_status": {
                "enabled": self.llm_client.enabled,
                "application_agent": "disabled",
                "interview_agent": "disabled",
            },
            "workflow_type": "langgraph",
        }
        final_state = self.graph.invoke(initial_state)

        return {
            "resume_profile": final_state.get("resume_profile", {}),
            "jd_profile": final_state.get("jd_profile", {}),
            "match_result": final_state.get("match_result", {}),
            "application_materials": final_state.get("application_materials", {}),
            "interview_preparation": final_state.get("interview_preparation", {}),
            "llm_status": final_state.get("llm_status", {}),
            "agent_trace": final_state.get("agent_trace", []),
            "workflow_type": "langgraph",
        }

    def _resume_node(self, state: JobApplicationState) -> JobApplicationState:
        resume_text = state["resume_text"]
        resume_profile = self.resume_agent.parse_resume(resume_text)
        trace_item = {
            "step": "Resume Agent",
            "status": "completed",
            "input_summary": f"接收简历文本约 {len(resume_text)} 字，用于提取候选人能力关键词。",
            "output_summary": (
                f"完成简历解析，识别 {resume_profile.get('core_keyword_count', 0)} 个能力关键词。"
            ),
            "details": {
                "token_count": resume_profile.get("token_count", 0),
                "core_keyword_count": resume_profile.get("core_keyword_count", 0),
                "category_counts": resume_profile.get("category_counts", {}),
            },
        }
        return {
            "resume_profile": resume_profile,
            "agent_trace": self._append_trace(state, trace_item),
        }

    def _jd_node(self, state: JobApplicationState) -> JobApplicationState:
        jd_text = state["jd_text"]
        role_type = state["role_type"]
        jd_profile = self.jd_agent.analyze_jd(jd_text, role_type)
        trace_item = {
            "step": "JD Agent",
            "status": "completed",
            "input_summary": f"接收岗位类型「{role_type}」和 JD 文本约 {len(jd_text)} 字。",
            "output_summary": (
                f"完成岗位要求分析，识别 {jd_profile.get('requirement_keyword_count', 0)} 个岗位能力关键词。"
            ),
            "details": {
                "role_type": role_type,
                "token_count": jd_profile.get("token_count", 0),
                "requirement_keyword_count": jd_profile.get("requirement_keyword_count", 0),
                "category_counts": jd_profile.get("category_counts", {}),
            },
        }
        return {
            "jd_profile": jd_profile,
            "agent_trace": self._append_trace(state, trace_item),
        }

    def _match_node(self, state: JobApplicationState) -> JobApplicationState:
        jd_text = state["jd_text"]
        resume_text = state["resume_text"]
        role_type = state["role_type"]
        match_result = self.match_agent.evaluate_match(jd_text, resume_text, role_type)
        trace_item = {
            "step": "Match Agent",
            "status": "completed",
            "input_summary": "接收简历画像、岗位画像和原始文本，复用规则版匹配评分逻辑。",
            "output_summary": (
                f"完成匹配评估，综合匹配度 {float(match_result.get('score', 0.0)):.2f} / 100，"
                f"匹配等级为{match_result.get('level', '未知')}。"
            ),
            "details": {
                "score": match_result.get("score", 0.0),
                "tfidf_score": match_result.get("tfidf_score", 0.0),
                "core_coverage_score": match_result.get("core_coverage_score", 0.0),
                "level": match_result.get("level", ""),
                "missing_keyword_count": len(match_result.get("missing_keywords", [])),
            },
        }
        return {
            "match_result": match_result,
            "agent_trace": self._append_trace(state, trace_item),
        }

    def _application_node(self, state: JobApplicationState) -> JobApplicationState:
        match_result = state["match_result"]
        application_materials = self.application_agent.generate_application_materials(
            match_result,
            state["jd_text"],
            state["resume_text"],
            state["role_type"],
        )
        application_llm_status = str(application_materials.get("llm_status", "disabled"))
        llm_status = self._merge_llm_status(state, application_agent=application_llm_status)
        trace_item = {
            "step": "Application Agent",
            "status": "completed",
            "input_summary": "接收匹配结果、能力缺口和岗位类型，用于整理投递材料。",
            "output_summary": f"规则版求职材料生成完成，LLM 增强 {application_llm_status}。",
            "details": {
                "suggestion_count": len(application_materials.get("suggestions", [])),
                "rewrite_suggestion_count": len(application_materials.get("rewrite_suggestions", [])),
                "project_bullet_count": len(application_materials.get("project_experience_bullets", [])),
                "greeting_message_count": len(application_materials.get("greeting_messages", {})),
                "llm_status": application_llm_status,
            },
        }
        return {
            "application_materials": application_materials,
            "llm_status": llm_status,
            "agent_trace": self._append_trace(state, trace_item),
        }

    def _interview_node(self, state: JobApplicationState) -> JobApplicationState:
        match_result = state["match_result"]
        interview_preparation = self.interview_agent.generate_interview_preparation(
            match_result,
            state["jd_text"],
            state["resume_text"],
            state["role_type"],
        )
        interview_llm_status = str(interview_preparation.get("llm_status", "disabled"))
        llm_status = self._merge_llm_status(state, interview_agent=interview_llm_status)
        trace_item = {
            "step": "Interview Agent",
            "status": "completed",
            "input_summary": "接收匹配结果和生成材料，用于准备面试表达。",
            "output_summary": f"规则版面试准备完成，LLM 增强 {interview_llm_status}。",
            "details": {
                "question_count": len(interview_preparation.get("questions", [])),
                "self_intro_length": len(str(interview_preparation.get("self_intro", ""))),
                "project_talking_point_count": len(interview_preparation.get("project_talking_points", [])),
                "llm_status": interview_llm_status,
            },
        }
        return {
            "interview_preparation": interview_preparation,
            "llm_status": llm_status,
            "agent_trace": self._append_trace(state, trace_item),
            "workflow_type": "langgraph",
        }

    def _merge_llm_status(
        self,
        state: JobApplicationState,
        **updates: object,
    ) -> dict[str, object]:
        current = {
            "enabled": self.llm_client.enabled,
            "application_agent": "disabled",
            "interview_agent": "disabled",
        }
        current.update(state.get("llm_status", {}))
        current.update(updates)
        return current

    def _append_trace(
        self,
        state: JobApplicationState,
        trace_item: dict[str, object],
    ) -> list[dict[str, object]]:
        return [*state.get("agent_trace", []), trace_item]
