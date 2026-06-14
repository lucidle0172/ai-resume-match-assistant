from __future__ import annotations

from llm.llm_client import LLMClient
from llm.prompt_templates import SYSTEM_PROMPT, build_interview_prompt, build_self_intro_prompt


class InterviewAgent:
    """Package interview preparation content from the existing match result."""

    def __init__(self, llm_client: LLMClient | None = None) -> None:
        self.llm_client = llm_client or LLMClient.from_env()

    def generate_interview_preparation(
        self,
        match_result: dict[str, object],
        jd_text: str,
        resume_text: str,
        role_type: str,
    ) -> dict[str, object]:
        rule_based = {
            "role_type": role_type,
            "jd_text": jd_text,
            "resume_text": resume_text,
            "questions": match_result.get("questions", []),
            "self_intro": match_result.get("self_intro", ""),
            "project_talking_points": match_result.get("project_experience_bullets", []),
        }
        llm_enhanced, llm_status, llm_error = self._generate_llm_enhancement(
            match_result=match_result,
            jd_text=jd_text,
            resume_text=resume_text,
            role_type=role_type,
        )

        return {
            **rule_based,
            "rule_based": rule_based,
            "llm_enhanced": llm_enhanced,
            "llm_enhanced_interview": llm_enhanced,
            "llm_status": llm_status,
            "llm_error": llm_error,
        }

    def _generate_llm_enhancement(
        self,
        match_result: dict[str, object],
        jd_text: str,
        resume_text: str,
        role_type: str,
    ) -> tuple[dict[str, str] | None, str, str | None]:
        if not self.llm_client.enabled:
            return None, "disabled", None

        interview_prompt = build_interview_prompt(jd_text, resume_text, match_result, role_type)
        self_intro_prompt = build_self_intro_prompt(jd_text, resume_text, match_result, role_type)
        interview_material = self.llm_client.generate(interview_prompt, system_prompt=SYSTEM_PROMPT)
        interview_error = self.llm_client.last_error
        self_intro_material = self.llm_client.generate(self_intro_prompt, system_prompt=SYSTEM_PROMPT)
        self_intro_error = self.llm_client.last_error

        enhanced = {
            "interview_material": interview_material or "",
            "self_intro": self_intro_material or "",
        }
        if interview_material or self_intro_material:
            return enhanced, "success", interview_error or self_intro_error

        return None, "failed", interview_error or self_intro_error or "LLM 调用失败，已回退到规则版面试准备。"
