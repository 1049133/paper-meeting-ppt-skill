# paper-meeting-ppt-skill

将科研论文 PDF 制作为中文组会讲解 PPT 的 Codex skill。

## 内容

- `SKILL.md` 提供论文阅读、图表提取、公式解析、模板排版和交付检查流程
- `scripts/extract_pdf_assets.py` 扫描 PDF 中的编号图表，并按区域配置导出高清 PNG
- `scripts/export_assets.py` 按带 SHA-256 校验的区域配置批量导出图片、表格、公式和预览索引
- `references/` 保存特定论文或项目使用的区域配置示例

## 使用

将此目录放入 Codex skills 目录后，使用 `$paper-meeting-ppt` 调用。先运行扫描脚本建立图表清单，再为当前 PDF 编写区域配置，最后导出素材并按 `SKILL.md` 制作 PPT。

脚本依赖 Python、PyMuPDF（`fitz`）和 PowerPoint/PPTX 编辑运行环境。区域坐标使用 PDF 点，原点位于页面左上角。

## 许可证

MIT License，见 `LICENSE`。
