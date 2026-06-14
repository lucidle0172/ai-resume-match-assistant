# AI Resume Match & Application Agent｜AI 求职投递智能体系统

## 项目简介

AI Resume Match & Application Agent 是一个面向实习求职场景的本地 Streamlit 应用，也是一个规则版 AI Agent 工作流项目。系统将求职投递准备流程拆解为多个 Agent 节点，依次完成简历文件解析、岗位 JD 分析、匹配度评估、求职材料生成和面试准备。

项目当前不调用外部大模型 API，不接入 LangChain Agent、RAG 或数据库；V3.0 新增可选 LangGraph Workflow，但核心评分、关键词体系、匹配结果和报告生成仍完全复用本地规则、TF-IDF 文本相似度和岗位核心能力覆盖率。它适合作为 AI-assisted coding 求职项目、GitHub 作品集和简历项目经历展示。

## 项目亮点

- 双 Workflow 模式：默认保留 Rule-based Workflow，同时新增 LangGraph Workflow，将 Resume Agent、JD Agent、Match Agent、Application Agent 和 Interview Agent 编排为 StateGraph。
- 本地可运行：不依赖外部 API，不需要数据库，适合课堂演示、GitHub 展示和面试现场讲解。
- 可解释评分：综合匹配度由 TF-IDF 文本相似度和岗位核心能力覆盖率组成，保留明确公式和关键词命中结果。
- 文档解析工具层：支持 TXT / PDF / DOCX 简历上传，同时保留手动粘贴文本方式。
- Human-in-the-loop：系统辅助分析和生成建议，用户保留简历修改、投递话术和最终投递行为的确认权。
- Agent Trace：展示每个 Agent 节点的输入摘要、输出摘要和关键数字，并支持导出 `agent_trace.md`。
- 工程化验收：提供样例验收脚本和 unittest 测试，保证核心评分和报告导出可复现。

## 当前版本说明

当前 V3.0 版本支持 Rule-based Workflow 和 LangGraph Workflow 两种模式。本地运行，不依赖外部 LLM API、LangChain Agent、RAG 或数据库。项目重点展示 Agent 化任务拆分、可解释评分、文档解析、human-in-the-loop、Agent Trace、LangGraph 状态图编排和工程化验收能力。

## 核心功能

- 简历与岗位 JD 匹配分析：支持输入目标岗位 JD 和个人简历文本。
- 简历文件上传解析：支持上传 TXT / PDF / DOCX 简历，也保留手动粘贴文本方式。
- Agent 化任务拆分：通过 Resume Agent、JD Agent、Match Agent、Application Agent 和 Interview Agent 编排求职准备流程。
- 匹配度评分与能力缺口识别：计算 TF-IDF 文本相似度、岗位核心能力覆盖率和综合匹配度。
- 关键词分析：展示岗位关键词 Top 20、简历关键词 Top 20 和领域关键词命中情况。
- 求职材料生成：生成简历项目经历 bullet、BOSS 直聘打招呼语、正式投递备注和简历优化建议。
- 面试问题预测：根据 JD 核心关键词生成预测面试问题和 60 秒自我介绍草稿。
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
    E --> F[Report Output<br/>报告输出]
```

各 Agent 职责：

- Document Parser Tool：将上传的 TXT / PDF / DOCX 简历解析为纯文本。
- Resume Agent：接收手动粘贴文本或 Document Parser Tool 输出的文本，提取分词结果和简历能力关键词。
- JD Agent：分析岗位 JD，提取岗位要求关键词和能力类别统计。
- Match Agent：复用核心评分逻辑，生成匹配分数、能力缺口和关键词结果。
- Application Agent：整理简历优化建议、项目经历 bullet 和投递话术。
- Interview Agent：整理预测面试问题、自我介绍和项目讲解要点。
- Report Output：将分析结果构造成可下载 Markdown 报告。

系统采用 human-in-the-loop 方式，不做自动批量投递。Agent 负责解析、分析和生成建议，用户负责确认简历修改、投递话术和最终投递行为。

## 技术栈

- Python
- Streamlit
- LangGraph
- scikit-learn
- jieba
- pandas
- numpy

当前实现包含规则版 Agent 工作流和 LangGraph 状态图工作流：所有结果仍由本地规则、关键词体系和传统文本相似度算法生成。后续可以在不推翻当前结构的前提下扩展 LangGraph persistence、interrupt、human-in-the-loop checkpoint、LLM Tool Calling 或 RAG，把现有 Agent 节点替换或增强为 LLM Agent。

## 项目结构

```text
ai-resume-match-assistant/
├─ app.py
├─ requirements.txt
├─ README.md
├─ core/
│  ├─ __init__.py
│  ├─ text_processing.py
│  ├─ keyword_utils.py
│  ├─ scoring.py
│  ├─ material_generator.py
│  ├─ report_builder.py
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
│  ├─ test_document_parser_tool.py
│  └─ test_trace_builder.py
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

### 3. 启动应用

```bash
streamlit run app.py
```

## Demo 使用流程

1. 启动应用：`streamlit run app.py`。
2. 在左侧输入岗位 JD，或点击侧边栏“加载示例文本”使用 samples。
3. 在右侧粘贴简历文本，或上传 TXT / PDF / DOCX 简历文件。
4. 选择 Workflow 模式，默认使用 Rule-based Workflow；如已安装 langgraph，可切换 LangGraph Workflow。
5. 选择目标岗位类型，例如 AI 提效工程师实习、AI BP 实习或 AI 算法工程师实习。
6. 点击“开始分析”，查看匹配概览、Agent 工作流执行过程和 Agent Trace。
7. 查看求职材料生成、能力缺口与优化建议、预测面试问题和详细关键词分析。
8. 下载 `analysis_report.md` 和 `agent_trace.md` 作为投递前复盘材料。

## 测试与验收

运行样例验收脚本，确认 samples 中的 JD / 简历可以稳定产出当前基准结果：

```bash
python scripts/validate_sample.py
python scripts/validate_sample.py --workflow langgraph
```

默认命令验证 Rule-based Workflow；`--workflow langgraph` 验证 LangGraph Workflow，并对照规则版关键分数与匹配等级是否一致。脚本会校验综合匹配度、TF-IDF 文本相似度、核心能力覆盖率、匹配等级、Agent Trace 步数，以及 `analysis_report.md` 和 `agent_trace.md` 是否可构造。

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

## 简历描述

AI 求职投递智能体系统

基于 Python、Streamlit、规则版 Agent 工作流和 LangGraph StateGraph 构建面向实习求职场景的智能分析系统，支持 TXT / PDF / DOCX 简历解析，并将求职投递流程拆解为简历解析、JD 分析、匹配评估、材料生成和面试准备等多个 Agent 节点，实现岗位匹配度评估、能力缺口分析、投递话术生成、面试问题预测、Agent 执行轨迹展示与人工确认机制，提升岗位投递与求职准备效率。

更完整的简历版本见 [docs/resume_bullets.md](docs/resume_bullets.md)，包含偏 AI 提效工程师和偏 AI BP / AI 产品运营两个写法。

## 后续扩展方向

- 增强 PDF / Word 简历解析质量，补充表格、项目块和教育经历结构化提取。
- 支持多岗位横向对比和历史分析记录。
- 增加自定义行业词典和停用词配置。
- 扩展 LangGraph persistence、interrupt、human-in-the-loop checkpoint 和失败恢复能力。
- 将现有规则版 Agent 节点升级为可插拔 LLM Agent。
- 引入 RAG 或本地知识库，用于岗位知识、项目经验和面试问题增强。
- 增加岗位投递记录、简历版本管理和后续跟进提醒。
