#!/usr/bin/env python3
"""Verificação de especificação: toda figurinha publicada deve ser WebP
512x512 com transparência e até 100 KB; todo .zip de pacote deve conter
as figurinhas numeradas + tray.png 96x96 + pacote.json."""
import io, json, os, sys, zipfile
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from data_packs import PACKS

fail = []
count = 0
for p in PACKS:
    for sslug, alt, cap in p["stickers"]:
        path = os.path.join(ROOT, "figurinhas", p["slug"], sslug + ".webp")
        count += 1
        if not os.path.exists(path):
            fail.append(f"faltando: {path}")
            continue
        size = os.path.getsize(path)
        im = Image.open(path)
        if im.format != "WEBP":
            fail.append(f"{path}: formato {im.format} != WEBP")
        if im.size != (512, 512):
            fail.append(f"{path}: tamanho {im.size} != (512, 512)")
        if size > 100 * 1024:
            fail.append(f"{path}: {size} bytes > 100 KB")
        a = im.convert("RGBA").getchannel("A")
        lo, hi = a.getextrema()
        if lo != 0:
            fail.append(f"{path}: sem transparência (alpha mín {lo})")
    zpath = os.path.join(ROOT, "downloads", p["slug"] + ".zip")
    if not os.path.exists(zpath):
        fail.append(f"faltando zip: {zpath}")
        continue
    with zipfile.ZipFile(zpath) as z:
        names = z.namelist()
        expect = [f"{i:02d}.webp" for i in range(1, len(p["stickers"]) + 1)] + ["tray.png", "pacote.json"]
        if names != expect:
            fail.append(f"{zpath}: conteúdo {names} != esperado {expect}")
        tray = Image.open(io.BytesIO(z.read("tray.png")))
        if tray.size != (96, 96) or tray.format != "PNG":
            fail.append(f"{zpath}: tray {tray.format} {tray.size} != PNG (96, 96)")
        meta = json.loads(z.read("pacote.json"))
        if meta.get("figurinhas") != len(p["stickers"]):
            fail.append(f"{zpath}: pacote.json com contagem errada")
        for n in expect[:-2]:
            data = z.read(n)
            if len(data) > 100 * 1024:
                fail.append(f"{zpath}:{n} passa de 100 KB")

if fail:
    print("FALHAS:")
    for f in fail:
        print(" -", f)
    sys.exit(1)
print(f"spec_check OK: {count} figurinhas, {len(PACKS)} pacotes — tudo WebP 512×512 ≤100 KB com transparência")
