"""Export PDF regions losslessly in layout, rendered at a chosen DPI.
Usage: python export_assets.py [--pdf file.pdf] [--config regions.json] [--dpi 400]
Coordinates in the JSON are PDF points, measured from the top-left.
"""
import argparse
import csv
import hashlib
import html
import json
from pathlib import Path
import fitz

BASE = Path(__file__).resolve().parent

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pdf', type=Path)
    parser.add_argument('--config', type=Path, default=BASE/'regions.json')
    parser.add_argument('--output', type=Path, default=BASE/'导出结果')
    parser.add_argument('--dpi', type=int, default=400)
    args = parser.parse_args()
    if not 72 <= args.dpi <= 1200:
        parser.error('DPI must be between 72 and 1200')
    config = json.loads(args.config.read_text(encoding='utf-8'))
    pdf = args.pdf or (BASE/config['pdf']).resolve()
    digest = hashlib.sha256(pdf.read_bytes()).hexdigest()
    if digest != config['sha256']:
        parser.error('PDF does not match this region configuration. Create a configuration for that PDF first.')
    args.output.mkdir(parents=True, exist_ok=True)
    rows, cards = [], []
    with fitz.open(pdf) as doc:
        for item in config['regions']:
            page = doc[item['page']-1]
            variants = [('01_图片' if item['kind']=='figure' else '02_表格' if item['kind']=='table' else '03_公式', item['rect'])]
            if 'caption_rect' in item:
                variants.append(('04_图片含图注', item['caption_rect']))
            for folder, coords in variants:
                rect = fitz.Rect(coords)
                if rect.is_empty or not page.rect.contains(rect):
                    raise ValueError(f'Invalid crop: {item["id"]}')
                name = f'{item["id"]}_p{item["page"]:02d}.png'
                relative = Path(folder)/name
                target = args.output/relative
                target.parent.mkdir(exist_ok=True)
                pix = page.get_pixmap(dpi=args.dpi, clip=rect, colorspace=fitz.csRGB, alpha=False)
                pix.save(target)
                rows.append({'id':item['id'],'category':folder,'page':item['page'],'file':relative.as_posix(),'dpi':args.dpi,'width':pix.width,'height':pix.height,'rect':json.dumps(coords),'caption':item.get('caption','')})
                cards.append(f'<article><h3>{html.escape(folder+" / "+name)}</h3><a href="{relative.as_posix()}"><img loading="lazy" src="{relative.as_posix()}"></a><p>{html.escape(item.get("caption",""))}</p></article>')
    with (args.output/'素材索引.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=rows[0].keys());writer.writeheader();writer.writerows(rows)
    (args.output/'预览索引.html').write_text('<!doctype html><meta charset="utf-8"><title>论文素材索引</title><style>body{font-family:Arial,sans-serif;background:#eee;margin:24px}main{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px}article{background:white;padding:18px;break-inside:avoid}img{width:100%;height:260px;object-fit:contain}p{font-size:13px}h3{font-size:16px}</style><h1>论文素材索引</h1><p>点击图片查看高清原图。图号、表号和公式号沿用论文；页码为 PDF 页码。</p><main>'+''.join(cards)+'</main>',encoding='utf-8')
    (args.output/'导出记录.json').write_text(json.dumps({'source':str(pdf),'sha256':digest,'dpi':args.dpi,'asset_count':len(config['regions']),'png_count':len(rows),'items':rows},ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Exported {len(config["regions"])} assets / {len(rows)} PNGs to {args.output}')

if __name__ == '__main__':
    main()
