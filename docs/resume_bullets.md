# 简历项目描述版本

## 版本 A：偏 AI 提效工程师

### 项目名称

AI 求职投递智能体系统｜AI Resume Match & Application Agent

### 项目描述

面向实习求职场景，构建默认本地运行的 AI Agent 工作流系统，支持 Rule-based Workflow、LangGraph Workflow、可选 LLM 表达增强与本地投递记录，将 JD-简历匹配、能力缺口分析、投递材料生成、面试准备和投递历史管理整合为一条可解释的求职提效流程。

### 个人职责

- 设计 Resume Agent、JD Agent、Match Agent、Application Agent、Interview Agent 的任务边界和 Workflow 编排流程。
- 使用 LangGraph StateGraph 对 Agent 流程进行状态图编排，保持与规则版 Workflow 相同的节点顺序和输出结构。
- 基于 jieba、TF-IDF 和岗位核心能力关键词体系实现简历与 JD 的综合匹配评分。
- 设计可选 LLM 增强层，仅增强简历建议、投递话术、自我介绍和面试问答，不参与匹配评分。
- 使用 sqlite3 设计本地 Application Store，支持保存分析历史、投递状态、备注、报告和 Agent Trace。
- 设计 Document Parser Tool，支持 TXT / PDF / DOCX 简历解析，并与 Resume Agent 解耦。
- 增加 Agent Trace 和 human-in-the-loop 展示，说明每个 Agent 的输入摘要、输出摘要和关键结果。
- 保留规则版 Workflow 和材料生成 fallback，并通过样例验收脚本验证两种 Workflow 输出一致性。

### 技术栈

Python、Streamlit、LangGraph、scikit-learn、jieba、pandas、numpy、sqlite3、PyMuPDF、python-docx、OpenAI-compatible HTTP API、unittest

### 项目成果

- 实现本地可运行的 JD-简历匹配与求职材料生成工具。
- 将单文件原型重构为 `core/`、`agents/`、`tools/`、`workflows/` 等分层结构。
- 新增 `LangGraphJobApplicationWorkflow`，使用 StateGraph 编排 Resume / JD / Match / Application / Interview 五个 Agent。
- 新增 `LLMClient` 与 Prompt 模板，在无 API Key 或调用失败时自动回退规则版内容。
- 新增 `ApplicationStore`，支持本地投递记录保存、最近记录查看、状态更新、删除和 Markdown 导出。
- 支持 `analysis_report.md`、`agent_trace.md` 和 `application_history.md` 导出。
- 提供 `python scripts/validate_sample.py`、`python scripts/validate_sample.py --workflow langgraph` 和 `--llm` 可选增强路径验收。

### 可量化表达

- 将求职准备流程拆分为 5 个 Agent 节点和 1 个文档解析工具节点。
- 将 LLM 限制在 2 个表达增强节点，避免影响评分基准和关键词体系。
- 支持 5 类投递状态：待投递、已投递、已沟通、面试中、已结束。
- 对 samples 固定基准：综合匹配度 49.20、TF-IDF 31.93、核心能力覆盖率 60.71。
- 覆盖规则版 Workflow、LangGraph Workflow、LLM fallback、本地存储、历史导出、文档解析和 Trace 构造等 unittest 用例。

## 版本 B：偏 AI BP / AI 产品运营

### 项目名称

AI 求职投递智能体系统｜AI Resume Match & Application Agent

### 项目描述

围绕实习求职用户的投递准备痛点，设计一个 AI 辅助决策工具，支持规则版、LangGraph、可选 LLM 增强和本地投递历史管理，帮助用户从岗位 JD 出发快速完成简历匹配分析、能力缺口识别、投递话术生成、面试准备和求职进展复盘。

### 个人职责

- 从求职投递流程出发，将用户任务拆解为简历解析、岗位分析、匹配评估、材料生成和面试准备。
- 设计 Streamlit 交互页面，保留手动粘贴简历和上传 TXT / PDF / DOCX 简历两种入口。
- 新增 Workflow 模式选择，默认使用 Rule-based Workflow，并在 LangGraph 不可用时提示切回稳定 fallback。
- 新增 LLM 增强开关和状态提示，默认关闭，未配置 API Key 时自动回退规则版。
- 新增本地投递记录模块，支持保存分析结果、维护投递状态、删除记录和导出历史 Markdown。
- 设计 human-in-the-loop 机制，明确系统只做辅助建议，最终简历修改和投递行为由用户确认。
- 设计 Agent Trace 展示，让用户理解系统每一步分析依据，提高结果可信度。
- 整理 README、Agent 工作流说明、面试讲解文档和简历项目描述，说明 V3.2 “规则评分 + LLM 表达增强 + 本地 Application Log”的边界。

### 技术栈

Python、Streamlit、LangGraph、scikit-learn、jieba、pandas、numpy、sqlite3、PyMuPDF、python-docx、OpenAI-compatible HTTP API

### 项目成果

- 构建覆盖“输入 JD / 简历 -> 匹配分析 -> 材料生成 -> 面试准备 -> 报告导出”的完整产品闭环。
- 输出简历优化建议、项目经历 bullet、BOSS 直聘打招呼语、正式投递备注和预测面试问题。
- 可选生成 LLM 增强版求职材料和面试准备，但不改变匹配分数、关键词命中和匹配等级。
- 支持把单次分析保存为本地投递记录，持续跟踪岗位状态和备注。
- 支持 Agent 执行过程展示和 Trace 导出，提升用户对分析结果的理解和信任。
- 补充测试与双 Workflow 样例验收脚本，保证项目可复现、可演示、可迭代。

### 可量化表达

- 支持 3 类简历文件格式：TXT、PDF、DOCX。
- 支持 2 种 Workflow 模式：Rule-based Workflow 和 LangGraph Workflow。
- 生成 3 类 Markdown 产物：分析报告、Agent Trace 和投递历史。
- 使用 5 个 Agent 节点覆盖求职准备流程中的核心决策环节。
