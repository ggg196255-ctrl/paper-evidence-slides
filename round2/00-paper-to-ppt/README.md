# Paper Evidence Slides

玻尔第二期「论文转学术 PPT」赛题（`ppt-c7b80f0d`）的 Agent Skill。它把真实论文、案例约束和 PPTX 模板组织为可编辑汇报，并让每页主张、数字、图表与讲稿可回到原文定位。

## 最小调用

运行环境需要 Python 3.9+、`python-pptx` 1.0.2 和 Pillow；官方案例环境预装科学 Python 与 Office/PDF 工具。`example.json` 是合成软件示例，不是正式案例答案。

```sh
python pipeline.py audit example.json
python pipeline.py build example.json demo-output
python pipeline.py verify example.json demo-output
python selftest.py
python validate_submission.py .
```

`build` 生成可编辑 `deck.pptx`、`evidence.json`、`plan.json` 和 `build.json`。在实际案例中，应使用给定 Office renderer 生成同名 PDF 与 `slide-*.png`，视觉检查并修正后再执行：

```sh
python pipeline.py result /input/case.json /app/work/plan.json /app/output
```

计划字段、数字例外和图片框规则见 `PLAN_SCHEMA.md`。完整的 Agent 操作流程、失败状态和复核门见 `SKILL.md`。公开参考及本项目与其边界见 `REFERENCES.md`。

## 可执行质量门

- 每页至少一个能在指定物理页解析的逐字锚点。
- 每个可见或口述数字都需绑定同页证据，非科研数字必须说明豁免理由。
- 备注与正文相似度不得超过计划阈值。
- 页数、项目符号数、占位符和图片证据索引在构建前检查。
- 使用模板时，主题、母版和布局 OOXML 必须逐项保持。
- 保存后重新打开并核对页数、标题和讲稿。
- 缺少真实 PDF/PNG 渲染时，`result.json` 只能标记为 `partial`。

许可证：MIT。

