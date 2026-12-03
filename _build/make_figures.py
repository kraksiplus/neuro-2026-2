#!/usr/bin/env python3
"""Recorta las figuras de las guías desde sus fuentes y las deja en assets/fig.

Cada figura se define una vez: de qué PDF y página sale, y qué caja se recorta.
Las cajas de Kandel van en puntos de la página; las de Langman son la imagen
incrustada de la diapositiva, a resolución nativa; la de Purves es un recorte de
la foto de página ya exportada.

Uso:
    python3 _build/make_figures.py            # todas
    python3 _build/make_figures.py --only 02  # solo nombres que empiezan con 02
"""
import argparse
from pathlib import Path

import pymupdf
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
CERT = ROOT.parent / "Certamenes" / "C1"
KANDEL = CERT / "complementario" / "Principles of Neural Science - chap {}.pdf"
SLIDES = CERT / "Neurociencias C1.pdf"
PURVES = CERT / "paginas" / "purves-1---67-a-536"
DEST = ROOT / "assets" / "fig"

DPI = 500
MAX_SIDE = 1800
QUALITY = 88

FIGURES = [
    # Guía 02 · Kandel fig. 45-1A y 45-1B-E, Langman días 22-23 y 25-28
    dict(out="02-gastrulacion-kandel.jpg", kind="kandel", ch="45", page=2, box=(220, 90, 560, 202)),
    dict(out="02-neurulacion-kandel.jpg", kind="kandel", ch="45", page=2, box=(222, 200, 558, 619)),
    dict(out="02-cierre-tubo-langman.jpg", kind="slide", page=14),
    dict(out="02-flexuras-langman.jpg", kind="slide", page=17),
    # Guía 04 · Kandel figs. 9-4, 10-10, 10-7 y 9-13; Purves p. 83
    dict(out="04-nernst-goldman-kandel.jpg", kind="kandel", ch="9", page=6, box=(80, 32, 502, 580)),
    dict(out="04-canal-sodio-estados-kandel.jpg", kind="kandel", ch="10", page=12, box=(58, 126, 564, 568)),
    dict(out="04-potencial-accion-kandel.jpg", kind="kandel", ch="10", page=8, box=(310, 458, 556, 632)),
    dict(out="04-saltatorio-kandel.jpg", kind="kandel", ch="9", page=18, box=(36, 74, 300, 508)),
    dict(out="04-canalopatias-purves.jpg", kind="purves", page="p0004", box=(110, 255, 1420, 630)),
]


def kandel_page(ch: str, page: int) -> Image.Image:
    doc = pymupdf.open(str(KANDEL).format(ch))
    pix = doc[page].get_pixmap(dpi=DPI)
    return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)


def crop_kandel(spec: dict) -> Image.Image:
    page = kandel_page(spec["ch"], spec["page"])
    scale = DPI / 72
    box = tuple(round(v * scale) for v in spec["box"])
    return page.crop(box)


def crop_slide(spec: dict) -> Image.Image:
    doc = pymupdf.open(SLIDES)
    xref = doc[spec["page"]].get_images(full=True)[0][0]
    image = doc.extract_image(xref)
    tmp = DEST / ".slide.tmp"
    tmp.write_bytes(image["image"])
    try:
        return Image.open(tmp).convert("RGB")
    finally:
        tmp.unlink(missing_ok=True)


def crop_purves(spec: dict) -> Image.Image:
    page = Image.open(PURVES / f"{spec['page']}.jpg").convert("RGB")
    fig = page.crop(spec["box"])
    return ImageOps.autocontrast(fig, cutoff=1)


def fit(image: Image.Image) -> Image.Image:
    if max(image.size) <= MAX_SIDE:
        return image
    scale = MAX_SIDE / max(image.size)
    return image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    args = ap.parse_args()

    DEST.mkdir(parents=True, exist_ok=True)
    for spec in FIGURES:
        if args.only and not spec["out"].startswith(args.only):
            continue
        image = {"kandel": crop_kandel, "slide": crop_slide, "purves": crop_purves}[spec["kind"]](spec)
        image = fit(image)
        image.save(DEST / spec["out"], "JPEG", quality=QUALITY, optimize=True)
        size_kb = (DEST / spec["out"]).stat().st_size // 1024
        print(f"{spec['out']:<40} {image.width}x{image.height}  {size_kb} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
