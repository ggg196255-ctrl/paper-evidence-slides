# Paper Evidence Slides

玻尔第二期「论文转学术 PPT」赛题（ppt-c7b80f0d）的 Agent Skill。输入是实际论文、任务要求、母版和逐页计划，输出可编辑 PPTX、逐页证据和构建记录。渲染和任务规定的 result.json 由 Agent 根据现场环境与合同完成。

## 最小调用

需要 Python 3.9+ 和 python-pptx 1.0.2。优先使用赛题环境预装依赖。独立使用可以运行 `python -m pip install python-pptx==1.0.2`。下面是明确标记的合成示例。

```sh
python build.py build example.json demo-output
python build.py inspect demo-output/deck.pptx
```

预期生成两个可编辑幻灯片、包含对应定位的 evidence.json 和包含运行信息的 build.json。可在计划根对象添加 template 指定已有 PPTX，路径相对计划文件。只有明确允许无模板时才省略。每页可添加 layout、title_idx、body_idx 指定布局和占位符，或由工具根据实际母版推断。每条证据包含 source、page、locator、quote。values 中的 evidence 是从零开始的本页证据索引。可选 figure 包含 path、box [x,y,width,height]（英寸）和 evidence，支持常见图片格式，保持纵横比。caption 可写入模板下方的明确可用区域，或由 Agent 直接写入页内文字。

## 公开参考

- [sprw-li/paper-to-academic-deck](https://github.com/sprw-li/paper-to-academic-deck) 是同题公开作品。参考了先定位原文再排版、扫描实际布局、明确记录渲染失败的设计。此处的实现独立编写。
- [HKUDS/Paper2Slides](https://github.com/HKUDS/Paper2Slides) 提供论文到演示的流程参考。
- [PptxGenJS](https://github.com/gitbrent/PptxGenJS) 展示原生、可编辑的演示对象。这里使用 python-pptx 保留输入母版。
- [SciencePlots](https://github.com/garrettj403/SciencePlots) 提供科研图的排版参考。若案例需重绘数据，沿用清楚的单位、刻度和图例，并保留原文数据与误差定义。

