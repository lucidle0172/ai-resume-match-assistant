from __future__ import annotations

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from core.keyword_utils import (
    classify_missing_keywords,
    deduplicate_keyword_weights,
    extract_domain_keywords_from_text,
    find_missing_keywords,
    is_domain_keyword,
)
from core.material_generator import (
    generate_greeting_messages,
    generate_interview_questions,
    generate_project_experience_bullets,
    generate_resume_suggestions,
    generate_rewrite_suggestions,
    generate_self_intro,
)
from core.text_processing import normalize_keyword, tokenize_text


def build_tfidf(jd_text: str, resume_text: str) -> tuple[TfidfVectorizer, np.ndarray]:
    vectorizer = TfidfVectorizer(
        tokenizer=tokenize_text,
        token_pattern=None,
        lowercase=False,
        min_df=1,
    )
    tfidf_matrix = vectorizer.fit_transform([jd_text, resume_text])
    return vectorizer, tfidf_matrix


def calculate_tfidf_score(tfidf_matrix: np.ndarray) -> float:
    similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
    return round(float(similarity * 100), 2)


def calculate_core_coverage_score(jd_core_keywords: list[str], resume_core_keywords: list[str]) -> float:
    if not jd_core_keywords:
        return 0.0

    jd_core_set = set(jd_core_keywords)
    resume_core_set = set(resume_core_keywords)
    coverage = len(jd_core_set & resume_core_set) / len(jd_core_set)
    return round(float(coverage * 100), 2)


def calculate_final_match_score(
    tfidf_score: float,
    core_coverage_score: float,
    jd_core_keywords: list[str],
) -> float:
    if not jd_core_keywords:
        return tfidf_score
    return round(0.6 * core_coverage_score + 0.4 * tfidf_score, 2)


def get_match_level(score: float) -> tuple[str, str]:
    if score >= 70:
        return "高匹配", "success"
    if score >= 45:
        return "中等匹配", "warning"
    return "低匹配", "error"


def get_match_description(score: float) -> str:
    if score >= 70:
        return "当前简历与岗位匹配度较高，建议重点优化表达和量化成果。"
    if score >= 45:
        return "当前简历与岗位存在一定匹配基础，建议补充缺失技能和相关项目经历。"
    return "当前简历与岗位匹配度偏低，建议优先补充岗位核心技能和相关实践。"


def extract_top_keywords(
    vectorizer: TfidfVectorizer,
    tfidf_matrix: np.ndarray,
    doc_index: int,
    top_n: int = 20,
) -> list[tuple[str, float]]:
    feature_names = np.array(vectorizer.get_feature_names_out())
    weights = tfidf_matrix[doc_index].toarray().ravel()

    keywords: list[tuple[str, float]] = []
    for index, weight in enumerate(weights):
        if float(weight) <= 0:
            continue
        keyword = normalize_keyword(str(feature_names[index]))
        keywords.append((keyword, round(float(weight), 4)))

    # Domain terms are more meaningful for job search, so show them before generic TF-IDF terms.
    keywords.sort(key=lambda item: (0 if is_domain_keyword(item[0]) else 1, -item[1], item[0]))
    return deduplicate_keyword_weights(keywords)[:top_n]


def analyze_resume_match(
    jd_text: str,
    resume_text: str,
    target_role: str = "AI 提效工程师实习",
) -> dict[str, object]:
    if not tokenize_text(jd_text) or not tokenize_text(resume_text):
        raise ValueError("有效关键词不足，请补充更完整的岗位 JD 和简历内容。")

    vectorizer, tfidf_matrix = build_tfidf(jd_text, resume_text)
    tfidf_score = calculate_tfidf_score(tfidf_matrix)
    jd_core_keywords = extract_domain_keywords_from_text(jd_text)
    resume_core_keywords = extract_domain_keywords_from_text(resume_text)
    core_hit_keywords = [
        keyword
        for keyword in jd_core_keywords
        if keyword in set(resume_core_keywords)
    ]
    core_coverage_score = calculate_core_coverage_score(jd_core_keywords, resume_core_keywords)
    score = calculate_final_match_score(tfidf_score, core_coverage_score, jd_core_keywords)
    level, level_type = get_match_level(score)
    jd_keywords = extract_top_keywords(vectorizer, tfidf_matrix, doc_index=0)
    resume_keywords = extract_top_keywords(vectorizer, tfidf_matrix, doc_index=1)
    missing_keywords = find_missing_keywords(jd_core_keywords, resume_core_keywords)
    categorized_missing = classify_missing_keywords(missing_keywords)

    result: dict[str, object] = {
        "target_role": target_role,
        "score": score,
        "tfidf_score": tfidf_score,
        "core_coverage_score": core_coverage_score,
        "level": level,
        "level_type": level_type,
        "match_description": get_match_description(score),
        "jd_keywords": jd_keywords,
        "resume_keywords": resume_keywords,
        "jd_core_keywords": jd_core_keywords,
        "resume_core_keywords": resume_core_keywords,
        "core_hit_keywords": core_hit_keywords,
        "core_hit_count": len(core_hit_keywords),
        "jd_core_count": len(jd_core_keywords),
        "missing_keywords": missing_keywords,
        "missing_keyword_categories": categorized_missing,
        "suggestions": generate_resume_suggestions(
            missing_keywords,
            categorized_missing,
            score,
            get_match_description(score),
        ),
        "rewrite_suggestions": generate_rewrite_suggestions(categorized_missing),
        "questions": generate_interview_questions(jd_keywords, jd_core_keywords),
    }
    result["project_experience_bullets"] = generate_project_experience_bullets(target_role, result)
    result["greeting_messages"] = generate_greeting_messages(target_role, result)
    result["self_intro"] = generate_self_intro(target_role, result)
    return result
