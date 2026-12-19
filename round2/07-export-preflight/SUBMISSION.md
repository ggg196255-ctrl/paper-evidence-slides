# 好任务

本 Skill 面向已有 matplotlib 科研图稿的 TIFF/PDF/EPS 规范导出与真实文件预检。它不重新分析数据或美化科学内容，重点解决尺寸、DPI、颜色、压缩、矢量/字体和文件完整性在导出后失真，以及报告与文件不一致的问题。

# 好作品

`scripts/export_artwork.py` 动态调用输入脚本的 `make_figure()`，按配置导出精确文件名，并重新读取保存后的字节。TIFF 用 Pillow 实测像素、DPI、物理尺寸、模式与压缩；PDF/EPS 解析签名、页面框、字体/位图标记，并在工具可用时生成预览。`preflight.json` 的每项都有 required、measured、pass，无法检测的属性不会假装通过。

# 好效果

本地已做语法与合成图调用检查；未使用隐藏测试或声称外部软件兼容。PDF/EPS 的字体嵌入和透明效果仍取决于实际后端，视觉裁切与特殊字形必须检查真实渲染，缺工具时状态应为 partial。


Python 3.10+, matplotlib, Pillow, pdfplumber, pypdfium2, Ghostscript. See SKILL.md for scripts/result.py and verification limits.
