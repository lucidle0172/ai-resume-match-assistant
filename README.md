# AI Resume Match & Application Agent｜AI 求职投递智能体系统

## 项目简介

AI Resume Match & Application Agent 是一个面向实习求职场景的本地 Streamlit 应用，也是一个规则版 AI Agent 工作流项目。系统将求职投递准备流程拆解为多个 Agent 节点，依次完成简历文件解析、岗位 JD 分析、匹配度评估、求职材料生成和面试准备。

V3.2 新增本地投递记录与分析历史能力，在每次 JD-简历分析后可以将结果保存到本地 SQLite 数据库，作为 Agent Memory / Application Log 的雏形。该能力只记录用户确认后的分析结果和投递状态，不做自动投递、不接爬虫、不接线上账号系统；评分、关键词体系、Workflow 和 V3.1 LLM fallback 均保持不变。

## 项目亮点

- 双 Workflow 模式：默认保留 Rule-based Workflow，同时新增 LangGraph Workflow，将 Resume Agent、JD Agent、Match Agent、Application Agent 和 Interview Agent 编排为 StateGraph。
- 默认本地可运行：LLM 增强默认关闭，不依赖外部 API，也不需要外部数据库服务，适合课堂演示、GitHub 展示和面试现场讲解。
- 可选 LLM 表达增强：开启后只增强求职材料和面试准备，失败时自动回退规则版。
- 本地投递记录：使用 Python 标准库 `sqlite3` 保存分析历史、投递状态和备注，不依赖外部数据库服务。
- 可解释评分：综合匹配度由 TF-IDF 文本相似度和岗位核心能力覆盖率组成，保留明确公式和关键词命中结果。
- 文档解析工具层：支持 TXT / PDF / DOCX 简历上传，同时保留手动粘贴文本方式。
- Human-in-the-loop：系统辅助分析和生成建议，用户保留简历修改、投递话术和最终投递行为的确认权。
- Agent Trace：展示每个 Agent 节点的输入摘要、输出摘要和关键数字，并支持导出 `agent_trace.md`。
- 工程化验收：提供样例验收脚本和 unittest 测试，保证核心评分和报告导出可复现。

## 当前版本说明

当前 V3.2 版本支持 Rule-based Workflow、LangGraph Workflow、可选 LLM 增强模式和本地投递记录。默认运行时仍完全走本地规则版流程；LLM 只作为 Application Agent 与 Interview Agent 的表达增强层，不进入 Match Agent；历史记录只持久化分析结果，不改变样例基准分数。项目重点展示 Agent 化任务拆分、可解释评分、文档解析、human-in-the-loop、Agent Trace、LangGraph 状态图编排、可选模型增强、本地 Application Log 和工程化验收能力。

## 核心功能

- 简历与岗位 JD 匹配分析：支持输入目标岗位 JD 和个人简历文本。
- 简历文件上传解析：支持上传 TXT / PDF / DOCX 简历，也保留手动粘贴文本方式。
- Agent 化任务拆分：通过 Resume Agent、JD Agent、Match Agent、Application Agent 和 Interview Agent 编排求职准备流程。
- 匹配度评分与能力缺口识别：计算 TF-IDF 文本相似度、岗位核心能力覆盖率和综合匹配度。
- 关键词分析：展示岗位关键词 Top 20、简历关键词 Top 20 和领域关键词命中情况。
- 求职材料生成：生成简历项目经历 bullet、BOSS 直聘打招呼语、正式投递备注和简历优化建议。
- 面试问题预测：根据 JD 核心关键词生成预测面试问题和 60 秒自我介绍草稿。
- 可选 LLM 增强：在规则版结果之外新增 `llm_enhanced_materials` 和 `llm_enhanced_interview`，不覆盖原字段。
- 本地投递记录：保存公司、岗位、匹配度、匹配等级、状态、备注、分析报告和 Agent Trace。
- 分析历史导出：可下载 `application_history.md`，用于求职复盘和面试项目展示。
- Agent Trace 可解释执行轨迹：展示每个 Agent 的输入摘要、输出摘要和关键数字，并支持导出 `agent_trace.md`。
- Human-in-the-loop 设计：Agent 辅助分析和生成建议，用户保留简历修改、投递内容和最终投递行为的确认权。
- Markdown 报告导出：下载包含匹配度、关键词、能力缺口、求职材料和面试问题的 `analysis_report.md`。

## Agent 工作流

当前版本默认采用规则版 Agent 工作流，由 `JobApplicationWorkflow` 统一编排；也可以在页面中切换到 `LangGraphJobApplicationWorkflow`，使用 LangGraph `StateGraph` 按相同顺序执行同一批 Agent。

