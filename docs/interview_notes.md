# 面试讲解笔记

## 1. 项目一句话介绍

AI Resume Match & Application Agent 是一个面向实习求职场景的 AI Agent 工作流系统，支持 Rule-based Workflow、LangGraph Workflow、可选 LLM 表达增强和本地投递记录，覆盖简历文件解析、JD 分析、岗位匹配评估、求职材料生成、面试准备、Agent 执行轨迹导出和分析历史管理。

## 2. 为什么做这个项目

实习求职时，候选人经常遇到三个问题：看不清 JD 的核心要求、不知道简历和岗位差距在哪里、临投递前缺少可直接使用的项目 bullet 和面试准备材料。这个项目把这些动作做成一个本地可运行的工具，让用户能用一份 JD 和一份简历快速得到匹配分析、能力缺口、投递话术和面试问题。

对实习项目展示来说，它也能体现完整的软件工程闭环：文本处理、评分算法、Agent 工作流、LangGraph 状态图编排、文件解析、可解释 Trace、本地持久化、测试验收和文档沉淀。

## 3. 为什么采用 Agent 工作流

求职准备本身不是一个单点任务，而是多个连续子任务：

1. 解析简历。
2. 分析 JD。
3. 评估匹配度。
4. 生成投递材料。
5. 准备面试问题。

因此我把系统拆成多个规则版 Agent 节点，并在 V3.0 用 LangGraph StateGraph 做了一层可选编排。这样每个节点的输入输出更清楚，V3.1 再把 LLM 限制在表达增强层，而不需要推翻整个项目。

## 4. 每个 Agent 节点的职责

- Resume Agent：接收简历纯文本，完成分词、能力关键词提取和能力类别统计。
- JD Agent：接收岗位 JD 和岗位类型，提取岗位要求关键词和能力类别统计。
- Match Agent：复用核心评分逻辑，输出 TF-IDF 文本相似度、核心能力覆盖率、综合匹配度、匹配等级和能力缺口。
- Application Agent：整理简历优化建议、项目经历 bullet、BOSS 直聘打招呼语和正式投递备注；V3.1 可选生成 LLM 增强版求职材料。
- Interview Agent：整理预测面试问题、60 秒自我介绍和项目讲解要点；V3.1 可选生成 LLM 增强版面试准备。
- Application Store：V3.2 新增的本地投递记录模块，使用 sqlite3 保存分析快照、投递状态和备注。
- JobApplicationWorkflow：规则版线性编排上述 Agent，返回完整 workflow_result。
- LangGraphJobApplicationWorkflow：使用 StateGraph 将上述 Agent 编排为状态图，返回结构尽量与规则版一致，并额外标记 `workflow_type=langgraph`。

## 5. Document Parser Tool 的作用

Document Parser Tool 负责把上传的 TXT / PDF / DOCX 简历解析成纯文本。它不做匹配评分，也不做关键词分析，只把文件输入转换成 Resume Agent 可以处理的文本输入。

当前实现：

- TXT：支持 UTF-8，失败后兼容 GBK。
- PDF：使用 PyMuPDF / fitz 提取页面文本。
- DOCX：使用 python-docx 提取段落和表格文本。

这样设计可以把“工具调用”和“Agent 分析”分开；V3.0 暂时只把五个 Agent 编排进 LangGraph，后续可以再把 Document Parser Tool 注册为独立 Tool 节点。

## 6. Human-in-the-loop 的设计原因

项目不做自动批量投递，而是采用 human-in-the-loop：

- Agent 负责解析、分析、建议和草稿生成。
- 用户负责确认简历修改、投递话术和最终投递动作。

原因是求职材料涉及个人经历真实性和真实公司互动，不能让系统替用户做不可逆决策。当前版本定位是求职准备辅助工具，而不是自动投递机器人。

V3.2 的投递记录延续这个设计：系统可以保存“待投递、已投递、已沟通、面试中、已结束”等状态，但状态更新由用户手动确认。它是 Application Log，不是招聘网站自动化工具。

## 7. Agent Trace 的作用

Agent Trace 用于解释每个 Agent 节点做了什么。它记录：

- 节点名称。
- 执行状态。
- 输入摘要。
- 输出摘要。
- 关键数字，例如关键词数量、匹配分数、生成材料数量。

Trace 不保存完整简历或完整 JD，避免内容过长，也减少隐私风险。用户可以在页面中查看 Trace，也可以下载 `agent_trace.md`。

## 8. 规则版 Agent 与 LLM Agent / LangGraph Agent 的区别

当前有两种 Workflow 和两个旁路增强模块：

- Rule-based Workflow：不依赖 LangGraph，是默认稳定模式。
- LangGraph Workflow：依赖 `langgraph`，用 StateGraph 编排同一批 Agent。
- 默认情况下两种模式都不调用外部 API，也不接入 LangChain Agent、RAG 或外部数据库服务。
- 两种模式都使用本地规则、关键词体系、TF-IDF、模板生成和工具类作为稳定主链路。
- V3.1 的 LLM 增强是可选表达层，只接在 Application Agent 和 Interview Agent 后面，不进入 Match Agent。
- V3.2 的本地历史是可选持久化层，只在用户保存时写入 SQLite，不进入 Match Agent。
- 优点是稳定、可复现、方便测试和讲解；缺点是语义理解和生成自然度有限。

V3.1 接入 LLM 的方式是“规则评分 + LLM 表达增强”：评分链路继续可解释、可复现，LLM 只提升求职材料和面试回答的自然度。没有 API Key 或调用失败时，系统自动回退规则版内容。

