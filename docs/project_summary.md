# 项目总结

## 1. 项目背景

AI Resume Match & Application Agent 面向实习求职准备场景，解决候选人在投递前难以快速判断 JD 与简历匹配度、难以定位能力缺口、难以生成针对性投递材料和面试准备内容的问题。

项目从最初的简历匹配助手逐步演进为规则版 AI Agent 工作流系统，强调本地可运行、可解释、可复现和适合面试讲解。

## 2. 核心功能

- 输入岗位 JD 和个人简历，计算综合匹配度。
- 支持 TXT / PDF / DOCX 简历上传解析。
- 提取岗位关键词、简历关键词和核心能力缺口。
- 生成简历优化建议、项目经历 bullet 和投递话术。
- 生成预测面试问题和 60 秒自我介绍草稿。
- 展示 Agent 工作流执行状态和 Agent Trace。
- 导出 `analysis_report.md` 和 `agent_trace.md`。
- 提供样例验收脚本和 unittest 测试。

## 3. 技术架构

项目采用分层结构：

- `core/`：文本处理、关键词体系、评分逻辑、材料生成、报告构造和 Trace 构造。
- `agents/`：规则版 Agent 节点封装。
- `tools/`：Document Parser Tool，用于解析上传简历文件。
- `workflows/`：JobApplicationWorkflow，负责编排 Agent。
- `app.py`：Streamlit 页面入口。
- `scripts/`：样例验收脚本。
- `tests/`：基础自动化测试。
- `docs/`：项目说明、面试讲解和架构总结。

## 4. Agent 工作流

当前执行流程：

```text
Document Parser Tool（可选）
-> Resume Agent
-> JD Agent
-> Match Agent
-> Application Agent
-> Interview Agent
-> Report / Trace Output
```

每个 Agent 都有明确职责，Workflow 返回统一结构：

```python
{
    "resume_profile": ...,
    "jd_profile": ...,
    "match_result": ...,
    "application_materials": ...,
    "interview_preparation": ...,
    "agent_trace": ...,
}
```

## 5. 工程化设计

- 核心逻辑从单文件拆分到 `core/`，提高可维护性。
- Agent 层封装任务边界，方便后续替换为 LLM Agent。
- Tool 层独立处理文档解析，避免页面和 Agent 混杂文件处理逻辑。
- Trace 层记录每个 Agent 的输入摘要、输出摘要和关键数字。
- Human-in-the-loop 保留用户最终确认权，不做自动批量投递。
- `.gitignore` 忽略虚拟环境、缓存、日志和生成报告，保持仓库干净。

## 6. 测试验证

项目提供两类验证方式：

```bash
python scripts/validate_sample.py
python -m unittest discover -s tests
```

样例基准：

```text
综合匹配度：49.20
TF-IDF 文本相似度：31.93
核心能力覆盖率：60.71
匹配等级：中等匹配
```

测试覆盖：

- Workflow 返回结构。
- 样例评分基准。
- TXT 文档解析。
- PDF / DOCX 解析函数存在性。
- Agent Trace Markdown 构造。

## 7. 求职场景价值

对用户：

- 快速判断某个 JD 是否值得投递。
- 快速定位简历中的能力缺口。
- 获得投递前可参考的项目 bullet、打招呼语和面试问题。
- 通过 Agent Trace 理解系统分析过程。

对项目展示：

- 体现 AI Agent 工作流设计能力。
- 体现文本处理、评分建模和工程拆分能力。
- 体现文档解析、可解释性、测试验收和人机协作意识。

## 8. 后续扩展计划

- 接入 LLM Provider，增强 JD 语义解析和材料生成自然度。
- 使用 LangGraph 管理 Agent 状态流、失败重试和人工确认节点。
- 增加 RAG 知识库，用于岗位知识、面试题和项目表达增强。
- 增加岗位投递记录、简历版本管理和后续跟进提醒。
- 增加多岗位横向对比和投递优先级排序。
- 增强文件解析能力，支持复杂排版 PDF / DOCX。
