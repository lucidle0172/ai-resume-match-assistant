from __future__ import annotations

import re
from collections.abc import Iterable

import jieba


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

BASE_CUSTOM_WORDS = sorted(
    set(synonym_map.keys())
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


def setup_jieba(custom_words: Iterable[str] | None = None) -> None:
    """Add domain words so jieba keeps important AI terms together."""
    words = set(BASE_CUSTOM_WORDS)
    if custom_words:
        words.update(custom_words)

    for word in sorted(words, key=len, reverse=True):
        jieba.add_word(word)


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
