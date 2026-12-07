#!/usr/bin/env python3
"""Converte a arte bruta gerada (fundo branco, estilo die-cut) em figurinha
WebP 512x512 com transparência real, dentro do limite de 100 KB do WhatsApp.

Método: flood-fill a partir das bordas sobre pixels quase-brancos remove o
fundo externo; a borda branca da própria figurinha é preservada porque o
contorno escuro + sombra suave param o preenchimento. Depois: recorte ao
conteúdo, centralização com margem, redimensionamento para 512x512 e
compressão WebP com qualidade adaptativa até caber em 100 KB.
"""
import io, os, sys
from collections import deque
from PIL import Image


def key_out_background(img, thresh=242):
    """Retorna imagem RGBA com o fundo branco conectado às bordas transparente."""
    img = img.convert("RGB")
    w, h = img.size
    px = img.load()
    seen = bytearray(w * h)
    q = deque()

    def is_bg(x, y):
        r, g, b = px[x, y]
        return r >= thresh and g >= thresh and b >= thresh

    for x in range(w):
        for y in (0, h - 1):
            if is_bg(x, y) and not seen[y * w + x]:
                seen[y * w + x] = 1
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg(x, y) and not seen[y * w + x]:
                seen[y * w + x] = 1
                q.append((x, y))
    while q:
        x, y = q.popleft()
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and not seen[ny * w + nx] and is_bg(nx, ny):
                seen[ny * w + nx] = 1
                q.append((nx, ny))
    alpha = Image.new("L", (w, h), 255)
    ap = alpha.load()
    for y in range(h):
        base = y * w
        for x in range(w):
            if seen[base + x]:
                ap[x, y] = 0
    out = img.convert("RGBA")
    out.putalpha(alpha)
    return out


def to_sticker(src_path, dst_path, size=512, margin=14, max_bytes=100 * 1024):
    img = Image.open(src_path)
    rgba = key_out_background(img)
    bbox = rgba.getbbox()
    if bbox:
        rgba = rgba.crop(bbox)
    # centraliza num quadrado com margem
    side = max(rgba.size) + 2 * margin
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(rgba, ((side - rgba.size[0]) // 2, (side - rgba.size[1]) // 2), rgba)
    canvas = canvas.resize((size, size), Image.LANCZOS)
    quality = 92
    while True:
        buf = io.BytesIO()
        canvas.save(buf, "WEBP", quality=quality, method=6)
        data = buf.getvalue()
        if len(data) <= max_bytes or quality <= 40:
            break
        quality -= 8
    with open(dst_path, "wb") as f:
        f.write(data)
    return len(data), quality


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    n, q = to_sticker(src, dst)
    print(f"{dst}: {n} bytes (q={q})")
