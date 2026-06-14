# Agent 工作流说明

## 1. 为什么采用 Agent 工作流

实习求职准备不是单一步骤，而是一条从岗位理解到材料输出的连续流程。一个候选人通常需要先读懂 JD，再判断自己的简历匹配程度，接着补齐简历表达、准备投递话术，最后准备面试追问。

本项目采用 Agent 工作流，是为了把这条流程拆成职责清晰、可独立升级的节点：

- 每个 Agent 负责一个明确任务，方便解释和展示。
- 规则版实现稳定可复现，适合本地运行和项目答辩。
- V3.0 已经新增 LangGraph Workflow，可以用 StateGraph 表达同一条求职投递流程。
- V3.1 新增可选 LLM 增强模式，只增强表达类内容，不改变评分与关键词结果。
- V3.2 新增本地投递记录，把用户确认后的分析结果保存为 Application Log。

V2.2 起，项目新增 Document Parser Tool，先把上传的 TXT / PDF / DOCX 简历转换为纯文本，再交给 ResumeAgent 做能力关键词分析。这样工具调用和 Agent 推理边界更清楚，也方便后续升级为 LangGraph Tool 或 LLM Tool。

## 2. 各 Agent 职责

### DocumentParserTool

输入上传的简历文件，输出纯文本：

- TXT：优先按 UTF-8 解码，失败后兼容 GBK。
- PDF：使用 PyMuPDF / fitz 提取页面文本。
- DOCX：使用 python-docx 提取段落和表格文本。
- 解析失败时返回清晰错误信息，由 Streamlit 页面捕获并提示用户改用手动粘贴文本。

DocumentParserTool 不负责关键词分析，也不改变评分规则；它只做文件到文本的转换。

### ResumeAgent

输入个人简历文本，输出简历侧结构化信息：

- 原始简历文本。
- 分词结果。
- 简历中命中的领域能力关键词。
- 能力关键词数量。
- 能力类别统计。

ResumeAgent 接收的是纯文本，这段文本可以来自手动粘贴，也可以来自 DocumentParserTool 的解析结果。文件解析留在 `tools/` 层，ResumeAgent 只关注简历文本理解。

### JDAgent

输入岗位 JD 和岗位类型，输出岗位侧结构化信息：

- 原始 JD 文本。
- 当前岗位类型。
- 岗位要求关键词。
- 岗位能力关键词数量。
- 能力类别统计。

### MatchAgent

输入 JD、简历和岗位类型，复用 `core.scoring.analyze_resume_match`，输出完整匹配分析结果：

- 综合匹配度。
- TF-IDF 文本相似度。
- 核心能力覆盖率。
- 匹配等级。
- 岗位关键词和简历关键词。
- 能力缺口分类。
- 简历优化建议、投递材料和面试问题的基础结果。

MatchAgent 保持现有评分规则不变，是当前项目结果稳定性的核心。

### ApplicationAgent

输入 MatchAgent 的结果，整理求职投递材料：

- 简历优化建议。
- 简历项目经历 bullet。
- BOSS 直聘打招呼语。
- 正式投递备注。
- 可复用的 application note。

V3.1 起，ApplicationAgent 可以在规则版内容之外可选生成 `llm_enhanced_materials`。LLM 只基于简历、JD 和规则版匹配结果进行表达优化，不覆盖原有规则版字段，也不能改变匹配分数、关键词命中或匹配等级。

### InterviewAgent

输入 MatchAgent 的结果，整理面试准备内容：

- 预测面试问题。
- 60 秒自我介绍。
- 项目讲解要点。

V3.1 起，InterviewAgent 可以在规则版内容之外可选生成 `llm_enhanced_interview`。如果 LLM 未启用、缺少 API Key 或调用失败，系统会继续使用规则版问题和自我介绍。

### ApplicationStore

ApplicationStore 不属于评分 Workflow 节点，而是页面层在用户点击“保存本次分析到投递记录”后调用的本地持久化模块。它使用 Python 标准库 `sqlite3`，默认写入 `data/applications.db`，保存：

