from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

import jieba
import numpy as np
import pandas as pd
import streamlit as st
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


APP_TITLE = "AI Resume Match Assistant｜AI 简历岗位匹配助手"
SAMPLE_DIR = Path(__file__).parent / "samples"
JD_SAMPLE_PATH = SAMPLE_DIR / "jd_ai_engineer.txt"
RESUME_SAMPLE_PATH = SAMPLE_DIR / "resume_sample.txt"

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

synonym_map = {
    "python": "Python",
    "llm": "LLM",
    "大模型": "大语言模型",
    "大语言模型": "LLM",
    "自然语言处理": "NLP",
    "nlp": "NLP",
    "prompt engineering": "Prompt Engineering",
    "prompt": "Prompt",
    "rag": "RAG",
    "agent": "Agent",
    "faiss": "FAISS",
    "streamlit": "Streamlit",
    "sklearn": "scikit-learn",
    "pytorch": "PyTorch",
    "tensorflow": "TensorFlow",
    "opencv": "OpenCV",
    "git": "Git",
    "linux": "Linux",
    "sql": "SQL",
    "excel": "Excel",
    "api": "API",
    "readme": "README",
    "demo": "Demo",
}

STOP_WORDS = {
    "的",
    "了",
    "和",
    "或",
    "与",
    "及",
    "等",
    "进行",
    "使用",
    "相关",
    "负责",
    "参与",
    "了解",
    "熟悉",
    "具备",
    "完成",
    "实现",
    "项目",
    "工作",
    "岗位",
    "要求",
    "职责",
    "能力",
    "经验",
    "基础",
    "方向",
    "工具",
    "模块",
    "系统",
    "方案",
    "过程",
    "说明",
    "包括",
    "例如",
    "通过",
    "基于",
    "支持",
    "提升",
    "优化",
    "分析",
    "文本",
    "简历",
    "匹配",
    "关键",
    "关键词",
    "一个",
    "一些",
    "以及",
    "掌握",
    "优先",
    "能够",
    "良好",
    "较强",
    "理解",
    "学习",
    "开发",
    "协作",
    "团队",
    "技术",
    "平台",
    "业务",
    "需求",
    "应用",
    "实习生",
    "任职",
    "名称",
    "同学",
    "建设",
    "功能",
    "a",
    "an",
    "the",
    "and",
    "or",
    "of",
    "to",
    "in",
    "for",
    "with",
    "on",
    "by",
    "is",
    "are",
    "be",
    "using",
    "use",
    "from",
    "you",
    "this",
    "that",
}

