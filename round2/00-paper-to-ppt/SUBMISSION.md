# Paper Evidence Slides

## 好任务

科研组会需要把连续论文重组为离散、可讲的页面，而不是按章节截取段落。每页结论应能回到原文，数字、单位和图表可核查，讲稿补充解释而不照读页面，汇报人还能在指定模板中继续编辑。

## 好作品

Agent 先读取真实案例合同、全文和模板，再生成页级计划：一个主张、逐字证据锚点、数字绑定、图表定位、非重复讲稿与不确定性。`pipeline.py` 在写入 PPTX 前检查页数、证据、数字和备注；构建后比较主题/母版/布局 XML，重新打开文件核对标题和备注；真实 Office 渲染后再生成与现场 `output_contract` 同字段、同类型的 `result.json`。入口见 `SKILL.md`，计划接口见 `PLAN_SCHEMA.md`，公开参考边界见 `REFERENCES.md`。

## 好效果

合成自测只用于验证软件门，不冒充正式案例。它构建并重新打开两页可编辑 PPTX，检查模板关键 XML 与输出合同映射，并注入五类缺陷：虚构数字、无效物理页、备注照抄正文、页面缺证据、页数超限；缺陷必须全部被拦截。提交包验证还检查 UTF-8 文本、文件数/大小、必需文件、YAML 元信息和明显凭据泄漏。

官方三个固定案例、基础 Agent 对照和最终得分由平台运行；本作品不编造其结果。没有真实 Office 渲染预览时，运行状态必须为 `partial`，技术通过也不宣称科学结论正确。


## v3 changes and checks

This revision adds reproducible case inventory and PDF caption candidates, a template placeholder route for figures, a same-slide-count edit path for existing decks, stricter numerical evidence matching, and a render record that detects mismatched or stale PDFs and previews. Native and real-render smoke checks are documented separately from platform evaluation; synthetic checks do not imply an official benchmark gain.