- 公司名称、岗位名称、岗位类型。
- Workflow 类型和 LLM 是否启用。
- 综合匹配度、TF-IDF、核心能力覆盖率、匹配等级。
- 核心命中数量、缺失关键词、JD/简历预览。
- `analysis_report.md` 和 `agent_trace.md` 内容。
- 投递状态和备注。

它不会读取招聘网站，不会连接线上账号，也不会自动投递岗位。

## 3. JobApplicationWorkflow 执行流程

`JobApplicationWorkflow.run(jd_text, resume_text, role_type)` 统一编排所有 Agent：

```text
DocumentParserTool.parse_uploaded_file（可选）
-> ResumeAgent.parse_resume
-> JDAgent.analyze_jd
-> MatchAgent.evaluate_match
-> ApplicationAgent.generate_application_materials
-> InterviewAgent.generate_interview_preparation
```

最终返回统一结果字典：

```python
{
    "resume_profile": ...,
    "jd_profile": ...,
    "match_result": ...,
    "application_materials": ...,
    "interview_preparation": ...,
    "llm_status": ...,
    "workflow_type": "rule_based",
    "agent_trace": ...,
}
```

Streamlit 页面当前仍然主要使用 `match_result` 进行展示，因此新增文件解析不会改变原有页面主流程、评分结果和报告内容。如果用户上传简历文件，页面会优先使用 DocumentParserTool 提取出的文本；如果没有上传文件，则继续使用手动粘贴的简历文本。

V3.2 的历史记录发生在 Workflow 返回之后：用户手动保存时，页面将 `match_result`、`agent_trace`、报告文本和手动填写的投递信息写入本地 SQLite。它不参与任何 Agent 节点执行，也不反向影响评分。

## 4. LangGraph Workflow 执行流程

V3.0 引入 LangGraph 的原因不是为了改变评分结果，而是把已有线性 Agent 流程升级成更标准的状态图编排。这样可以在不接入外部 LLM 的前提下，先把 State、Node、Edge 的工程边界固定下来，为后续 checkpoint、interrupt、人工确认和工具调用扩展做准备。

`LangGraphJobApplicationWorkflow` 使用 `StateGraph(JobApplicationState)`，当前映射关系如下：

- State：`JobApplicationState` 保存 `jd_text`、`resume_text`、`role_type`、`resume_profile`、`jd_profile`、`match_result`、`application_materials`、`interview_preparation`、`llm_status`、`agent_trace` 和 `workflow_type`。
- Node：`resume_node`、`jd_node`、`match_node`、`application_node`、`interview_node` 分别复用现有 ResumeAgent、JDAgent、MatchAgent、ApplicationAgent 和 InterviewAgent。
- Edge：`START -> resume_node -> jd_node -> match_node -> application_node -> interview_node -> END`，保持与规则版 Workflow 完全一致的执行顺序。

LangGraph Workflow 的最终返回结构尽量与规则版保持一致，并额外返回：

```python
{
    "llm_status": {
        "enabled": true / false,
        "application_agent": "disabled/success/failed",
        "interview_agent": "disabled/success/failed",
    },
    "workflow_type": "langgraph",
}
```

如果本地没有安装 `langgraph`，页面会提示用户安装依赖或切换回 Rule-based Workflow，不会影响规则版功能。

## 5. Agent Trace 字段设计

V2.3 起，`JobApplicationWorkflow.run(...)` 会额外返回 `agent_trace`。它用于展示每个 Agent 节点做了什么，也用于导出 `agent_trace.md`。

每条 trace 采用统一结构：

```python
{
    "step": "Resume Agent",
    "status": "completed",
    "input_summary": "...",
    "output_summary": "...",
    "details": {...},
}
```

字段含义：

- `step`：Agent 节点名称。
- `status`：执行状态，当前主要是 `completed`，后续可扩展 `failed`。
- `input_summary`：输入摘要，不保存完整简历全文或完整 JD 全文。
- `output_summary`：输出摘要，说明该节点完成了什么。
- `details`：少量结构化数字，例如关键词数量、匹配分数、生成材料数量。