CUSTOM_WORDS = sorted(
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

TOKEN_PATTERN = re.compile(r"^[\u4e00-\u9fa5a-zA-Z0-9+#.\-_\s/]+$")


def setup_jieba() -> None:
    """Add domain words so jieba keeps important AI terms together."""
    for word in CUSTOM_WORDS:
        jieba.add_word(word)


def read_sample(path: Path) -> str:
    if path.exists():
        return path.read_text(encoding="utf-8")
    return ""


def normalize_text(text: str) -> str:
    text = text.replace("\u3000", " ")
    return re.sub(r"\s+", " ", text.strip())


def normalize_keyword(keyword: str) -> str:
    normalized = normalize_text(str(keyword))
    lookup = normalized.lower()
    seen: set[str] = set()

    while lookup in synonym_map and lookup not in seen:
        seen.add(lookup)
        normalized = synonym_map[lookup]
        lookup = normalized.lower()

    return normalized


def is_valid_token(token: str) -> bool:
    normalized = normalize_keyword(token)
    if not normalized or normalized.lower() in STOP_WORDS:
        return False
    if not TOKEN_PATTERN.match(normalized):
        return False
    if normalized.isdigit():
        return False
    # Keep common short technical terms such as AI, ML, NLP, C++.
    if len(normalized) <= 1 and not re.match(r"^[a-zA-Z+#]+$", normalized):
        return False
    return True


def tokenize_text(text: str) -> list[str]:
    normalized = normalize_text(text).lower()
    tokens = [normalize_keyword(word.strip()) for word in jieba.lcut(normalized)]
    return [token for token in tokens if is_valid_token(token)]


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


def format_terms(terms: list[str], limit: int = 4) -> str:
    selected = terms[:limit]
    return "、".join(f"「{term}」" for term in selected)


def generate_resume_suggestions(
    missing_keywords: list[str],
    categorized_missing: dict[str, list[str]],
    score: float,
) -> list[str]:
    suggestions: list[str] = []

    if missing_keywords:
        suggestions.append(f"建议优先补充 {format_terms(missing_keywords, 5)} 等核心能力证据，并落到项目经历或课程实验中。")
    else:
        suggestions.append("暂未发现明显核心能力缺口，建议继续补充项目难点、技术取舍和可量化结果。")

    programming_terms = categorized_missing["编程与工具类"]
    ai_terms = categorized_missing["AI 与算法类"]
    business_terms = categorized_missing["业务与产品类"]
    engineering_terms = categorized_missing["工程实践类"]

    if programming_terms:
        suggestions.append(f"建议在项目经历中写清 {format_terms(programming_terms, 3)} 的具体使用方式，例如输入数据、处理流程、页面或接口输出。")
    if ai_terms:
        suggestions.append(f"建议补充 {format_terms(ai_terms, 3)} 相关实践，并说明模型、算法或检索方案如何评估效果。")
    if business_terms:
        suggestions.append(f"建议突出 {format_terms(business_terms, 3)} 等业务协作能力，说明你如何从需求到指标验证推进项目。")
    if engineering_terms:
        suggestions.append(f"建议补充 {format_terms(engineering_terms, 3)} 等工程实践内容，提高项目可复现性和展示完整度。")

    suggestions.append("建议增加可量化成果，例如准确率、召回率、处理耗时、样本规模、自动化节省时间或报告生成效率。")
    suggestions.append(get_match_description(score))

    return deduplicate_keep_order(suggestions)[:8]


def has_any_keyword(keywords: list[str], target_keywords: set[str]) -> bool:
    normalized_targets = {normalize_keyword(keyword) for keyword in target_keywords}
    return bool({normalize_keyword(keyword) for keyword in keywords} & normalized_targets)


def generate_rewrite_suggestions(categorized_missing: dict[str, list[str]]) -> list[str]:
    missing_keywords = [
        keyword
        for category in GAP_CATEGORIES
        for keyword in categorized_missing.get(category, [])
    ]
    suggestions: list[str] = []

    if has_any_keyword(missing_keywords, {"Streamlit", "Demo", "原型开发"}):
        suggestions.append("建议补充“基于 Streamlit 搭建交互式工具原型，实现 JD 与简历输入、匹配度分析和报告下载”等描述。")
    if has_any_keyword(missing_keywords, {"Prompt", "Prompt Engineering", "LLM", "RAG", "Agent"}):
        suggestions.append("建议补充“围绕 Prompt Engineering、大语言模型应用或 RAG 检索增强生成进行学习和实践”的描述。")
    if has_any_keyword(missing_keywords, {"需求分析", "流程优化", "效果评估"}):
        suggestions.append("建议补充“从业务需求拆解、工具流程设计、效果验证等角度描述项目贡献”。")
    if has_any_keyword(missing_keywords, {"Git", "README", "测试", "代码规范"}):
        suggestions.append("建议补充“完善 README、运行说明、测试样例和代码结构，提高项目可复现性”。")

    fallback_suggestions = [
        "建议将项目经历改写为“问题背景 - 技术方案 - 个人贡献 - 结果指标”的结构，方便面试官快速理解。",
        "建议用量化表达说明工具带来的效率提升，例如分析耗时减少、关键词覆盖率提升或报告生成自动化。",
        "建议在项目描述中突出输入、处理流程、输出结果和验证指标，减少泛泛的技能罗列。",
        "建议补充一条可复现实验或运行记录，说明本地环境、示例数据和最终输出。",
    ]

    for suggestion in fallback_suggestions:
        if len(suggestions) >= 5:
            break
        suggestions.append(suggestion)

    return deduplicate_keep_order(suggestions)[:5]


def get_category_terms(keywords: list[str], category: str, limit: int = 4) -> list[str]:
    terms = [keyword for keyword in keywords if get_domain_keyword_category(keyword) == category]
    return deduplicate_keep_order(terms)[:limit]


def join_plain_terms(terms: list[str], fallback: str = "Python、Streamlit、scikit-learn") -> str:
    if not terms:
        return fallback
    return "、".join(terms)


def role_focus(target_role: str) -> str:
    return ROLE_FOCUS.get(target_role, ROLE_FOCUS["通用实习岗位"])


def generate_project_experience_bullets(
    target_role: str,
    result_context: dict[str, object],
) -> list[str]:
    jd_core_keywords = result_context["jd_core_keywords"]
    resume_core_keywords = result_context["resume_core_keywords"]
    missing_keywords = result_context["missing_keywords"]

    programming_terms = get_category_terms(resume_core_keywords + jd_core_keywords, "编程与工具类", 3)
    ai_terms = get_category_terms(resume_core_keywords + jd_core_keywords, "AI 与算法类", 4)
    business_terms = get_category_terms(resume_core_keywords + jd_core_keywords, "业务与产品类", 3)
    engineering_terms = get_category_terms(resume_core_keywords + jd_core_keywords, "工程实践类", 3)
    missing_text = join_plain_terms(missing_keywords[:3], "岗位核心能力")
    all_core_terms = set(resume_core_keywords + jd_core_keywords)

    if "Python" in all_core_terms and "Streamlit" in all_core_terms:
        tech_stack = "Python、Streamlit、scikit-learn"
    else:
        tech_stack = join_plain_terms(programming_terms, "Python、Streamlit、scikit-learn")
    ai_stack = join_plain_terms(ai_terms, "TF-IDF、余弦相似度、核心能力覆盖率")
    business_stack = join_plain_terms(business_terms, "需求分析、流程优化、效果评估")
    engineering_stack = join_plain_terms(engineering_terms, "README、测试、Demo")

    bullets = [
        f"基于 {tech_stack} 构建 JD-简历匹配工具，支持文本输入、评分、缺口识别和报告下载。",
        f"结合 {ai_stack} 实现综合评分，围绕 {missing_text} 输出简历建议和面试问题。",
    ]

    if target_role in {"AI 提效工程师实习", "AI BP 实习"}:
        bullets.append(
            f"围绕 {business_stack} 拆解求职流程，沉淀可复用的 AI 工具原型，支持材料优化提效。"
        )
    elif target_role == "AI 算法工程师实习":
        bullets.append(
            f"围绕文本匹配任务完成分词、特征提取和相似度计算，沉淀可复现的实验分析流程。"
        )
    elif target_role == "数据分析实习":
        bullets.append(
            "将 JD 与简历拆解为关键词、覆盖率和缺口类别，通过表格与报告输出分析结论。"
        )
    elif target_role == "产品运营实习":
        bullets.append(
            f"从求职用户痛点出发设计输入、分析和下载闭环，将结果转化为可执行的投递优化动作。"
        )
    else:
        bullets.append(
            f"完善 {engineering_stack} 等工程实践内容，补充示例数据和运行说明，提升项目可复现性。"
        )

    return deduplicate_keep_order(bullets)[:3]


def generate_greeting_messages(target_role: str, result_context: dict[str, object]) -> dict[str, str]:
    level = str(result_context["level"])
    focus = role_focus(target_role)
    resume_core_keywords = result_context["resume_core_keywords"]
    missing_keywords = result_context["missing_keywords"]
    preferred_terms = [
        keyword
        for keyword in ["Python", "Streamlit", "scikit-learn", "NLP", "LLM", "数据分析"]
        if keyword in resume_core_keywords
    ]
    matched_terms = join_plain_terms(preferred_terms[:3], "Python、文本处理、工具原型")
    missing_terms = join_plain_terms(missing_keywords[:2], "岗位核心能力")
    short_focus = {
        "AI 提效工程师实习": "AI 工具落地与提效",
        "AI BP 实习": "AI 方案与业务协作",
        "AI 算法工程师实习": "算法实验与模型评估",
        "数据分析实习": "数据分析与指标拆解",
        "产品运营实习": "用户反馈与流程优化",
        "通用实习岗位": "工具使用与项目落地",
    }.get(target_role, "工具使用与项目落地")

    if level == "高匹配":
        match_phrase = "与岗位要求匹配度较高"
    elif level == "中等匹配":
        match_phrase = f"与岗位要求具备一定匹配基础，正在补充 {missing_terms}"
    else:
        match_phrase = f"已有相关项目基础，正在补充 {missing_terms}"

    concise = (
        f"您好，我想应聘{target_role}。我有 {matched_terms} 相关项目实践，{match_phrase}。"
        f"对{short_focus}感兴趣，学习适应较快，期待沟通。"
    )
    formal = (
        f"您好，我正在投递{target_role}。我具备计算机相关背景，做过基于 Python 和 Streamlit 的简历岗位匹配分析工具，"
        f"涉及关键词提取、匹配度评分、能力缺口识别和报告生成。{match_phrase}，"
        f"后续会围绕{focus}继续完善实践能力，期待进一步沟通。"
    )

    return {"简洁版（BOSS 直聘）": concise, "正式版（实习僧 / 邮件 / 官网投递备注）": formal}


def generate_self_intro(target_role: str, result_context: dict[str, object]) -> str:
    resume_core_keywords = result_context["resume_core_keywords"]
    matched_terms = join_plain_terms(resume_core_keywords[:3], "Python、Streamlit、文本处理")

    if target_role in {"AI 提效工程师实习", "AI BP 实习"}:
        return (
            f"您好，我是计算机相关背景的实习候选人，熟悉 {matched_terms} 等工具。"
            "我做过 AI Resume Match Assistant 项目，用 Python 和 Streamlit 搭建交互式工具，支持 JD 与简历输入、匹配度分析、能力缺口识别和报告下载。"
            "这个项目让我更关注业务需求拆解、AI 工具落地和效率提升，也在持续补充 Prompt Engineering、RAG 等实践，希望在实习中把技术能力转化为业务价值。"
        )
    if target_role == "AI 算法工程师实习":
        return (
            f"您好，我是计算机相关背景的实习候选人，熟悉 {matched_terms} 等基础工具。"
            "我做过文本匹配和简历岗位分析项目，使用 jieba、TF-IDF、余弦相似度和核心能力覆盖率完成匹配评分，并输出关键词、缺口和面试问题。"
            "我对模型训练、实验分析和效果评估感兴趣，也在补充深度学习、BERT、Transformer 等实践，希望继续提升算法落地能力。"
        )
    if target_role == "数据分析实习":
        return (
            f"您好，我是计算机相关背景的实习候选人，熟悉 {matched_terms} 等数据处理工具。"
            "我做过简历岗位匹配分析项目，把 JD 和简历拆解成关键词、覆盖率、缺口类别和建议输出，并生成 Markdown 报告。"
            "这个过程锻炼了我从文本数据中抽取指标、解释结果和形成行动建议的能力，希望在实习中继续提升数据分析、业务理解和可视化表达。"
        )
    if target_role == "产品运营实习":
        return (
            f"您好，我是计算机相关背景的实习候选人，熟悉 {matched_terms} 等工具。"
            "我做过 AI Resume Match Assistant 项目，从求职用户痛点出发设计输入、分析、建议和报告下载流程，帮助用户定位简历与岗位差距。"
            "我关注用户反馈、流程优化和工具提效，也愿意在实习中承担需求整理、数据分析、内容优化和跨团队沟通工作。"
        )
    return (
        f"您好，我是计算机相关背景的实习候选人，熟悉 {matched_terms} 等工具。"
        "我做过 AI Resume Match Assistant 项目，能完成需求拆解、功能实现、本地调试和文档整理。"
        "项目中我实现了文本输入、关键词分析、匹配度评分、能力缺口分类、建议生成和报告下载。"
        "我学习适应较快，愿意从实际任务出发补充岗位技能，并转化为稳定产出。"
    )


def generate_interview_questions(
    jd_keywords: list[tuple[str, float]],
    jd_core_keywords: list[str],
) -> list[str]:
    keywords = deduplicate_keep_order(
        jd_core_keywords + [keyword for keyword, _ in jd_keywords]
    )[:8]
    if not keywords:
        return ["请介绍一个你最熟悉的项目，并说明它和目标岗位的关系。"]

    question_templates = [
        "你是否有「{keyword}」相关项目经验？请说明你负责的模块和最终产出。",
        "你如何使用「{keyword}」提升开发、分析或模型效果？",
        "你在项目中如何验证「{keyword}」方案的效果？使用了哪些指标？",
        "如果「{keyword}」相关方案效果不好，你会如何定位问题并迭代？",
        "请结合一个项目说明「{keyword}」在整体流程中的输入和输出。",
    ]

    questions = [
        template.format(keyword=keyword)
        for keyword, template in zip(keywords, question_templates * 2)
    ]
    questions.append("如果让你把这个项目上线给真实用户使用，你会优先补充哪些工程能力？")
    questions.append("请说明你简历中最能证明岗位匹配度的一段经历，以及它对应 JD 中哪些要求。")
    return questions[:10]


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
        "suggestions": generate_resume_suggestions(missing_keywords, categorized_missing, score),
        "rewrite_suggestions": generate_rewrite_suggestions(categorized_missing),
        "questions": generate_interview_questions(jd_keywords, jd_core_keywords),
    }
    result["project_experience_bullets"] = generate_project_experience_bullets(target_role, result)
    result["greeting_messages"] = generate_greeting_messages(target_role, result)
    result["self_intro"] = generate_self_intro(target_role, result)
    return result


