#!/usr/bin/env python3
"""Recorta las figuras de las guías desde sus fuentes y las deja en assets/fig.

Cada figura se define una vez: de dónde sale y qué caja se recorta. Las cajas de
Kandel van en puntos de la página; las de diapositiva también, sobre el lienzo de
1440 x 810; las de apuntes, en píxeles de la figura ya extraída.

Uso:
    python3 _build/make_figures.py            # todas
    python3 _build/make_figures.py --only 03  # solo nombres que empiezan con 03
"""
import argparse
import io
import urllib.request
from pathlib import Path

import pymupdf
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
CERT = ROOT.parent / "Certamenes" / "C1"
KANDEL = CERT / "complementario" / "Principles of Neural Science - chap {}.pdf"
KANDEL_BIG = CERT / "complementario" / "Principles of Neural Scienc_ (z-library.sk, 1lib.sk, z-lib.sk).pdf"
SLIDES = CERT / "Neurociencias C1.pdf"
APUNTES = CERT / "OCR" / "figuras-apuntes-c1"
DEST = ROOT / "assets" / "fig"

DPI = 500
SLIDE_DPI = 150
MAX_SIDE = 1800
QUALITY = 88

FIGURES = [
    # Guía 01 · tipos de neurona y tipos de glía
    dict(out="01-tipos-neuronas.jpg", kind="apuntes", file="fig05.jpg"),
    dict(out="01-tipos-glia.jpg", kind="apuntes", file="fig07.jpg"),
    # Guía 02 · Kandel fig. 45-1A y 45-1B-E, Langman días 22-23 y 25-28
    dict(out="02-gastrulacion-kandel.jpg", kind="kandel", ch="45", page=2, box=(220, 90, 560, 202)),
    dict(out="02-neurulacion-kandel.jpg", kind="kandel", ch="45", page=2, box=(222, 200, 558, 619)),
    dict(out="02-cierre-tubo-langman.jpg", kind="slide", page=14),
    dict(out="02-flexuras-langman.jpg", kind="slide", page=17),
    # Guía 03 · Kandel figs. 45-2, 45-6, 46-1, 46-3, 46-5 y 46-6
    dict(out="03-organizador-kandel.jpg", kind="kandel", ch="45", page=3, box=(38, 88, 290, 405)),
    dict(out="03-morfogenos-kandel.jpg", kind="kandel", ch="45", page=8, box=(268, 84, 560, 288)),
    dict(out="03-fabrica-ventricular-kandel.jpg", kind="kandel", ch="46", page=2, box=(52, 99, 532, 500)),
    dict(out="03-delta-notch-kandel.jpg", kind="kandel", ch="46", page=4, box=(245, 124, 548, 530)),
    dict(out="03-fecha-nacimiento-kandel.jpg", kind="kandel", ch="46", page=6, box=(112, 82, 490, 725)),
    dict(out="03-migracion-radial-kandel.jpg", kind="kandel", ch="46", page=8, box=(92, 80, 452, 378)),
    # Guía 04 · Kandel figs. 9-4, 10-10, 10-7 y 9-13; Purves p. 83
    dict(out="04-nernst-goldman-kandel.jpg", kind="kandel", ch="9", page=6, box=(80, 32, 502, 580)),
    dict(out="04-canal-sodio-estados-kandel.jpg", kind="kandel", ch="10", page=12, box=(58, 126, 564, 568)),
    dict(out="04-potencial-accion-kandel.jpg", kind="kandel", ch="10", page=8, box=(310, 458, 556, 632)),
    dict(out="04-saltatorio-kandel.jpg", kind="kandel", ch="9", page=18, box=(36, 74, 300, 508)),
    dict(out="04-canalopatias-purves.jpg", kind="purves", page="p0004", box=(110, 255, 1420, 630)),
    # Guía 05 · Kandel figs. 11-1, 11-8, 13-4 y 13-8; apuntes, tabla de transmisores
    dict(out="05-sinapsis-electrica-quimica-kandel.jpg", kind="kandel", ch="11", page=2, box=(118, 84, 490, 198)),
    dict(out="05-transmision-quimica-kandel.jpg", kind="kandel", ch="11", page=8, box=(40, 84, 540, 290)),
    dict(out="05-receptores-glutamato-kandel.jpg", kind="kandel", ch="13", page=5, box=(95, 305, 485, 595)),
    dict(out="05-nmda-kandel.jpg", kind="kandel", ch="13", page=10, box=(110, 438, 516, 612)),
    dict(out="05-neurotransmisores-apuntes.jpg", kind="apuntes", file="fig11.jpg"),
    # Guía 06 · cambio cerebral con la edad e integración de la neurona nueva
    dict(out="06-cambio-cerebral-apuntes.jpg", kind="apuntes", file="fig14.jpg"),
    dict(out="06-integracion-neurona-apuntes.jpg", kind="apuntes", file="fig56.jpg"),
    # Guía 07 · Kandel figs. 64-9, 63-4 y 63-1; priones desde la clase invertida
    dict(out="07-alzheimer-kandel.jpg", kind="kandelbig", page=1615, box=(56, 78, 550, 300)),
    dict(out="07-lewy-kandel.jpg", kind="kandelbig", page=1600, box=(80, 88, 492, 370)),
    dict(out="07-huntington-kandel.jpg", kind="kandelbig", page=1594, box=(56, 72, 298, 226)),
    dict(out="07-prion-conversion-clase.jpg", kind="slidecrop", page=70, box=(117, 0, 1316, 766)),
    dict(out="07-prion-cepas-clase.jpg", kind="slidecrop", page=71, box=(8, 172, 1432, 639)),
    dict(out="07-prion-codon129-clase.jpg", kind="slidecrop", page=73, box=(199, 9, 1242, 739)),
    dict(out="07-ecj-chile-clase.jpg", kind="slidecrop", page=76, box=(89, 60, 1355, 719), autocrop=True),
    # Guía 08 · dibujos de Cajal, dominio público
    dict(out="08-cajal-purkinje.jpg", kind="url",
         url="https://upload.wikimedia.org/wikipedia/commons/7/77/Cajal_-_a_purkinje_neuron_from_the_human_cerebellum.jpg"),
    dict(out="08-cajal-retina.jpg", kind="url",
         url="https://upload.wikimedia.org/wikipedia/commons/6/60/CajalMammalianRetina.tif"),
]