## 9. 项目不足

- 关键词体系仍然是人工维护，覆盖面有限。
- TF-IDF 对语义相似度理解有限，无法完全替代语义模型。
- PDF / DOCX 解析对复杂排版简历仍可能不稳定。
- 当前历史记录是本地单机版本，暂不支持多设备同步或复杂统计。
- 默认求职材料是规则模板生成，自然度不如 LLM；开启 V3.1 增强后可以改善表达，但仍需要用户人工确认。

## 10. 后续优化方向

- 扩展 LangGraph checkpoint、interrupt、persistence 和人工确认节点。
- 优化本地或外部 LLM Provider 适配，但保留规则版 fallback。
- 增加多岗位横向对比和投递优先级排序。
- 增加投递历史统计、简历版本管理和后续跟进提醒。
- 增强 PDF / DOCX 复杂排版解析能力。

## 11. 面试官可能追问的问题与回答思路

### Q1：为什么不用大模型，为什么还叫 Agent？

回答思路：Agent 的核心在于把复杂任务拆成有输入输出边界的节点，并通过 Rule-based Workflow 或 LangGraph Workflow 编排。V3.1 已经支持可选 LLM 表达增强，但评分和关键词主链路仍是规则版，这样既能展示工程编排，又能保持结果可解释、可复现。

### Q2：匹配分数是怎么计算的？

回答思路：综合匹配度 = 0.6 * 核心能力覆盖率 + 0.4 * TF-IDF 文本相似度。TF-IDF 衡量文本整体相似度，核心能力覆盖率衡量简历是否命中 JD 中的领域关键词，两者结合可以减少纯文本相似度被泛词干扰的问题。

### Q3：Agent Trace 有什么意义？

回答思路：Trace 让用户看到每个 Agent 做了什么，比如识别了多少关键词、最终评分是多少、生成了多少材料。它提升可解释性；在 LangGraph 模式下，Trace 也对应状态图里每个节点的执行摘要。

### Q4：为什么不做自动投递？

回答思路：投递涉及个人选择、材料真实性和真实公司互动。当前系统定位是辅助决策，所以保留 human-in-the-loop，用户确认后再投递。

### Q5：如何保证后续修改不破坏分数？

回答思路：V2.4 增加了 `scripts/validate_sample.py` 和 unittest，V3.0 又给脚本增加了 `--workflow langgraph`，V3.1 默认验收显式关闭 LLM，并增加 LLM fallback 测试。samples 的基准分数固定，除非主动修改评分规则，否则测试失败就说明行为被破坏。

### Q6：V3.0 是怎么引入 LangGraph 的？

回答思路：我没有改原来的 `JobApplicationWorkflow`，而是新增 `LangGraphJobApplicationWorkflow`。它定义 `JobApplicationState`，把 Resume、JD、Match、Application、Interview 五个 Agent 映射成 StateGraph 节点，边是 `START -> resume -> jd -> match -> application -> interview -> END`。节点内部复用原有 Agent，所以分数和材料输出保持一致；如果 langgraph 不可用，页面仍可切回 Rule-based Workflow。

### Q7：为什么 V3.0 不直接接 LLM？

回答思路：V3.0 的目标是升级编排层，不是改变模型能力。外部 LLM 会引入 API key、网络、费用和输出随机性，不利于本地复现和验收。所以先保证 LangGraph 状态图和规则版输出一致。V3.1 再把 LLM 接到 ApplicationAgent 和 InterviewAgent，用于表达增强，不参与评分。

### Q8：为什么 V3.1 不让 LLM 参与匹配分数？

回答思路：匹配分数是项目的核心可解释结果，需要能通过 TF-IDF、核心能力覆盖率和关键词命中追溯。LLM 适合改写表达，但输出有随机性，也可能受提示词影响。如果让 LLM 参与评分，样例验收和面试讲解都会变得不稳定。所以 V3.1 采用“规则评分 + LLM 表达增强”，既保留可复现分数，又提升材料自然度。

### Q9：如果 LLM 没有配置 API Key，会发生什么？

回答思路：不会影响项目运行。`LLMClient` 默认关闭；即使用户开启开关但没有配置 API Key、模型名或 Base URL，也只会返回 `None` 并记录友好错误。Workflow 会把 `llm_status` 标记为 failed，然后继续展示规则版求职材料和面试准备。

### Q10：V3.2 的本地投递记录算不算 Agent Memory？

回答思路：可以把它理解为最小可用的 Application Log 或 Agent Memory 雏形。它记录每次分析的公司、岗位、匹配分数、匹配等级、缺失关键词、报告、Trace、投递状态和备注。后续如果做多轮求职规划或投递复盘，就可以基于这些历史记录做统计和建议。但当前它不参与评分，也不会影响下一次 Workflow 输出。

### Q11：为什么用 sqlite3，而不是 MySQL、PostgreSQL 或云数据库？

回答思路：这个项目面向个人求职和本地演示，数据量小，而且简历和投递记录比较敏感。sqlite3 是 Python 标准库自带的本地数据库，不需要服务部署、账号配置或网络连接，能满足保存历史记录、更新状态、删除和导出 Markdown 的需求，也更适合 GitHub 作品集展示。

### Q12：为什么不接 Boss 直聘或实习僧自动投递？

回答思路：自动投递涉及平台规则、账号安全、真实公司互动和候选人最终决策，不适合放在当前项目里。V3.2 只保存本地记录和状态，帮助用户复盘，不做爬虫、不做浏览器自动化、不替用户点击投递。这也符合 human-in-the-loop 设计。
