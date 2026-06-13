from __future__ import annotations

import re
from collections.abc import Iterable

import pandas as pd

from core.text_processing import normalize_keyword, normalize_text, synonym_map, tokenize_text


ROLE_OPTIONS = [
    "AI 提效工程师实习",
    "AI BP 实习",
    "AI 算法工程师实习",
    "数据分析实习",
    "产品运营实习",
    "通用实习岗位",
]

ROLE_FOCUS = {
    "AI 提效工程师实习": "业务理解、AI 工具落地和效率提升",
    "AI BP 实习": "业务需求沟通、AI 方案设计和跨团队协作",
    "AI 算法工程师实习": "模型训练、实验分析和算法项目实践",
    "数据分析实习": "数据处理、指标分析和可视化表达",
    "产品运营实习": "用户反馈、流程优化和运营提效",
    "通用实习岗位": "学习能力、工具使用和项目落地",
}

domain_keywords = {
    "编程与工具类": [
        "Python",
        "pandas",
        "numpy",
        "scikit-learn",
        "Streamlit",
        "Git",
        "Linux",
        "SQL",
        "Excel",
        "PyTorch",
        "TensorFlow",
        "OpenCV",
    ],
    "AI 与算法类": [
        "机器学习",
        "深度学习",
        "NLP",
        "自然语言处理",
        "LLM",
        "大语言模型",
        "Prompt",
        "Prompt Engineering",
        "RAG",
        "Agent",
        "向量检索",
        "FAISS",
        "BERT",
        "Transformer",
        "文本分类",
        "文本匹配",
        "推荐系统",
        "模型评估",
    ],
    "业务与产品类": [
        "需求分析",
        "业务沟通",
        "流程优化",
        "效果评估",
        "数据分析",
        "产品协作",
        "用户反馈",
        "方案设计",
        "自动化",
        "办公提效",
    ],
    "工程实践类": [
        "API",
        "部署",
        "README",
        "文档撰写",
        "测试",
        "代码规范",
        "原型开发",
        "Demo",
        "本地运行",
    ],
}

DOMAIN_CATEGORIES = list(domain_keywords.keys())
GAP_CATEGORIES = DOMAIN_CATEGORIES + ["其他关键词"]


def get_jieba_custom_words() -> list[str]:
    return sorted(
        {
            word
            for words in domain_keywords.values()
            for word in words
        }
        | set(synonym_map.keys())
        | set(synonym_map.values())
        | {
            "数据清洗",
            "特征工程",
            "向量数据库",
            "信息抽取",
            "A/B 测试",
            "cosine similarity",
            "TF-IDF",
            "tf-idf",
        },
        key=len,
        reverse=True,
    )


def ordered_domain_keywords() -> list[str]:
    ordered: list[str] = []
    seen: set[str] = set()
    for keywords in domain_keywords.values():
        for keyword in keywords:
            canonical = normalize_keyword(keyword)
            if canonical not in seen:
                seen.add(canonical)
                ordered.append(canonical)
    return ordered


def keyword_variants(canonical_keyword: str) -> list[str]:
    variants = {canonical_keyword.lower()}

    for keywords in domain_keywords.values():
        for keyword in keywords:
            if normalize_keyword(keyword) == canonical_keyword:
                variants.add(keyword.lower())

    for source, target in synonym_map.items():
        if normalize_keyword(source) == canonical_keyword or normalize_keyword(target) == canonical_keyword:
            variants.add(source.lower())
            variants.add(target.lower())

    return sorted(variants, key=len, reverse=True)


def contains_keyword(text: str, keyword: str) -> bool:
    if re.search(r"[a-zA-Z0-9+#.\-_]", keyword):
        pattern = rf"(?<![a-zA-Z0-9+#.\-_]){re.escape(keyword)}(?![a-zA-Z0-9+#.\-_])"
        return re.search(pattern, text) is not None
    return keyword in text


def extract_domain_keywords_from_text(text: str) -> list[str]:
    normalized_text = normalize_text(text).lower()
    token_set = set(tokenize_text(text))
    found: list[str] = []

    for canonical in ordered_domain_keywords():
        variants = keyword_variants(canonical)
        if canonical in token_set or any(contains_keyword(normalized_text, variant) for variant in variants):
            found.append(canonical)

    return found


def is_domain_keyword(keyword: str) -> bool:
    return normalize_keyword(keyword) in set(ordered_domain_keywords())


def get_domain_keyword_category(keyword: str) -> str | None:
    canonical = normalize_keyword(keyword)
    for category, keywords in domain_keywords.items():
        if canonical in {normalize_keyword(item) for item in keywords}:
            return category
    return None


def find_missing_keywords(jd_core_keywords: list[str], resume_core_keywords: list[str]) -> list[str]:
    resume_keyword_set = {normalize_keyword(keyword) for keyword in resume_core_keywords}
    return [
        normalize_keyword(keyword)
        for keyword in jd_core_keywords
        if normalize_keyword(keyword) not in resume_keyword_set
    ]


def classify_keyword(keyword: str) -> str:
    category = get_domain_keyword_category(keyword)
    return category or "其他关键词"


def classify_missing_keywords(missing_keywords: list[str]) -> dict[str, list[str]]:
    categorized = {category: [] for category in GAP_CATEGORIES}
    for keyword in missing_keywords:
        category = classify_keyword(keyword)
        categorized[category].append(keyword)
    return categorized


def get_category_terms(keywords: list[str], category: str, limit: int = 4) -> list[str]:
    terms = [keyword for keyword in keywords if get_domain_keyword_category(keyword) == category]
    return deduplicate_keep_order(terms)[:limit]


def role_focus(target_role: str) -> str:
    return ROLE_FOCUS.get(target_role, ROLE_FOCUS["通用实习岗位"])


def deduplicate_keep_order(items: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def deduplicate_keyword_weights(items: Iterable[tuple[str, float]]) -> list[tuple[str, float]]:
    best_weights: dict[str, float] = {}
    for keyword, weight in items:
        best_weights[keyword] = max(weight, best_weights.get(keyword, 0.0))
    return [(keyword, weight) for keyword, weight in items if best_weights.pop(keyword, None) == weight]


def keyword_table(keywords: list[tuple[str, float]]) -> pd.DataFrame:
    rows = [
        {
            "关键词": keyword,
            "类型": "领域关键词" if is_domain_keyword(keyword) else "普通关键词",
            "TF-IDF 权重": weight,
        }
        for keyword, weight in keywords
    ]
    return pd.DataFrame(rows)