def render_page(path_or_doc, page: int, dpi: int) -> tuple[Image.Image, float]:
    doc = path_or_doc if hasattr(path_or_doc, "page_count") else pymupdf.open(str(path_or_doc))
    pdf_page = doc[page]
    pix = pdf_page.get_pixmap(dpi=dpi)
    image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    return image, dpi / 72


def crop_pdf(path: str, page: int, box: tuple, dpi: int = DPI) -> Image.Image:
    image, scale = render_page(path, page, dpi)
    return image.crop(tuple(round(v * scale) for v in box))


def crop_slide_native(spec: dict) -> Image.Image:
    doc = pymupdf.open(SLIDES)
    xref = doc[spec["page"]].get_images(full=True)[0][0]
    data = doc.extract_image(xref)
    return Image.open(io.BytesIO(data["image"])).convert("RGB")


def crop_url(spec: dict) -> Image.Image:
    req = urllib.request.Request(spec["url"], headers={"User-Agent": "neuro-2026-2/1.0"})
    with urllib.request.urlopen(req, timeout=60) as response:
        return Image.open(io.BytesIO(response.read())).convert("RGB")


def build(spec: dict) -> Image.Image:
    kind = spec["kind"]
    if kind == "kandel":
        return crop_pdf(str(KANDEL).format(spec["ch"]), spec["page"], spec["box"])
    if kind == "kandelbig":
        return crop_pdf(str(KANDEL_BIG), spec["page"], spec["box"])
    if kind == "slide":
        return crop_slide_native(spec)
    if kind == "slidecrop":
        image = crop_pdf(SLIDES, spec["page"], spec["box"], SLIDE_DPI)
        if spec.get("autocrop"):
            from PIL import ImageChops
            diff = ImageChops.difference(image, Image.new("RGB", image.size, "white"))
            box = diff.getbbox()
            pad = 10
            image = image.crop((max(box[0] - pad, 0), max(box[1] - pad, 0),
                                min(box[2] + pad, image.width), min(box[3] + pad, image.height)))
        return image
    if kind == "apuntes":
        image = Image.open(APUNTES / spec["file"]).convert("RGB")
        return image.crop(spec["box"]) if spec.get("box") else image
    if kind == "purves":
        image = Image.open(CERT / "paginas" / "purves-1---67-a-536" / f"{spec['page']}.jpg").convert("RGB")
        return ImageOps.autocontrast(image.crop(spec["box"]), cutoff=1)
    if kind == "url":
        return crop_url(spec)
    raise ValueError(f"tipo desconocido: {kind}")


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
        image = fit(build(spec))
        image.save(DEST / spec["out"], "JPEG", quality=QUALITY, optimize=True)
        size_kb = (DEST / spec["out"]).stat().st_size // 1024
        print(f"{spec['out']:<42} {image.width}x{image.height}  {size_kb} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
