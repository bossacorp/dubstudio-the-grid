#!/usr/bin/env python3
"""
sergentil_botones.py — arte de los botones (estilo "Ser Gentil") a partir de las capas de escena.

  pip install pillow numpy
  python3 tools/sergentil_botones.py <carpeta con las capas> [--px 360] [--hoja hoja.jpg]

<carpeta> es donde descomprimiste el zip: se busca cada canción por su id
(01_densidad, 02_mi_raiz…) y dentro sus PNG de capas/escena (con o sin esas subcarpetas).
El mapa de qué va en cada botón es web/public/sergentil/botones.json.

Sale web/public/sergentil/<id>/<columna>-<celda>.webp (9 por canción, ~20–40 KB cada uno):
  verde/amarilla con capa → el personaje recortado, con su entorno detrás oscurecido y borroso
  amarilla sin capa       → el arte completo
  roja                    → el arte completo con el viaje que gana: caleidoscopio, ondas, túnel
Los PNG originales (2048², ~5 MB) no se suben: solo estos webp.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "web" / "public" / "sergentil"
TRABAJO = 1024  # las capas se bajan a este tamaño antes de recortar


def buscar_capas(base: Path, cid: str) -> dict:
    """{nombre_sin_ext: Path} de las capas de escena de una canción."""
    candidatos = [d for d in base.rglob("*") if d.is_dir() and d.name == cid]
    if base.name == cid:
        candidatos.insert(0, base)
    for d in candidatos:
        esc = d / "capas" / "escena"
        carpeta = esc if esc.is_dir() else d
        pngs = {p.stem: p for p in sorted(carpeta.glob("*.png"))}
        if pngs:
            return pngs
    return {}


def cargar(path: Path) -> Image.Image:
    im = Image.open(path).convert("RGBA")
    if im.width != TRABAJO:
        im = im.resize((TRABAJO, TRABAJO), Image.LANCZOS)
    return im


def caja_cuadrada(alfa: np.ndarray, margen=0.14, minimo=0.22):
    """Cuadro que contiene lo opaco de la capa, con margen; en fracciones de la imagen."""
    ys, xs = np.nonzero(alfa > 16)
    n = alfa.shape[0]
    if len(xs) == 0:
        return (0, 0, n, n)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    lado = max(x1 - x0, y1 - y0) * (1 + 2 * margen)
    lado = int(min(n, max(lado, minimo * n)))
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    left = int(min(max(cx - lado / 2, 0), n - lado))
    top = int(min(max(cy - lado / 2, 0), n - lado))
    return (left, top, left + lado, top + lado)


def personaje(capa: Image.Image, completo: Image.Image, px: int) -> Image.Image:
    caja = caja_cuadrada(np.asarray(capa)[:, :, 3])
    fondo = completo.crop(caja).convert("RGB").filter(ImageFilter.GaussianBlur(6))
    fondo = ImageEnhance.Brightness(fondo).enhance(0.55)
    fig = capa.crop(caja)
    # sombra suave para separar la figura del fondo
    sombra = Image.new("RGBA", fig.size, (0, 0, 0, 0))
    sombra.putalpha(fig.getchannel("A").filter(ImageFilter.GaussianBlur(8)).point(lambda a: a * 0.7))
    fondo = fondo.convert("RGBA")
    fondo.alpha_composite(sombra)
    fondo.alpha_composite(fig)
    return fondo.convert("RGB").resize((px, px), Image.LANCZOS)


def caleido(img: np.ndarray, gajos=6) -> np.ndarray:
    n = img.shape[0]
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    dx, dy = xx - n / 2, yy - n / 2
    r = np.hypot(dx, dy)
    a = np.arctan2(dy, dx)
    gajo = 2 * math.pi / gajos
    a = np.abs(((a + gajo / 2) % gajo) - gajo / 2)
    sx = np.clip(n / 2 + r * 0.9 * np.cos(a), 0, n - 1).astype(int)
    sy = np.clip(n / 2 + r * 0.9 * np.sin(a), 0, n - 1).astype(int)
    return img[sy, sx]


def ondas(img: np.ndarray, amp=0.035, frec=3.0) -> np.ndarray:
    n = img.shape[0]
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    sx = xx + amp * n * np.sin(2 * math.pi * frec * yy / n)
    sy = yy + amp * n * np.sin(2 * math.pi * frec * xx / n + 1.3)
    return img[np.clip(sy, 0, n - 1).astype(int), np.clip(sx, 0, n - 1).astype(int)]


def tunel(im: Image.Image, pasos=7) -> Image.Image:
    base = im.convert("RGB")
    out = base.copy()
    n = base.width
    for i in range(1, pasos + 1):
        k = 0.78 ** i
        lado = max(8, int(n * k))
        capa = base.rotate(i * 11, resample=Image.BICUBIC).resize((lado, lado), Image.LANCZOS)
        mascara = Image.new("L", (lado, lado), 0)
        ImageDraw.Draw(mascara).ellipse((0, 0, lado - 1, lado - 1), fill=255)
        mascara = mascara.filter(ImageFilter.GaussianBlur(lado * 0.04))
        out.paste(ImageEnhance.Brightness(capa).enhance(1 + 0.06 * i), ((n - lado) // 2, (n - lado) // 2), mascara)
    return out


def viaje(efecto: str, completo: Image.Image, px: int) -> Image.Image:
    im = completo.convert("RGB").resize((px * 2, px * 2), Image.LANCZOS)
    if efecto == "caleido":
        im = Image.fromarray(caleido(np.asarray(im)))
    elif efecto == "ondas":
        im = Image.fromarray(ondas(np.asarray(im)))
    elif efecto == "tunel":
        im = tunel(im)
    return im.resize((px, px), Image.LANCZOS)


def guardar(im: Image.Image, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, "WEBP", quality=78, method=6)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("capas", type=Path, help="carpeta donde descomprimiste las capas de escena")
    ap.add_argument("--px", type=int, default=360, help="lado de cada botón en px (default 360)")
    ap.add_argument("--hoja", type=Path, help="además, guarda una hoja de contacto (jpg) para revisar")
    args = ap.parse_args()

    mapa = json.loads((OUT / "botones.json").read_text())
    hoja = []
    faltan = []
    for s in mapa["canciones"]:
        capas = buscar_capas(args.capas, s["id"])
        if not capas:
            faltan.append(f"{s['id']}: no encontré sus PNG")
            continue
        imgs = {k: cargar(p) for k, p in capas.items()}
        completo = Image.new("RGBA", (TRABAJO, TRABAJO), (0, 0, 0, 255))
        for k in sorted(imgs):
            completo.alpha_composite(imgs[k])
        fila = []
        for col in ("visual", "fx"):
            for i, celda in enumerate(s[col], 1):
                capa = celda["capa"]
                if capa is None:
                    im = completo.convert("RGB").resize((args.px, args.px), Image.LANCZOS)
                elif capa not in imgs:
                    faltan.append(f"{s['id']}: falta la capa {capa}.png")
                    continue
                elif capa.startswith("00_"):  # el fondo: el centro, sin recorte por alfa
                    c = TRABAJO // 5
                    im = imgs[capa].crop((c, c, TRABAJO - c, TRABAJO - c)).convert("RGB").resize(
                        (args.px, args.px), Image.LANCZOS)
                else:
                    im = personaje(imgs[capa], completo, args.px)
                guardar(im, OUT / s["id"] / f"{col}-{i}.webp")
                fila.append(im)
        for i, efecto in enumerate(mapa["viajes"]["efecto"], 1):
            im = viaje(efecto, completo, args.px)
            guardar(im, OUT / s["id"] / f"vote-{i}.webp")
            fila.append(im)
        hoja.append(fila)
        peso = sum(p.stat().st_size for p in (OUT / s["id"]).glob("*.webp"))
        print(f"ok  {s['id']}: {len(fila)} botones · {peso // 1024} KB")

    if args.hoja and hoja:
        t = args.px // 2
        sheet = Image.new("RGB", (t * 9, t * len(hoja)), (20, 20, 20))
        for r, fila in enumerate(hoja):
            for c, im in enumerate(fila):
                sheet.paste(im.resize((t, t)), (c * t, r * t))
        sheet.save(args.hoja, quality=85)
        print("hoja de contacto:", args.hoja)
    for f in faltan:
        print("AVISO:", f, file=sys.stderr)
    return 1 if faltan else 0


if __name__ == "__main__":
    sys.exit(main())
