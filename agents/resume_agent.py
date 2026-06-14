from __future__ import annotations

from core.keyword_utils import get_domain_keyword_category, extract_domain_keywords_from_text
from core.text_processing import tokenize_text


class ResumeAgent:
    """Prepare resume text for downstream rule-based agents.

    The text can come from manual input or from DocumentParserTool parsing TXT,
    PDF, or DOCX resume files. File parsing stays in the tool layer; this agent
    only handles normalized resume text.
    """

    def parse_resume(self, resume_text: str) -> dict[str, object]:
        tokens = tokenize_text(resume_text)
        core_keywords = extract_domain_keywords_from_text(resume_text)
        category_counts = self._count_categories(core_keywords)

        return {
            "raw_text": resume_text,
            "tokens": tokens,
            "token_count": len(tokens),
            "core_keywords": core_keywords,
            "core_keyword_count": len(core_keywords),
            "category_counts": category_counts,
            "structured_info": {
                "ability_keywords": core_keywords,
                "keyword_categories": category_counts,
            },
        }

    def _count_categories(self, keywords: list[str]) -> dict[str, int]:
        counts: dict[str, int] = {}
        for keyword in keywords:
            category = get_domain_keyword_category(keyword) or "其他关键词"
            counts[category] = counts.get(category, 0) + 1
        return counts
