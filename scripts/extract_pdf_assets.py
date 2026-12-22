"""Scan numbered PDF figures/tables and export specified source-page regions.

Usage:
  python extract_pdf_assets.py scan paper.pdf --out scan.json
  python extract_pdf_assets.py extract paper.pdf --regions regions.json --out assets

regions.json: [{"id":"Fig. 1", "page":2, "rect":[x0,y0,x1,y1]}, ...]
Coordinates are PDF points; page numbers are one-based.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

import fitz


CAPTION = re.compile(r"^\s*(Fig\.?\s*\d+|TABLE\s+[IVXLCDM]+|Table\s+\d+)\b", re.I)


def scan(pdf):
    found = []
    with fitz.open(pdf) as doc:
        for page_no, page in enumerate(doc, 1):
            for block in page.get_text("blocks"):
                text = block[4].strip()
                m = CAPTION.match(text)
                if m:
                    found.append({"id": m.group(1), "page": page_no,
                                  "caption_rect": [round(v, 2) for v in block[:4]],
                                  "caption": " ".join(text.split())})
    return found


def extract(pdf, regions, out_dir, dpi):
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = []
    with fitz.open(pdf) as doc:
        for entry in regions:
            page_no = int(entry["page"])
            if not 1 <= page_no <= len(doc):
                raise ValueError(f"Invalid page: {entry}")
            page = doc[page_no - 1]
            rect = fitz.Rect(entry["rect"])
            if rect.is_empty or rect not in page.rect:
                raise ValueError(f"Invalid rectangle: {entry}")
            ident = entry["id"]
            filename = re.sub(r"[^A-Za-z0-9_-]+", "_", ident).strip("_") + ".png"
            target = out_dir / filename

            # Export a source image without re-rendering only if its bounds match
            # the complete requested figure. Composite and vector art use PDF clip.
            method = "pdf_clip"
            images = page.get_images(full=True)
            for im in images:
                xref = im[0]
                placements = page.get_image_rects(xref)
                if any(abs(r.x0-rect.x0)<1 and abs(r.y0-rect.y0)<1 and
                       abs(r.x1-rect.x1)<1 and abs(r.y1-rect.y1)<1 for r in placements):
                    raw = doc.extract_image(xref)
                    if raw["ext"].lower() == "png":
                        target.write_bytes(raw["image"])
                        method = "embedded_png"
                    break
            if method == "pdf_clip":
                pix = page.get_pixmap(matrix=fitz.Matrix(dpi/72, dpi/72),
                                      clip=rect, alpha=False)
                pix.save(target)
            manifest.append({**entry, "file": str(target), "method": method,
                             "sha256": hashlib.sha256(target.read_bytes()).hexdigest()})
    (out_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def main():
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["scan", "extract"])
    p.add_argument("pdf", type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--regions", type=Path)
    p.add_argument("--dpi", type=int, default=300)
    args = p.parse_args()
    if args.mode == "scan":
        result = scan(args.pdf)
        args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Found {len(result)} numbered figures and tables")
    else:
        if not args.regions:
            p.error("extract requires --regions")
        regions = json.loads(args.regions.read_text(encoding="utf-8"))
        print(f"Exported {len(extract(args.pdf, regions, args.out, args.dpi))} assets")


if __name__ == "__main__":
    main()