```mermaid
flowchart LR
    T[Document Parser Tool<br/>TXT / PDF / DOCX] --> W{Workflow 模式}
    W -->|Rule-based| A[Resume Agent<br/>简历解析]
    W -->|LangGraph StateGraph| A
    A --> B[JD Agent<br/>岗位分析]
    B --> C[Match Agent<br/>匹配评估]
    C --> D[Application Agent<br/>求职材料生成]
    D --> E[Interview Agent<br/>面试准备]
    D -. 可选 LLM 增强 .-> L[LLM Client<br/>表达增强]
    E -. 可选 LLM 增强 .-> L
    E --> F[Report Output<br/>报告输出]
    F --> G[Application Store<br/>本地投递记录]
```

各 Agent 职责：

- Document Parser Tool：将上传的 TXT / PDF / DOCX 简历解析为纯文本。
- Resume Agent：接收手动粘贴文本或 Document Parser Tool 输出的文本，提取分词结果和简历能力关键词。
- JD Agent：分析岗位 JD，提取岗位要求关键词和能力类别统计。
- Match Agent：复用核心评分逻辑，生成匹配分数、能力缺口和关键词结果。
- Application Agent：整理简历优化建议、项目经历 bullet 和投递话术；可选调用 LLM 生成增强版表达，但不覆盖规则版字段。
- Interview Agent：整理预测面试问题、自我介绍和项目讲解要点；可选调用 LLM 生成增强版面试准备，但不覆盖规则版字段。
- Report Output：将分析结果构造成可下载 Markdown 报告。
- Application Store：用户点击保存后，将分析摘要、报告、Trace、状态和备注写入本地 SQLite 数据库。

系统采用 human-in-the-loop 方式，不做自动批量投递。Agent 负责解析、分析和生成建议，用户负责确认简历修改、投递话术和最终投递行为。

LLM 增强的边界：只读简历、JD 和规则版匹配结果，只做表达改写；不能改分数、关键词体系、缺口命中、匹配等级，也不能编造不存在的经历或成果。

本地投递记录的边界：只保存用户当前分析结果和手动填写的公司、岗位、状态、备注，不连接招聘网站账号，不抓取岗位，不自动投递。

## 技术栈

- Python
- Streamlit
- LangGraph
- scikit-learn
- jieba
- pandas
- numpy
- sqlite3

当前实现包含规则版 Agent 工作流、LangGraph 状态图工作流、可选 LLM Client 和本地 Application Store。评分结果始终由本地规则、关键词体系和传统文本相似度算法生成；LLM Client 使用标准库 HTTP 调用 OpenAI-compatible Chat Completions 接口，不强依赖外部 SDK；投递历史使用 Python 标准库 `sqlite3` 写入 `data/applications.db`。

## 项目结构

```text
ai-resume-match-assistant/
├─ app.py
├─ .env.example
├─ requirements.txt
├─ README.md
├─ llm/
│  ├─ __init__.py
│  ├─ llm_client.py
│  └─ prompt_templates.py
├─ storage/
│  ├─ __init__.py
│  └─ application_store.py
├─ core/
│  ├─ __init__.py
│  ├─ text_processing.py
│  ├─ keyword_utils.py
│  ├─ scoring.py
│  ├─ material_generator.py
│  ├─ report_builder.py
│  ├─ history_report_builder.py
│  └─ trace_builder.py
├─ agents/
│  ├─ __init__.py
│  ├─ resume_agent.py
│  ├─ jd_agent.py
│  ├─ match_agent.py
│  ├─ application_agent.py
│  └─ interview_agent.py
├─ tools/
│  ├─ __init__.py
│  └─ document_parser_tool.py
├─ workflows/
│  ├─ __init__.py
│  ├─ job_application_workflow.py
│  └─ langgraph_workflow.py
├─ docs/
│  ├─ agent_workflow.md
│  ├─ interview_notes.md
│  ├─ project_summary.md
│  └─ resume_bullets.md
├─ scripts/
│  └─ validate_sample.py
├─ tests/
│  ├─ test_workflow.py
│  ├─ test_langgraph_workflow.py
│  ├─ test_llm_client.py
│  ├─ test_llm_fallback.py
│  ├─ test_application_store.py
│  ├─ test_history_report_builder.py
│  ├─ test_document_parser_tool.py
│  └─ test_trace_builder.py
├─ data/
│  └─ applications.db  # 本地运行后自动创建，已被 .gitignore 排除
├─ samples/
│  ├─ jd_ai_engineer.txt
│  └─ resume_sample.txt
└─ assets/
   ├─ screenshot_overview.png
   └─ screenshot_report.png
```

