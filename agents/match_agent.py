from __future__ import annotations

from core.scoring import analyze_resume_match


class MatchAgent:
    """Run the existing deterministic matching engine."""

    def evaluate_match(self, jd_text: str, resume_text: str, role_type: str) -> dict[str, object]:
        return analyze_resume_match(jd_text, resume_text, role_type)
