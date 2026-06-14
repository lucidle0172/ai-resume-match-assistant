from __future__ import annotations


SYSTEM_PROMPT = (
    "你是面向中国互联网实习求职场景的求职材料改写助手。"
    "你只能基于用户简历、岗位 JD 和规则版匹配结果进行表达优化，"
    "不得编造不存在的经历、证书、公司、学校、指标或项目成果。"
)


def build_resume_suggestion_prompt(
    jd_text: str,
    resume_text: str,
    match_result: dict[str, object],
    role_type: str,
) -> str:
    return f"""请基于以下信息，生成中文的简历优化建议和项目经历改写草稿。

硬性要求：
1. 只能基于简历、JD 和规则版匹配结果改写，不要编造不存在的经历。
2. 不要夸大或写无法验证的成果；如果缺少量化指标，请提示“可补充”而不是直接编造数字。
3. 不要改变或重新计算匹配度、关键词命中、匹配等级。
4. 输出适合实习求职场景，语气真实、克制、可落地。

目标岗位类型：{role_type}

规则版匹配摘要：
- 综合匹配度：{match_result.get("score", "未提供")}
- 匹配等级：{match_result.get("level", "未提供")}
- 缺失关键词：{_format_list(match_result.get("missing_keywords", []))}
- 规则版简历建议：{_format_list(match_result.get("suggestions", []))}
- 规则版项目改写建议：{_format_list(match_result.get("rewrite_suggestions", []))}
- 规则版项目 bullet：{_format_list(match_result.get("project_experience_bullets", []))}

岗位 JD：
{_clip(jd_text)}

用户简历：
{_clip(resume_text)}

请按以下结构输出：
## 简历优化建议
- ...

## 项目经历改写草稿
- ...

## 投递备注优化
...
"""


def build_greeting_prompt(
    jd_text: str,
    resume_text: str,
    match_result: dict[str, object],
    role_type: str,
) -> str:
    return f"""请生成中文实习求职打招呼语，要求真实、克制、适合投递平台和邮件备注。

约束：
1. 只允许使用简历、JD 和规则版结果中已有信息，不要编造学校、公司、奖项、指标、上线结果。
2. 不要承诺无法验证的能力，不要写“精通”或过度营销表达。
3. 不要改变匹配分数、匹配等级或关键词结论。

目标岗位类型：{role_type}
匹配等级：{match_result.get("level", "未提供")}
规则版打招呼语：{_format_dict(match_result.get("greeting_messages", {}))}

岗位 JD：
{_clip(jd_text, 1600)}

用户简历：
{_clip(resume_text, 1600)}

请按以下结构输出：
## BOSS 直聘简洁版
...

## 实习僧/邮件正式版
...
"""


def build_interview_prompt(
    jd_text: str,
    resume_text: str,
    match_result: dict[str, object],
    role_type: str,
) -> str:
    return f"""请基于 JD、简历和规则版匹配结果，生成中文实习面试准备内容。

硬性要求：
1. 不要编造候选人没有写到的项目、实习、获奖或量化成果。
2. 只能围绕简历已有经历、JD 要求和规则版问题进行追问与回答框架优化。
3. 不要修改匹配分数、关键词命中或匹配等级。
4. 答案框架应适合实习候选人，表达诚实，允许说明“正在补充/学习”。

目标岗位类型：{role_type}
规则版预测问题：{_format_list(match_result.get("questions", []))}
缺失关键词：{_format_list(match_result.get("missing_keywords", []))}
规则版项目 bullet：{_format_list(match_result.get("project_experience_bullets", []))}

岗位 JD：
{_clip(jd_text)}

用户简历：
{_clip(resume_text)}

请按以下结构输出：
## 高频面试问题与回答思路
1. 问题：...
   回答思路：...

## 项目追问准备
- ...
"""


def build_self_intro_prompt(
    jd_text: str,
    resume_text: str,
    match_result: dict[str, object],
    role_type: str,
) -> str:
    return f"""请改写一版 60 秒中文实习面试自我介绍。

要求：
1. 只基于简历、JD 和规则版自我介绍，不要编造不存在的经历。
2. 不要使用夸大表达；没有量化指标时，不要创造数字。
3. 需要自然提到与岗位相关的项目、技术和学习补充方向。
4. 不要改变匹配评分、关键词体系或匹配等级。

目标岗位类型：{role_type}
规则版自我介绍：
{match_result.get("self_intro", "")}

岗位 JD：
{_clip(jd_text, 1400)}

用户简历：
{_clip(resume_text, 1800)}

请直接输出一段 60 秒左右的自我介绍，中文，真实克制。
"""


def _clip(text: str, limit: int = 2400) -> str:
    stripped = text.strip()
    if len(stripped) <= limit:
        return stripped
    return f"{stripped[:limit]}..."


def _format_list(value: object) -> str:
    if not isinstance(value, list) or not value:
        return "暂无"
    return "；".join(str(item) for item in value)


def _format_dict(value: object) -> str:
    if not isinstance(value, dict) or not value:
        return "暂无"
    return "；".join(f"{key}: {item}" for key, item in value.items())

