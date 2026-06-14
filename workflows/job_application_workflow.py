from __future__ import annotations

from agents.application_agent import ApplicationAgent
from agents.interview_agent import InterviewAgent
from agents.jd_agent import JDAgent
from agents.match_agent import MatchAgent
from agents.resume_agent import ResumeAgent
from llm.llm_client import LLMClient


class JobApplicationWorkflow:
    """Coordinate rule-based agents in a LangGraph-ready execution shape."""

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
        self.llm_client = llm_client or LLMClient.from_env(enabled_override=llm_enabled)
        self.resume_agent = resume_agent or ResumeAgent()
        self.jd_agent = jd_agent or JDAgent()
        self.match_agent = match_agent or MatchAgent()
        self.application_agent = application_agent or ApplicationAgent(llm_client=self.llm_client)
        self.interview_agent = interview_agent or InterviewAgent(llm_client=self.llm_client)

    def run(self, jd_text: str, resume_text: str, role_type: str) -> dict[str, object]:
        resume_profile = self.resume_agent.parse_resume(resume_text)
        jd_profile = self.jd_agent.analyze_jd(jd_text, role_type)
        match_result = self.match_agent.evaluate_match(jd_text, resume_text, role_type)
        application_materials = self.application_agent.generate_application_materials(
            match_result,
            jd_text,
            resume_text,
            role_type,
        )
        interview_preparation = self.interview_agent.generate_interview_preparation(
            match_result,
            jd_text,
            resume_text,
            role_type,
        )
        llm_status = self._build_llm_status(application_materials, interview_preparation)
        agent_trace = self._build_agent_trace(
            jd_text=jd_text,
            resume_text=resume_text,
            role_type=role_type,
            resume_profile=resume_profile,
            jd_profile=jd_profile,
            match_result=match_result,
            application_materials=application_materials,
            interview_preparation=interview_preparation,
            llm_status=llm_status,
        )

        return {
            "resume_profile": resume_profile,
            "jd_profile": jd_profile,
            "match_result": match_result,
            "application_materials": application_materials,
            "interview_preparation": interview_preparation,
            "llm_status": llm_status,
            "agent_trace": agent_trace,
            "workflow_type": "rule_based",
        }

    def _build_llm_status(
        self,
        application_materials: dict[str, object],
        interview_preparation: dict[str, object],
    ) -> dict[str, object]:
        return {
            "enabled": self.llm_client.enabled,
            "application_agent": application_materials.get("llm_status", "disabled"),
            "interview_agent": interview_preparation.get("llm_status", "disabled"),
        }

    def _build_agent_trace(
        self,
        jd_text: str,
        resume_text: str,
        role_type: str,
        resume_profile: dict[str, object],
        jd_profile: dict[str, object],
        match_result: dict[str, object],
        application_materials: dict[str, object],
        interview_preparation: dict[str, object],
        llm_status: dict[str, object],
    ) -> list[dict[str, object]]:
        application_llm_status = str(llm_status.get("application_agent", "disabled"))
        interview_llm_status = str(llm_status.get("interview_agent", "disabled"))
        return [
            {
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
            },
            {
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
            },
            {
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
            },
            {
                "step": "Application Agent",
                "status": "completed",
                "input_summary": "接收匹配结果、能力缺口和岗位类型，用于整理投递材料。",
                "output_summary": (
                    "规则版求职材料生成完成，"
                    f"LLM 增强 {application_llm_status}。"
                ),
                "details": {
                    "suggestion_count": len(application_materials.get("suggestions", [])),
                    "rewrite_suggestion_count": len(application_materials.get("rewrite_suggestions", [])),
                    "project_bullet_count": len(application_materials.get("project_experience_bullets", [])),
                    "greeting_message_count": len(application_materials.get("greeting_messages", {})),
                    "llm_status": application_llm_status,
                },
            },
            {
                "step": "Interview Agent",
                "status": "completed",
                "input_summary": "接收匹配结果和生成材料，用于准备面试表达。",
                "output_summary": (
                    "规则版面试准备完成，"
                    f"LLM 增强 {interview_llm_status}。"
                ),
                "details": {
                    "question_count": len(interview_preparation.get("questions", [])),
                    "self_intro_length": len(str(interview_preparation.get("self_intro", ""))),
                    "project_talking_point_count": len(interview_preparation.get("project_talking_points", [])),
                    "llm_status": interview_llm_status,
                },
            },
        ]