Trace 的目标是提升可解释性，而不是替代完整分析报告。完整匹配结果仍保存在 `match_result`，Markdown 分析报告仍由 `analysis_report.md` 导出。

V3.1 起，Application Agent 和 Interview Agent 的 trace 会补充 LLM 状态摘要，例如“规则版求职材料生成完成，LLM 增强 disabled/success/failed”。这样面试讲解时可以清楚说明：规则版链路始终完成，LLM 只是可选增强层。

## 6. Human-in-the-loop 设计

当前系统采用 human-in-the-loop 方式：Agent 负责解析、分析和生成建议，用户保留对简历修改、投递内容和最终投递行为的确认权。

这样设计有三个原因：

1. 求职材料涉及个人经历和真实性，最终表述必须由用户确认。
2. 投递动作影响候选人与公司的真实互动，不适合在当前阶段自动批量执行。
3. 规则版 Agent 的价值是辅助判断和提效，而不是替用户做不可逆决策。

因此，本项目不会自动批量投递岗位。它会输出匹配分析、缺口建议、投递话术和面试准备内容，用户可以基于这些结果决定是否修改简历、是否采用话术、是否投递。

V3.2 的投递状态也是 human-in-the-loop 的一部分：系统只提供“待投递 / 已投递 / 已沟通 / 面试中 / 已结束”的本地记录能力，状态变更由用户手动确认。

## 7. Rule-based Workflow、LangGraph Workflow 与可选 LLM 增强的区别

### Rule-based Workflow

- 不调用外部 API。
- 不依赖 LangChain、LangGraph、RAG 或外部数据库服务，是默认稳定模式。
- 使用本地规则、关键词体系、TF-IDF、文档解析工具和模板生成。
- 输出稳定、可复现，适合项目展示和面试讲解。
- Agent 更像是任务边界和工程结构的封装。

当前工具调用是普通 Python 类调用：Streamlit 上传文件后调用 DocumentParserTool，得到文本后再进入 JobApplicationWorkflow。它不是 LangGraph Tool，也不会让 LLM 自主选择工具。

### LangGraph Workflow

- 依赖 `langgraph`，但不依赖外部 LLM API。
- 使用 StateGraph 显式表达 State / Node / Edge，执行顺序与规则版一致。
- 节点内部仍复用现有规则版 Agent，因此评分公式、关键词体系、匹配等级和报告生成不变。
- 额外返回 `workflow_type=langgraph`，方便页面和验收脚本区分执行模式。
- 如果 LangGraph 依赖不可用，应用保留 Rule-based Workflow 作为 fallback。

### V3.1 可选 LLM 增强

- 默认关闭，没有 API Key 时项目仍可运行。
- 只增强求职材料和面试准备，不进入 Match Agent。
- 不覆盖规则版字段，而是新增 `llm_enhanced_materials`、`llm_enhanced_interview` 和 `llm_status`。
- 支持 OpenAI-compatible HTTP API，但不强依赖外部 SDK。
- 失败时返回友好错误并 fallback 到规则版内容。

### 为什么 LLM 不参与评分

- 评分是项目验收基准，需要稳定、可复现、可解释。
- LLM 输出存在随机性，同一输入可能产生不同表达，不适合作为基准分数来源。
- 求职匹配分数应能追溯到 TF-IDF、核心能力覆盖率和关键词命中结果。
- 把 LLM 限制在表达增强层，可以同时保留规则评分的可信度和材料生成的自然度。

### 为什么保留规则版 fallback

- 本地演示、课堂展示和面试讲解不应依赖 API Key、网络或外部费用。
- 规则版内容可以作为 LLM 失败时的稳定兜底。
- fallback 让 tests 和 `validate_sample.py` 能持续验证核心行为。
- 用户仍然可以对规则版和 LLM 增强版进行人工确认，符合 human-in-the-loop 设计。

### LLM 增强边界

- 不编造不存在的经历、指标、证书、公司、学校或项目成果。
- 只基于用户简历、JD 和规则版匹配结果改写。
- 输出中文，适合实习求职场景。
- 不接入 RAG、外部数据库服务或自动投递。
- 不修改综合匹配度、TF-IDF、核心能力覆盖率、匹配等级和关键词命中结果。

