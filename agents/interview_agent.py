from __future__ import annotations


class InterviewAgent:
    """Package interview preparation content from the existing match result."""

    def generate_interview_preparation(
        self,
        match_result: dict[str, object],
        jd_text: str,
        resume_text: str,
        role_type: str,
    ) -> dict[str, object]:
        return {
            "role_type": role_type,
            "jd_text": jd_text,
            "resume_text": resume_text,
            "questions": match_result.get("questions", []),
            "self_intro": match_result.get("self_intro", ""),
            "project_talking_points": match_result.get("project_experience_bullets", []),
        }
