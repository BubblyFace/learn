# 学习手记

[打开站点](https://bubblyface.github.io/learn/) · [Agent Memory](agent-memory/README.md) · [LLM Evaluation](llm-evaluation/README.md) · [投资笔记](investment-notes/README.md)

## 写笔记

在任意专题目录里新建 `.md` 文件，第一行用 `# 标题`。文件名可用 `YYYY-MM-DD-slug.md` 指定日期。正文用二级标题划分章节，图片和其他笔记用相对路径引用。提交到 main 后，GitHub Actions 自动生成文章页、专题列表、搜索索引并发布。

目录页 README、template 和 learning-log 会出现在专题里，不计入首页正文数。语料库、Wiki 源材料和自动生成的 Wiki 不列为文章。私密草稿放在本地 `_drafts/`，不要上传到公开仓库。

## 图与公式

```mermaid
flowchart LR
  A[问题] --> B[召回] --> C[重排]
  C --> D[回答与引用]
```

行内写 `$x^2$`，独立公式用两个美元符号包围。

$$
\mathrm{Recall@}K = \frac{|T_K \cap R|}{|R|}
$$

共识段落可写成引用块。

```markdown
> [!CONSENSUS]
> 评估检索之前，先把人工标注和返回结果对齐到同一粒度。
```

## 本地开发

使用 Node.js 22。首次运行 `npm install`，之后 `npm test` 构建并检查链接与渲染结果。`npm run preview` 在 http://127.0.0.1:4173 预览，修改后重启预览即可。构建目录为 `dist/`，可以直接打开其中的 index.html。

在 site/build.cjs 的 topics 中注册新专题，site/imported.txt 保留首次导入的文件清单。语法高亮、公式字体和 Mermaid 脚本随构建产物一起发布。搜索、收藏和主题设置都在浏览器内处理。
