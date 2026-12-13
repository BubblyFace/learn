# LLM Evaluation 学习实验室

这是一个从评测目标、数据集、指标到回归测试的本地学习目录，重点覆盖：

- RAG 检索评测：Hit@K、Precision@K、Recall@K、MRR、nDCG
- 回答评测：关键词/来源 ID 代理检查、正确拒答与人工语义 rubric
- Agent 评测：任务成功、工具选择、轨迹效率、策略违规
- Memory 评测：过期、删除、隔离、冲突和抗投毒
- LLM-as-judge：评分设计、校准、偏差与稳定性

入门实验只使用 Python 标准库，不需要 API Key。这里会直接复用同级
`agent-memory/` 中的 RAG 示例作为第一个被测系统。

## 10 分钟开始

要求：Python 3.10+

```bash
cd llm-evaluation
python3 03-retrieval-evaluation/evaluate_retrieval.py --k 2 --details
python3 04-answer-evaluation/evaluate_answers.py --details
python3 05-agent-evaluation/evaluate_trajectories.py --details
python3 run_all.py
python3 run_all.py --check
python3 -m unittest discover -s tests -v
```

`run_all.py` 是演示模式，数据里故意放了坏答案和违规轨迹，所以出现 `FAIL`
不代表脚本崩溃。`run_all.py --check` 会验证检索门槛、教学样本的预期
PASS/FAIL 和单元测试。

第一次运行时，先回答三个问题：

1. 每条样本的“正确结果”是谁定义的？
2. 一个总分是否掩盖了某个关键维度失败？
3. 指标变好，是否真的代表用户体验变好？
4. 证据不足时，系统能否正确拒答？

## 推荐路线

| 天 | 主题 | 阅读与实验 | 学习产物 |
|---|---|---|---|
| 1 | 评测全景 | `00-roadmap.md`、`01-foundations/notes.md` | 写出被测对象与失败定义 |
| 2 | 评测集 | `02-datasets/notes.md`、查看 JSONL 样本 | 新增 3 条边界样本 |
| 3 | 检索评测 | 运行 `03-retrieval-evaluation/` | 比较 K=1、2、3 |
| 4 | 回答评测 | 运行 `04-answer-evaluation/` | 改写一个 rubric |
| 5 | Agent 评测 | 运行 `05-agent-evaluation/` | 新增一个安全场景 |
| 6 | LLM 裁判 | 阅读 `06-llm-as-judge/notes.md` | 设计人工校准集 |
| 7 | 综合项目 | 完成 `07-project/project-brief.md` | 建立首个回归基线 |

## 目录

```text
llm-evaluation/
├── eval_metrics.py
├── run_all.py
├── 00-roadmap.md
├── 01-foundations/
├── 02-datasets/
├── 03-retrieval-evaluation/
├── 04-answer-evaluation/
├── 05-agent-evaluation/
├── 06-llm-as-judge/
├── 07-project/
├── exercises/
└── tests/
```

## 学习原则

1. 先定义失败，再选择指标。
2. 检索、拒答、生成、Agent 轨迹分层评测，避免只看最终答案。
3. 先做小而可信的人工样本集，再追求规模。
4. 同时保留正常、困难、边界和对抗样本。
5. 报告分项指标、样本数和失败案例，不只报一个平均分。
6. 关键词等代理指标只做它声明的检查，不冒充语义忠实性。
7. 自动指标用于筛查和回归，重要判断仍需人工校准。
