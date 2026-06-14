from __future__ import annotations


class ApplicationAgent:
    """Package generated application materials from the existing match result."""

    def generate_application_materials(
        self,
        match_result: dict[str, object],
        jd_text: str,
        resume_text: str,
        role_type: str,
    ) -> dict[str, object]:
        greeting_messages = match_result.get("greeting_messages", {})

        return {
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
