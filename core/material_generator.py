from __future__ import annotations

from core.keyword_utils import (
    GAP_CATEGORIES,
    deduplicate_keep_order,
    get_category_terms,
    get_domain_keyword_category,
    role_focus,
)
from core.text_processing import normalize_keyword


def format_terms(terms: list[str], limit: int = 4) -> str:
    selected = terms[:limit]
    return "、".join(f"「{term}」" for term in selected)


def generate_resume_suggestions(
    missing_keywords: list[str],
    categorized_missing: dict[str, list[str]],
    score: float,
    match_description: str | None = None,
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
    if match_description is None:
        if score >= 70:
            match_description = "当前简历与岗位匹配度较高，建议重点优化表达和量化成果。"
        elif score >= 45:
            match_description = "当前简历与岗位存在一定匹配基础，建议补充缺失技能和相关项目经历。"
        else:
            match_description = "当前简历与岗位匹配度偏低，建议优先补充岗位核心技能和相关实践。"
    suggestions.append(match_description)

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


def join_plain_terms(terms: list[str], fallback: str = "Python、Streamlit、scikit-learn") -> str:
    if not terms:
        return fallback
    return "、".join(terms)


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
