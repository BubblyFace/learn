# 检索评测实验说明

## 被测对象

`evaluate_retrieval.py` 动态加载：

```text
../agent-memory/02-rag/mini_rag.py
```

被测检索器返回段落切块，但当前人工标签是来源文档。因此脚本先按首次出现顺序
把结果去重为文档排名，再计算文档级指标。这一步叫做**对齐评测粒度**。

## 精确率与召回率

记前 $K$ 个检索结果为 $T_K$，人工标注的相关文档集合为 $R$。在返回满 $K$ 条且存在相关文档的情况下：

$$
\mathrm{Precision@}K = \frac{|T_K \cap R|}{K}
$$

$$
\mathrm{Recall@}K = \frac{|T_K \cap R|}{|R|}
$$

假如共有 4 篇相关文档，前 3 条结果命中了其中 2 篇，精确率就是 $2/3$，召回率是 $2/4$。

## 运行

```bash
python3 03-retrieval-evaluation/evaluate_retrieval.py --k 1 --details
python3 03-retrieval-evaluation/evaluate_retrieval.py --k 2 --details
python3 03-retrieval-evaluation/evaluate_retrieval.py --k 3 --details
python3 03-retrieval-evaluation/evaluate_retrieval.py --k 2 --min-score 0.11
```

观察：

- K 增大时 Recall 通常上升，但 Precision 可能下降。
- MRR 只关心第一个相关结果，无法反映多个相关证据是否全部召回。
- nDCG 可以表达“核心来源”和“辅助来源”的等级差异。
- 无答案样本不参与普通 Recall，而是单独计算 `correct_rejection`。
- 提高分数阈值能减少无答案误报，也可能漏掉较弱但相关的第二来源。

## 作为回归门禁

```bash
python3 03-retrieval-evaluation/evaluate_retrieval.py \
  --k 2 \
  --min-score 0.11 \
  --min-recall 0.875 \
  --min-correct-rejection 1.0
```

低于门槛时脚本退出码为 1。但门槛只能在评测集足够可信、版本固定，并且团队理解
其业务含义后使用。当前小样本中，这个阈值会把正确拒绝率从 0 提到 1，同时把
Recall@2 从 0.938 降到 0.875；这正是需要显式决定的取舍。

## 练习

1. 给 `cases.jsonl` 新增三个同义改写问题。
2. 把 `mini_rag.py` 的 `top_k` 或分词方式改掉，观察哪些样本退化。
3. 将标签粒度改为具体段落，比较文档级和切块级 Recall。
4. 给失败样本加 `difficulty` 和 `tags`，按切片汇总指标。