## 快速开始

### 1. 创建虚拟环境

```bash
python -m venv .venv
```

Windows:

```bash
.venv\Scripts\activate
```

macOS / Linux:

```bash
source .venv/bin/activate
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 可选配置 LLM 增强

默认不需要配置。若只使用规则版分析和材料生成，可以跳过本节。

如需启用 LLM 增强，可以参考 `.env.example` 创建本地 `.env`，或直接设置环境变量：

```text
LLM_ENABLED=true
LLM_PROVIDER=custom
LLM_MODEL=你的模型名
LLM_API_KEY=你的 API Key
LLM_BASE_URL=https://你的 OpenAI-compatible 服务地址/v1
```

说明：

- `.env` 已被 `.gitignore` 排除，仓库只提交 `.env.example`，不要提交真实 API Key。
- `LLM_PROVIDER=openai` 时可以不填 `LLM_BASE_URL`，默认使用 OpenAI Chat Completions 地址。
- 没有 API Key、模型名或 Base URL 时，系统会提示并回退到规则版内容。
- LLM 增强只影响表达类内容，不参与匹配度评分。

### 4. 启动应用

```bash
streamlit run app.py
```

首次保存投递记录时，系统会自动创建 `data/applications.db`。该文件只保存在本地，已被 `.gitignore` 排除，不会提交到 GitHub。

## Demo 使用流程

1. 启动应用：`streamlit run app.py`。
2. 在左侧输入岗位 JD，或点击侧边栏“加载示例文本”使用 samples。
3. 在右侧粘贴简历文本，或上传 TXT / PDF / DOCX 简历文件。
4. 选择 Workflow 模式，默认使用 Rule-based Workflow；如已安装 langgraph，可切换 LangGraph Workflow。
5. 可选勾选“启用 LLM 增强生成”；默认关闭，未配置密钥时会回退规则版。
6. 可选填写公司名称、岗位名称、投递状态和备注，用于保存本地投递记录。
7. 选择目标岗位类型，例如 AI 提效工程师实习、AI BP 实习或 AI 算法工程师实习。
8. 点击“开始分析”，查看匹配概览、Agent 工作流执行过程和 Agent Trace。
9. 查看求职材料生成、能力缺口与优化建议、预测面试问题和详细关键词分析。
10. 点击“保存本次分析到投递记录”，将本次分析写入本地 SQLite 历史。
11. 在“历史投递记录 / Application History”中查看最近 20 条记录、更新状态、删除记录或下载 `application_history.md`。
12. 下载 `analysis_report.md` 和 `agent_trace.md` 作为投递前复盘材料。

## 测试与验收

运行样例验收脚本，确认 samples 中的 JD / 简历可以稳定产出当前基准结果：

```bash
python scripts/validate_sample.py
python scripts/validate_sample.py --workflow langgraph
```

默认命令验证 Rule-based Workflow；`--workflow langgraph` 验证 LangGraph Workflow，并对照规则版关键分数与匹配等级是否一致。脚本会校验综合匹配度、TF-IDF 文本相似度、核心能力覆盖率、匹配等级、Agent Trace 步数，以及 `analysis_report.md` 和 `agent_trace.md` 是否可构造。

默认验收会显式关闭 LLM，保证样例基准不依赖 API Key。如需手动尝试增强路径，可以运行：

```bash
python scripts/validate_sample.py --llm
python scripts/validate_sample.py --workflow langgraph --llm
```

`--llm` 只用于尝试生成增强版材料；即使 LLM 调用失败，也应回退到规则版，并保持评分不变。

默认验收不会写入本地历史数据库。如需手动把样例保存到投递记录，可以运行：

```bash
python scripts/validate_sample.py --save-history
```

该参数只在显式传入时写入 `data/applications.db`。

运行基础单元测试：

```bash
python -m unittest discover -s tests
```

当前 samples 基准：

```text
综合匹配度：49.20
TF-IDF 文本相似度：31.93
核心能力覆盖率：60.71
匹配等级：中等匹配
```

## 示例截图

应用首页展示 JD / 简历输入、分析概览和求职材料生成结果。

![项目概览](assets/screenshot_overview.png)

报告页展示能力缺口、优化建议、投递话术和详细分析结果。

![报告与能力缺口](assets/screenshot_report.png)

## 评分原理

### TF-IDF 文本相似度

项目使用 `jieba` 对中文 JD 和简历进行分词，并通过 `scikit-learn` 的 `TfidfVectorizer` 将文本转为向量，再使用 `cosine_similarity` 计算 JD 与简历之间的文本相似度。

### 岗位核心能力覆盖率

项目维护领域关键词白名单，包括编程与工具、AI 与算法、业务与产品、工程实践等类别。系统会分别识别 JD 与简历中出现的核心能力词，并计算：

```text
核心能力覆盖率 = 简历命中的 JD 核心关键词数量 / JD 核心关键词数量
```

### 综合匹配度

当前版本保持原有评分规则不变：

```text
最终综合匹配度 = 0.6 * 核心能力覆盖率 + 0.4 * TF-IDF 文本相似度
```

## 版本记录

- V1.0 最小可用版本：实现 JD / 简历输入、TF-IDF 相似度、关键词提取和基础建议生成。
- V1.1 报告下载与能力缺口分类：新增进度条、匹配解释、能力缺口分类和 Markdown 报告下载。
- V1.2 关键词质量与综合评分优化：新增停用词、领域关键词白名单、同义词归一化和核心能力覆盖率评分。
- V1.3 求职材料生成：新增岗位类型选择、简历项目经历 bullet、打招呼语和 60 秒自我介绍。
- V1.4 展示优化与 README 整理：重排页面结构，将详细关键词分析折叠展示，并整理 GitHub 展示版 README。
- V1.5 核心逻辑模块化重构：将文本处理、关键词、评分、材料生成和报告构造拆分到 `core/`。
- V2.0 新增规则版 Agent 工作流：新增 ResumeAgent、JDAgent、MatchAgent、ApplicationAgent、InterviewAgent 和 JobApplicationWorkflow。
- V2.1 增强 Agent 工作流展示和 README 项目包装：更新 README、补充 Agent 工作流文档，并在页面展示 Agent 执行过程。
- V2.2 新增文档解析工具：支持 TXT / PDF / DOCX 简历上传，并将解析后的文本交给 ResumeAgent 继续分析。
- V2.3 增强 Human-in-the-loop 与 Agent Trace：新增 Agent 执行轨迹展示、`agent_trace.md` 导出和人工确认机制说明。
- V2.4 新增样例验收脚本和基础测试：覆盖样例匹配评分、Agent Workflow、Document Parser Tool 和 Agent Trace Markdown 构造，提升项目可复现性与工程可靠性。
- V2.5 完成项目最终展示包装：完善 `.gitignore`、补充面试讲解文档、项目总结文档和简历项目描述，增强 GitHub 与求职展示可读性。
- V3.0 新增 LangGraph Workflow：使用 StateGraph 编排 Resume Agent、JD Agent、Match Agent、Application Agent、Interview Agent，保留 Rule-based Workflow fallback，并通过样例脚本验证两种 Workflow 关键输出一致。
- V3.1 新增可选 LLM 增强模式：新增 `llm/` 模块、`.env.example`、LLM 状态字段、Streamlit 开关和 fallback 测试；LLM 只增强求职材料和面试准备，不参与评分。
- V3.2 新增本地投递记录与分析历史：新增 `storage/`、`ApplicationStore`、SQLite 本地数据库、历史记录导出、状态更新和删除能力，作为 Agent Memory / Application Log 雏形。

## 简历描述

AI 求职投递智能体系统

基于 Python、Streamlit、规则版 Agent 工作流、LangGraph StateGraph、可选 LLM 表达增强和 sqlite3 本地投递记录构建面向实习求职场景的智能分析系统，支持 TXT / PDF / DOCX 简历解析，并将求职投递流程拆解为简历解析、JD 分析、匹配评估、材料生成、面试准备和投递记录管理等多个环节，实现岗位匹配度评估、能力缺口分析、投递话术生成、面试问题预测、Agent 执行轨迹展示、分析历史保存与人工确认机制；LLM 仅增强求职材料表达，不参与评分，系统不自动投递。

更完整的简历版本见 [docs/resume_bullets.md](docs/resume_bullets.md)，包含偏 AI 提效工程师和偏 AI BP / AI 产品运营两个写法。

## 后续扩展方向

- 增强 PDF / Word 简历解析质量，补充表格、项目块和教育经历结构化提取。
- 支持多岗位横向对比和历史分析统计。
- 增加自定义行业词典和停用词配置。
- 扩展 LangGraph persistence、interrupt、human-in-the-loop checkpoint 和失败恢复能力。
- 优化 LLM Provider 抽象和本地模型适配，但继续保留规则版 fallback。
- 增加简历版本管理、后续跟进提醒和投递转化分析。