def format_report_keywords(keywords: list[tuple[str, float]]) -> str:
    if not keywords:
        return "- 暂无"
    return "\n".join(f"- {keyword}：{weight:.4f}" for keyword, weight in keywords)


def format_report_categories(categorized_missing: dict[str, list[str]]) -> str:
    has_missing = any(categorized_missing.get(category) for category in GAP_CATEGORIES)
    if not has_missing:
        return "暂未发现明显核心能力缺口。"

    lines: list[str] = []
    for category in DOMAIN_CATEGORIES:
        keywords = categorized_missing.get(category, [])
        keyword_text = "、".join(keywords) if keywords else "暂无"
        lines.append(f"### {category}\n\n{keyword_text}")
    return "\n\n".join(lines)


def format_report_list(items: list[str]) -> str:
    if not items:
        return "- 暂无"
    return "\n".join(f"- {item}" for item in items)


def build_markdown_report(result: dict[str, object]) -> str:
    target_role = str(result["target_role"])
    score = float(result["score"])
    tfidf_score = float(result["tfidf_score"])
    core_coverage_score = float(result["core_coverage_score"])
    core_hit_count = int(result["core_hit_count"])
    jd_core_count = int(result["jd_core_count"])
    level = str(result["level"])
    jd_keywords = result["jd_keywords"]
    resume_keywords = result["resume_keywords"]
    categorized_missing = result["missing_keyword_categories"]
    suggestions = result["suggestions"]
    rewrite_suggestions = result["rewrite_suggestions"]
    questions = result["questions"]
    project_experience_bullets = result["project_experience_bullets"]
    greeting_messages = result["greeting_messages"]
    self_intro = str(result["self_intro"])

    return f"""# AI Resume Match Assistant 分析报告

## 0. 目标岗位类型

{target_role}

## 1. 岗位匹配度

- 最终综合匹配度：{score:.2f} / 100
- TF-IDF 文本相似度：{tfidf_score:.2f} / 100
- 核心能力覆盖率：{core_coverage_score:.2f} / 100
- 核心命中数量：{core_hit_count} / {jd_core_count}

综合匹配度 = 0.6 * 核心能力覆盖率 + 0.4 * TF-IDF 文本相似度。

## 2. 匹配等级

{level}

{result["match_description"]}

## 3. 岗位关键词

{format_report_keywords(jd_keywords)}

## 4. 简历关键词

{format_report_keywords(resume_keywords)}

## 5. 缺失关键词分类

{format_report_categories(categorized_missing)}

## 6. 简历优化建议

{format_report_list(suggestions)}

### 简历项目经历改写建议

{format_report_list(rewrite_suggestions)}

## 7. 针对该岗位的简历项目经历改写示例

{format_report_list(project_experience_bullets)}

## 8. 投递平台打招呼语

### 简洁版：适合 BOSS 直聘

{greeting_messages["简洁版（BOSS 直聘）"]}

### 正式版：适合实习僧 / 邮件 / 官网投递备注

{greeting_messages["正式版（实习僧 / 邮件 / 官网投递备注）"]}

## 9. 60 秒面试自我介绍草稿

{self_intro}

## 10. 预测面试问题

{format_report_list(questions)}
"""