### V3.2 本地 Application Log

- 使用 `sqlite3` 而不是外部数据库，降低部署和演示成本。
- 数据库不存在时自动创建，默认路径为 `data/applications.db`。
- 数据库文件已被 `.gitignore` 排除，避免把个人投递记录提交到 GitHub。
- 支持最近 20 条记录展示、状态更新、备注维护、删除记录和 Markdown 导出。
- 历史记录只保存分析快照，不会改变后续分析结果，也不会影响 `validate_sample.py` 默认验收。

### 为什么使用本地 sqlite3

- Python 标准库自带，项目无需额外数据库服务。
- 单人求职记录体量较小，SQLite 足够稳定、轻量、易备份。
- 本地文件更适合隐私敏感的简历和投递记录。
- 便于在面试中解释为 Agent Memory / Application Log 的最小可用雏形。

### 后续扩展计划

- 为 LangGraph 图增加 checkpoint / persistence，保存每次节点执行结果。
- 增加 interrupt 和人工确认节点，例如“确认是否采用这版投递话术”。
- 为每个节点增加失败重试、错误状态和更细粒度 Trace。
- Document Parser Tool 可以注册为图中的工具节点，由 ResumeAgent 或入口节点调用。
- 可以扩展多轮任务，例如多岗位对比、简历版本管理和投递计划生成。

## 8. 样例验收与 Workflow 稳定性

V2.4 起，项目新增 `scripts/validate_sample.py` 和 `tests/`。它们用于保证后续改动不会无意中破坏核心匹配评分、Agent Workflow 和报告导出能力。

为什么需要样例验收：

1. 当前项目的评分规则是简历项目展示的核心，需要稳定可复现。
2. Agent Workflow 会逐步扩展，如果节点返回结构被改坏，页面和报告会受到影响。
3. `analysis_report.md` 和 `agent_trace.md` 是项目展示产物，需要持续可构造。

稳定性验证方式：

```bash
python scripts/validate_sample.py
python scripts/validate_sample.py --workflow langgraph
python scripts/validate_sample.py --llm
python scripts/validate_sample.py --save-history
python -m unittest discover -s tests
```

默认命令验证 Rule-based Workflow，且显式关闭 LLM，也不会写入历史数据库；`--workflow langgraph` 会验证 LangGraph Workflow，并检查关键分数、匹配等级和 `workflow_type=langgraph`。`--llm` 只用于尝试增强路径，不作为默认验收；`--save-history` 只在显式传入时保存样例记录。

当前 samples 基准：

```text
综合匹配度：49.20
TF-IDF 文本相似度：31.93
核心能力覆盖率：60.71
匹配等级：中等匹配
Agent Trace 步数：至少 5
```

如果未来主动调整评分公式、关键词体系、分词策略或样例数据，应同步更新：

- `scripts/validate_sample.py` 中的分数基准。
- `tests/test_workflow.py` 和 `tests/test_langgraph_workflow.py` 中的断言。
- README 中的测试与验收说明。
- 本文档中的 samples 基准说明。

如果不是主动调整评分规则，测试失败通常意味着一次重构破坏了核心行为，应优先修复代码而不是直接改基准。

## 9. 后续扩展计划

1. 增强文件解析：提升 PDF、DOCX 表格和复杂排版简历的解析质量。
2. 增加岗位对比：同时分析多个 JD，输出优先投递顺序。
3. 增加简历版本建议：根据不同岗位生成不同 bullet 组合。
4. 增加 LangGraph checkpoint / persistence：保存每次节点执行结果和状态快照。
5. 增加 interrupt 人工确认节点：在简历改写、投递话术和最终投递前加入确认步骤。
6. 增加投递历史统计：按状态、岗位类型和匹配等级汇总求职进展。
7. 增加 LLM Provider 抽象：支持本地模型或外部模型，但保留规则版 fallback。
8. 增加报告增强：导出 HTML 或更适合作品集展示的报告页面。
