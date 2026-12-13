# 回答评测实验说明

`evaluate_answers.py` 故意只实现三类可解释的确定性代理检查：

- **关键词组覆盖**：必要字符串是否原样出现。
- **来源 ID 集合匹配**：给出的文件名是否等于人工标注的来源集合。
- **禁用短语命中**：是否出现人工预先标注的错误短语。

运行：

```bash
python3 04-answer-evaluation/evaluate_answers.py --details
python3 04-answer-evaluation/evaluate_answers.py --verify-expected
```

第二条命令验证脚本是否把教学 fixture 中预设的好坏案例分对。它不是在证明这些
规则可以完整评估真实 LLM。

## 这些规则测不到什么

例如下面两句都包含“生成回答前”：

```text
RAG 会在生成回答前检索证据。
RAG 并不是在生成回答前检索证据。
```

关键词检查会把两者都视为命中。因此自动输出明确使用 `keyword_coverage` 和
`source_id_exact_match`，不把它们命名为“事实正确率”“忠实度”或“引用正确率”。

真正的语义判断需要：

1. 把答案拆成可验证主张。
2. 为每个主张找到具体证据片段。
3. 判断证据支持、反驳还是与主张无关。
4. 对无证据主张和正确拒答单独计分。
5. 用人工标注集校准任何 LLM 裁判。

## 门槛

当 `answer_cases.jsonl` 被替换为真实系统输出后，可以设置通过率门槛：

```bash
python3 04-answer-evaluation/evaluate_answers.py --min-pass-rate 0.90
```

教学数据故意包含坏答案，因此不应给当前 fixture 设置 0.90 的系统质量门槛。
