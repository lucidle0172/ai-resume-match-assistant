from __future__ import annotations

from core.keyword_utils import DOMAIN_CATEGORIES, GAP_CATEGORIES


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
