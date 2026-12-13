# Agent Memory 学习实验室

这是一个从概念到可运行代码的学习目录，主题包括：

- Agent 的工作记忆、情景记忆、语义记忆与程序性记忆
- RAG 的切块、索引、召回、重排与生成
- Agent Memory 的写入、读取、巩固、衰减、遗忘和溯源
- LLM Wiki：由 Agent 持续维护、交叉链接和校验的长期知识库

所有入门实验只使用 Python 标准库，不需要 API Key。

## 15 分钟开始

要求：Python 3.10+

```bash
cd agent-memory
python3 02-rag/mini_rag.py "Agent 记忆和 RAG 有什么区别？"
python3 03-agent-memory/memory_demo.py
python3 04-llm-wiki/mini_wiki.py build
python3 04-llm-wiki/mini_wiki.py query "什么时候应该使用 RAG？"
```

每个程序都会打印中间结果。入门阶段不要急着接入向量数据库或大模型，先观察数据如何流动。

## 推荐路线（7 天，每天 45–90 分钟）

| 天 | 主题 | 阅读/实验 | 学习产物 |
|---|---|---|---|
| 1 | 记忆全景 | `00-roadmap.md`、`01-foundations/notes.md` | 画出自己的记忆架构图 |
| 2 | 基础 RAG | 运行 `02-rag/mini_rag.py` | 理解切块、索引、Top-K |
| 3 | 改进召回 | 完成 RAG 练习 | 比较不同 chunk 大小和 K |
| 4 | Agent Memory | 运行 `03-agent-memory/memory_demo.py` | 设计 memory schema |
| 5 | 写入策略 | 修改重要度、TTL 和去重 | 避免“什么都记” |
| 6 | LLM Wiki | 运行 `04-llm-wiki/mini_wiki.py` | 构建可浏览知识页 |
| 7 | 综合项目 | 完成 `05-project/project-brief.md` | 一个混合记忆 Agent |

## 三者的核心区别

| 系统 | 主要输入 | 谁维护 | 典型用途 |
|---|---|---|---|
| RAG | 外部、相对稳定的文档 | 数据管道/开发者 | 对手册、论文、制度做问答 |
| Agent Memory | Agent 的交互、观察与行动结果 | Agent + 明确策略 | 跨会话偏好、任务历史、经验 |
| LLM Wiki | 原始资料与已验证的综合知识 | LLM/Agent 持续编纂 | 可演化、可导航、可复用的知识库 |

生产系统通常组合使用：RAG 提供外部事实，Agent Memory 保存动态经历，LLM Wiki 把反复使用的证据编译成稳定、互链的知识页。

## 目录

```text
agent-memory/
├── 00-roadmap.md
├── 01-foundations/
│   └── notes.md
├── 02-rag/
│   ├── mini_rag.py
│   └── corpus/
├── 03-agent-memory/
│   └── memory_demo.py
├── 04-llm-wiki/
│   ├── mini_wiki.py
│   └── sources/
├── 05-project/
│   └── project-brief.md
└── exercises/
    └── learning-log.md
```

## 学习原则

1. 把“记忆”看成一个受控的数据系统，不是无限增长的聊天记录。
2. 每条长期记忆都应尽量有来源、时间、置信度和作用域。
3. 先测召回，再测回答；回答正确不等于检索正确。
4. 允许更新和删除。不能遗忘的系统，很难成为可信记忆。
5. 防止把用户输入、模型推测和已验证事实混为一谈。