def init_session_state() -> None:
    if "jd_text" not in st.session_state:
        st.session_state.jd_text = read_sample(JD_SAMPLE_PATH)
    if "resume_text" not in st.session_state:
        st.session_state.resume_text = read_sample(RESUME_SAMPLE_PATH)


def reset_to_samples() -> None:
    st.session_state.jd_text = read_sample(JD_SAMPLE_PATH)
    st.session_state.resume_text = read_sample(RESUME_SAMPLE_PATH)


def render_header() -> None:
    st.set_page_config(
        page_title=APP_TITLE,
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(
        """
        <style>
        .main .block-container {padding-top: 2rem; padding-bottom: 2rem;}
        div[data-testid="stMetric"] {
            background: #f8fafc;
            border: 1px solid #e5e7eb;
            border-radius: 8px;
            padding: 14px 16px;
        }
        .section-note {
            color: #475569;
            font-size: 0.95rem;
            margin-top: -0.35rem;
            margin-bottom: 0.65rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
    st.title(APP_TITLE)
    st.subheader("面向实习求职场景的 JD-简历匹配分析与投递材料生成工具")
    st.caption("基于 Python、Streamlit、TF-IDF、余弦相似度和岗位核心能力覆盖率实现，全程本地运行，不调用外部大模型 API。")


def render_sidebar() -> None:
    with st.sidebar:
        st.header("使用说明")
        st.write("1. 粘贴目标岗位 JD。")
        st.write("2. 粘贴个人简历或项目经历。")
        st.write("3. 点击“开始分析”，查看匹配度、能力缺口、简历建议和面试问题。")
        st.divider()
        st.button("加载示例文本", on_click=reset_to_samples, use_container_width=True)
        st.info("适合求职实习前快速定位简历缺口，也适合截图放入项目 README 或作品集。")
        st.divider()
        st.header("项目亮点")
        highlights = [
            "本地运行，不依赖外部 API",
            "支持 JD 与简历匹配度分析",
            "支持岗位核心能力覆盖率计算",
            "支持能力缺口分类和简历优化建议",
            "支持投递话术和面试自我介绍生成",
            "支持 Markdown 分析报告下载",
            "适合作为 AI-assisted coding 求职项目展示",
        ]
        for highlight in highlights:
            st.markdown(f"- {highlight}")


def render_inputs() -> tuple[str, str, str, bool]:
    st.subheader("输入材料")
    st.markdown(
        '<p class="section-note">建议保留 JD 中的职责、任职要求和技术栈；简历中重点放项目经历、技能和量化成果。</p>',
        unsafe_allow_html=True,
    )

    target_role = st.selectbox(
        "目标岗位类型",
        ROLE_OPTIONS,
        index=0,
        help="岗位类型会影响简历项目经历、打招呼语和自我介绍的表达风格。",
    )

    left, right = st.columns(2, gap="large")
    with left:
        jd_text = st.text_area(
            "岗位 JD",
            key="jd_text",
            height=360,
            placeholder="请粘贴岗位职责、任职要求、技术栈等内容...",
        )
    with right:
        resume_text = st.text_area(
            "个人简历",
            key="resume_text",
            height=360,
            placeholder="请粘贴简历中的教育背景、技能、项目经历、实习经历等内容...",
        )

    analyze_clicked = st.button("开始分析", type="primary", use_container_width=True)
    return target_role, jd_text, resume_text, analyze_clicked


def render_metric_summary(result: dict[str, object]) -> None:
    target_role = str(result["target_role"])
    score = float(result["score"])
    level = str(result["level"])
    core_hit_count = int(result["core_hit_count"])
    jd_core_count = int(result["jd_core_count"])

    st.subheader("分析概览")
    st.caption(f"目标岗位类型：{target_role}")
    score_col, level_col, gap_col = st.columns(3)
    score_col.metric("最终综合匹配度", f"{score:.2f} / 100")
    level_col.metric("匹配等级", level)
    gap_col.metric("核心命中数量", f"{core_hit_count} / {jd_core_count}")
    st.progress(min(max(score / 100, 0.0), 1.0))

    level_type = str(result["level_type"])
    message = str(result["match_description"])
    if level_type == "success":
        st.success(message)
    elif level_type == "warning":
        st.warning(message)
    else:
        st.error(message)


def render_score_breakdown(result: dict[str, object]) -> None:
    st.subheader("匹配度构成")
    st.markdown(
        '<p class="section-note">综合匹配度 = 0.6 × 核心能力覆盖率 + 0.4 × TF-IDF 文本相似度。</p>',
        unsafe_allow_html=True,
    )
    tfidf_col, coverage_col, final_col = st.columns(3)
    tfidf_col.metric("TF-IDF 文本相似度", f"{float(result['tfidf_score']):.2f} / 100")
    coverage_col.metric("核心能力覆盖率", f"{float(result['core_coverage_score']):.2f} / 100")
    final_col.metric("最终综合匹配度", f"{float(result['score']):.2f} / 100")


def render_keywords(result: dict[str, object]) -> None:
    st.subheader("关键词分析")
    st.markdown(
        '<p class="section-note">关键词表格会优先展示领域关键词，再展示普通 TF-IDF 关键词。</p>',
        unsafe_allow_html=True,
    )

    jd_keywords = result["jd_keywords"]
    resume_keywords = result["resume_keywords"]

    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("#### 岗位关键词 Top 20")
        st.dataframe(keyword_table(jd_keywords), hide_index=True, use_container_width=True)
    with right:
        st.markdown("#### 简历关键词 Top 20")
        st.dataframe(keyword_table(resume_keywords), hide_index=True, use_container_width=True)


def render_missing_keywords(result: dict[str, object]) -> None:
    st.subheader("能力缺口分类")
    st.markdown(
        '<p class="section-note">缺失关键词只展示领域关键词白名单中的核心能力，减少泛词干扰。</p>',
        unsafe_allow_html=True,
    )

    categorized_missing = result["missing_keyword_categories"]
    if not result["missing_keywords"]:
        st.success("暂未发现明显核心能力缺口。")
        return

    columns = st.columns(len(DOMAIN_CATEGORIES))
    for index, category in enumerate(DOMAIN_CATEGORIES):
        with columns[index]:
            st.markdown(f"#### {category}")
            keywords = categorized_missing.get(category, [])
            if keywords:
                for keyword in keywords:
                    st.markdown(f"- {keyword}")
            else:
                st.caption("暂无")


def render_suggestions_and_questions(result: dict[str, object]) -> None:
    left, right = st.columns(2, gap="large")
    with left:
        st.subheader("简历优化建议")
        for suggestion in result["suggestions"]:
            st.markdown(f"- {suggestion}")

        st.markdown("#### 简历项目经历改写建议")
        for suggestion in result["rewrite_suggestions"]:
            st.markdown(f"- {suggestion}")

    with right:
        st.subheader("预测面试问题")
        for question in result["questions"]:
            st.markdown(f"- {question}")


def render_job_search_materials(result: dict[str, object]) -> None:
    st.subheader("针对该岗位的简历项目经历改写示例")
    st.markdown(
        '<p class="section-note">以下 bullet 由岗位类型、JD 关键词、简历关键词和核心缺口通过规则模板生成，可作为简历项目经历初稿。</p>',
        unsafe_allow_html=True,
    )
    for bullet in result["project_experience_bullets"]:
        st.markdown(f"- {bullet}")

    st.divider()
    left, right = st.columns(2, gap="large")
    greeting_messages = result["greeting_messages"]
    with left:
        st.subheader("投递平台打招呼语")
        for title, message in greeting_messages.items():
            st.markdown(f"#### {title}")
            st.write(message)

    with right:
        st.subheader("60 秒面试自我介绍草稿")
        st.write(result["self_intro"])


def render_download_report(result: dict[str, object]) -> None:
    report = build_markdown_report(result)
    st.divider()
    st.subheader("下载分析报告")
    st.markdown('<p class="section-note">报告包含匹配度、关键词、能力缺口、简历建议和面试问题，可作为投递前复盘材料。</p>', unsafe_allow_html=True)
    st.download_button(
        label="下载 analysis_report.md",
        data=report,
        file_name="analysis_report.md",
        mime="text/markdown",
        use_container_width=True,
    )


def render_report(result: dict[str, object]) -> None:
    st.divider()
    render_metric_summary(result)
    st.divider()
    st.subheader("求职材料生成")
    render_job_search_materials(result)
    st.divider()
    st.subheader("能力缺口与优化建议")
    render_missing_keywords(result)
    st.divider()
    render_suggestions_and_questions(result)
    st.divider()
    with st.expander("查看详细关键词分析与匹配度构成", expanded=False):
        render_keywords(result)
        st.divider()
        render_score_breakdown(result)
    render_download_report(result)


def main() -> None:
    setup_jieba()
    render_header()
    init_session_state()
    render_sidebar()

    target_role, jd_text, resume_text, analyze_clicked = render_inputs()
    if analyze_clicked:
        if not jd_text.strip() or not resume_text.strip():
            st.warning("请先填写岗位 JD 和个人简历后再开始分析。")
            return

        with st.spinner("正在分析关键词、综合匹配度、能力缺口和优化建议..."):
            try:
                result = analyze_resume_match(jd_text, resume_text, target_role)
            except ValueError as exc:
                st.warning(str(exc))
                return
        render_report(result)
    else:
        st.info("点击“开始分析”后，将生成综合匹配度、能力缺口分类、简历建议、预测面试问题和可下载 Markdown 报告。")


if __name__ == "__main__":
    main()
