from __future__ import annotations

from core.keyword_utils import get_domain_keyword_category, extract_domain_keywords_from_text
from core.text_processing import tokenize_text


class JDAgent:
    """Analyze a job description without changing the existing scoring rules."""

    def analyze_jd(self, jd_text: str, role_type: str) -> dict[str, object]:
        tokens = tokenize_text(jd_text)
        requirement_keywords = extract_domain_keywords_from_text(jd_text)
        category_counts = self._count_categories(requirement_keywords)

        return {
            "raw_text": jd_text,
            "role_type": role_type,
            "tokens": tokens,
            "token_count": len(tokens),
            "job_keywords": requirement_keywords,
            "requirement_keywords": requirement_keywords,
            "requirement_keyword_count": len(requirement_keywords),
            "category_counts": category_counts,
        }

    def _count_categories(self, keywords: list[str]) -> dict[str, int]:
        counts: dict[str, int] = {}
        for keyword in keywords:
            category = get_domain_keyword_category(keyword) or "其他关键词"
            counts[category] = counts.get(category, 0) + 1
        return counts
