from __future__ import annotations

from llm.llm_client import LLMClient
from llm.prompt_templates import (
    SYSTEM_PROMPT,
    build_greeting_prompt,
    build_resume_suggestion_prompt,
)


class ApplicationAgent:
    """Package generated application materials from the existing match result."""

    def __init__(self, llm_client: LLMClient | None = None) -> None:
        self.llm_client = llm_client or LLMClient.from_env()

    def generate_application_materials(
        self,
        match_result: dict[str, object],
        jd_text: str,
        resume_text: str,
        role_type: str,
    ) -> dict[str, object]:
        greeting_messages = match_result.get("greeting_messages", {})
        rule_based = {
            "role_type": role_type,
            "jd_text": jd_text,
            "resume_text": resume_text,
            "suggestions": match_result.get("suggestions", []),
            "rewrite_suggestions": match_result.get("rewrite_suggestions", []),
            "project_experience_bullets": match_result.get("project_experience_bullets", []),
            "greeting_messages": greeting_messages,
            "boss_greeting": greeting_messages.get("简洁版（BOSS 直聘）", ""),
            "intern_platform_message": greeting_messages.get("正式版（实习僧 / 邮件 / 官网投递备注）", ""),
            "application_note": greeting_messages.get("正式版（实习僧 / 邮件 / 官网投递备注）", ""),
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
            "llm_enhanced_materials": llm_enhanced,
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

        resume_prompt = build_resume_suggestion_prompt(jd_text, resume_text, match_result, role_type)
        greeting_prompt = build_greeting_prompt(jd_text, resume_text, match_result, role_type)
        resume_material = self.llm_client.generate(resume_prompt, system_prompt=SYSTEM_PROMPT)
        resume_error = self.llm_client.last_error
        greeting_material = self.llm_client.generate(greeting_prompt, system_prompt=SYSTEM_PROMPT)
        greeting_error = self.llm_client.last_error

        enhanced = {
            "resume_material": resume_material or "",
            "greeting_material": greeting_material or "",
        }
        if resume_material or greeting_material:
            return enhanced, "success", resume_error or greeting_error

        return None, "failed", resume_error or greeting_error or "LLM 调用失败，已回退到规则版求职材料。"
