"""Papers to find and read: game/data/papers.json becomes game/assets/papers/<id>.webp, one sheet each, with the same words the game shows beside it.
Fonts (art only, not shipped): Special Elite and Permanent Marker (Apache-2.0), Caveat and Courier Prime (OFL), Barlow (OFL); tools/setup_env.sh art fetches them.
  python3 art/papers.py [id ...] [--sheet out.png]"""
import json
import os
import random
import sys
import zlib

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "game", "assets", "papers")
FONTS = os.environ.get("PAPER_FONTS", "/opt/fonts")
W, H = 704, 992
INK, BLUE, RED = (34, 32, 34), (32, 48, 104), (158, 38, 30)
F = {"type": "special-elite/files/special-elite-latin-400-normal.woff2", "hand": "caveat/files/caveat-latin-700-normal.woff2", "mono": "courier-prime/files/courier-prime-latin-400-normal.woff2", "monob": "courier-prime/files/courier-prime-latin-700-normal.woff2", "marker": "permanent-marker/files/permanent-marker-latin-400-normal.woff2"}


def font(n, size):
    return ImageFont.truetype(os.path.join(HERE, "..", "game", "assets", "fonts", "BarlowCondensed-Bold.ttf") if n == "title" else os.path.join(FONTS, F[n]), size)


def cloud(rng, size, n=5):
    """Soft noise 0..1."""
    out = np.zeros((H, W), np.float32)
    for k in range(n):
        s = max(2, size >> k)
        g = rng.random((H // s + 3, W // s + 3)).astype(np.float32)
        out += np.asarray(Image.fromarray(g).resize((W, H), Image.BICUBIC)) * 0.5 ** k
    return (out - out.min()) / (out.max() - out.min())


def sheet(rng, tone):
    """Bare paper: fibres, yellowed patches, creases from folding."""
    a = np.ones((H, W, 3), np.float32) * np.array(tone, np.float32)
    a *= (0.93 + 0.09 * cloud(rng, 260))[..., None]
    a *= (0.985 + 0.03 * rng.random((H, W)))[..., None]
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    rim = np.minimum(np.minimum(x, W - x), np.minimum(y, H - y))
    a *= (1 - 0.20 * np.exp(-rim / 34) * (0.4 + 0.9 * cloud(rng, 90)))[..., None] ** np.array([0.7, 1.0, 1.5])
    for at, across in ((H / 3 + rng.normal() * 9, True), (2 * H / 3 + rng.normal() * 9, True), (W / 2 + rng.normal() * 9, False)):
        d = (y if across else x) - at - (x if across else y) * rng.normal() * 0.006
        a *= (1 - 0.10 * np.exp(-np.abs(d + 1.5) / 1.6) + 0.05 * np.exp(-np.abs(d - 2.5) / 2.2) + 0.018 * np.tanh(d / 30))[..., None]
    return a


def stain(a, rng):
    """Where somebody put a mug down."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy, r = W * rng.uniform(0.62, 0.9), H * rng.uniform(0.62, 0.9), rng.uniform(96, 120)
    d = np.hypot(x - cx, y - cy) + (cloud(rng, 60) - 0.5) * 9
    ring = np.exp(-((d - r) / 5.5) ** 2) * (0.35 + 0.8 * cloud(rng, 120)) + 0.16 * (d < r)
    a *= (1 - 0.42 * ring[..., None] * np.array([0.35, 0.62, 1.0], np.float32))


def wrap(text, f, width):
    out = []
    for line in text.split("\n"):
        cur = ""
        for w in line.split(" "):
            t = (cur + " " + w) if cur else w
            if cur and f.getlength(t) > width:
                out.append(cur)
                cur = w
            else:
                cur = t
        out.append(cur)
    return out


class Pen:
    """Writes into a layer that is multiplied onto the paper, so that fibres and creases stay visible through the ink."""

    def __init__(s, r):
        s.im, s.r = Image.new("RGB", (W, H), (255, 255, 255)), r
        s.d = ImageDraw.Draw(s.im)

    def text(s, x, y, t, f, c, shake=0.0, tilt=0.0):
        if not shake and not tilt:
            s.d.text((x, y), t, font=f, fill=c)
            return
        for ch in t:  # hands and old typewriters do not keep a straight line
            s.d.text((x + s.r.gauss(0, shake * 0.5), y + s.r.gauss(0, shake) + tilt * (x - 60)), ch, font=f, fill=tuple(min(255, max(0, int(v + s.r.gauss(0, 9)))) for v in c))
            x += f.getlength(ch)

    def turned(s, t, f, c, at, deg, box=False):
        b = f.getbbox(t)
        im = Image.new("L", (b[2] + 44, b[3] + 36), 0)
        d = ImageDraw.Draw(im)
        d.text((22, 14), t, font=f, fill=235)
        if box:
            d.rounded_rectangle((3, 3, im.size[0] - 4, im.size[1] - 4), 8, outline=235, width=6)
            n = np.random.default_rng(3).random((im.size[1] // 3 + 1, im.size[0] // 3 + 1)).astype(np.float32)
            im = ImageChops.multiply(im, Image.fromarray((np.clip(np.asarray(Image.fromarray(n).resize(im.size, Image.BICUBIC)) * 1.9, 0.15, 1) * 255).astype(np.uint8)))
        im = im.rotate(deg, expand=True, resample=Image.BICUBIC)
        s.im.paste(Image.new("RGB", im.size, c), (int(at[0]), int(at[1])), im)


def cat(p):
    """Bolts, drawn by somebody who loves him more than they can draw."""
    d, c = p.d, (40, 38, 40)
    d.ellipse((230, 430, 500, 640), fill=c)
    d.ellipse((170, 340, 330, 490), fill=c)
    d.polygon([(186, 380), (176, 300), (244, 350)], fill=c)
    d.polygon([(262, 348), (292, 322), (318, 384)], fill=c)  # the half ear
    d.line([(484, 590), (560, 560), (572, 470), (540, 430)], fill=c, width=26, joint="curve")
    d.ellipse((527, 417, 553, 443), fill=c)
    for x in (258, 330, 420, 462):
        d.rounded_rectangle((x, 590, x + 30, 676), 12, fill=c)
    for x in (214, 272):
        d.ellipse((x, 398, x + 24, 420), fill=(238, 214, 92))
        d.ellipse((x + 9, 399, x + 15, 419), fill=c)
    for y, k in ((440, -16), (450, 0), (460, 16)):
        d.line([(236, 448), (120, y + k)], fill=c, width=3)
        d.line([(262, 448), (376, y + k)], fill=(214, 204, 176), width=3)
    d.polygon([(243, 436), (259, 436), (251, 446)], fill=(190, 96, 90))


def build(doc):
    seed = zlib.crc32(doc["id"].encode())
    rng, r = np.random.default_rng(seed), random.Random(seed)
    st = doc["style"]
    a = sheet(rng, {"memo": (236, 231, 217), "log": (226, 224, 202), "hand": (238, 234, 222), "list": (224, 214, 186), "poster": (238, 220, 168)}[st])
    if doc.get("stain"):
        stain(a, rng)
    p = Pen(r)
    x, y, wide = 64, 70, W - 124
    if st == "memo":
        p.text(x, 52, doc.get("head", "COLDHARBOR PORT AUTHORITY"), font("title", 34), (58, 74, 84))
        p.d.line([(x, 100), (W - x, 100)], fill=(58, 74, 84), width=4)
        p.d.line([(x, 108), (W - x, 108)], fill=(58, 74, 84), width=1)
        body, size, gap, y, col = "mono", 29, 1.16, 146, INK
        p.text(x, y, doc["title"], font("monob", 34), INK, 0.3)
        y += 66
    elif st == "log":
        for k in range(200, H - 90, 47):
            p.d.line([(40, k), (W - 40, k)], fill=(176, 184, 176), width=2)
        p.d.rectangle((40, 40, W - 40, H - 60), outline=(96, 106, 104), width=3)
        p.d.line([(40, 128), (W - 40, 128)], fill=(96, 106, 104), width=3)
        p.text(60, 62, doc["title"], font("type", 42), INK, 0.6)
        body, size, gap, x, y, wide, col = "type", 30, 1.0, 58, 166, W - 112, INK
    elif st == "hand":
        for k in range(150, H - 30, 46):
            p.d.line([(0, k), (W, k)], fill=(168, 190, 214), width=2)
        p.d.line([(52, 0), (52, H)], fill=(222, 150, 146), width=2)
        p.text(70, 62, doc["title"], font("hand", 58), BLUE, 0.8, -0.006)
        body, size, gap, x, y, wide, col = "hand", 42, 1.0, 70, 150, W - 104, BLUE
    elif st == "list":
        p.text(x - 10, 62, doc["title"], font("type", 40 if len(doc["title"]) < 24 else 33), INK, 0.6)
        p.d.line([(x - 10, 122), (W - 54, 122)], fill=INK, width=3)
        body, size, gap, y, wide, col = "type", 32, 1.0, 158, W - 170, INK
    else:
        p.text(66, 40, doc["title"], font("marker", 84), RED, 1.2)
        if doc.get("art") == "cat":
            cat(p)
        body, size, gap, y, col = "marker", 34, 1.0, 704, INK
        x, wide = 52, W - 96
    while True:  # shrink until everything fits above the signature
        f = font(body, size)
        step = {"hand": 46, "log": 47}.get(st, size * 1.34) * gap
        rows = []
        for line in doc["text"].split("\n"):
            got = wrap(line, f, wide) if "   " not in line else [line]
            rows += [(t, k == 0) for k, t in enumerate(got)]
            if st == "list":
                rows.append(("", False))
        room = H - 118 - (36 * (1 + int(font("hand", 36).getlength(doc["scrawl"]) // 560)) + 20 if doc.get("scrawl") else 0)
        if (y + step * len(rows) * (1 if st != "list" else 0.86) < room and max(f.getlength(t) for t, _ in rows) <= wide + 8) or size < 22:
            break
        size -= 1
    boxes = st == "list" and "Move" not in doc["text"]
    for t, first in rows:
        if boxes and first and t:
            p.d.rectangle((x - 2, y + 6, x + 22, y + 30), outline=INK, width=3)
            if r.random() < 0.7:
                p.d.line([(x + 1, y + 16), (x + 9, y + 28), (x + 32, y - 2)], fill=BLUE, width=4)
        if t:
            base = y if st not in ("hand", "log") else y + step - f.getmetrics()[0] - (6 if st == "hand" else 16)
            if st == "log" and first and " " in t:  # times and days stand in their own column
                p.text(x, base, t, f, col, 0.5)
            else:
                p.text(x + (44 if boxes else 0), base, t, f, col, {"hand": 0.9, "memo": 0.25, "poster": 0.8}.get(st, 0.5), -0.004 if st == "hand" else 0.0)
        y += step if t or st != "list" else step * 0.45
    sign = "- " + doc["sign"]
    f = font("hand", 46)
    p.text(W - 60 - f.getlength(sign), H - 112, sign, f, BLUE if st != "poster" else INK, 0.8, 0.0)
    if doc.get("scrawl"):
        f = font("hand", 36)
        rows = wrap(doc["scrawl"], f, 560)
        for k, t in enumerate(rows):
            p.turned(t, f, RED, (34, H - 176 - 36 * (len(rows) - 1 - k)), 3)
    if doc.get("stamp"):
        p.turned(doc["stamp"], font("title", 92), (176, 34, 26), (330, 560), 13, True)
    ink = np.asarray(p.im.filter(ImageFilter.GaussianBlur(0.35)), np.float32) / 255
    a *= ink
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    if doc["n"][2] == 0:  # held up by tape or a pin
        d = ImageDraw.Draw(out, "RGBA")
        if r.random() < 0.6:
            for cx in (96, W - 96):
                d.polygon([(cx - 62, 0), (cx + 58, 0), (cx + 64, 34), (cx - 56, 38)], fill=(206, 186, 120, 150))
        else:
            d.ellipse((W / 2 - 17, 12, W / 2 + 21, 50), fill=(0, 0, 0, 90))
            d.ellipse((W / 2 - 18, 8, W / 2 + 18, 44), fill=(178, 40, 32, 255))
            d.ellipse((W / 2 - 9, 13, W / 2 + 3, 25), fill=(236, 150, 140, 255))
    return out


def main():
    docs = json.load(open(os.path.join(HERE, "..", "game", "data", "papers.json")))
    args = [a for a in sys.argv[1:] if not a.startswith("--") and not a.endswith(".png")]
    os.makedirs(OUT, exist_ok=True)
    ims = []
    for d in docs:
        if args and d["id"] not in args:
            continue
        im = build(d)
        im.save(os.path.join(OUT, d["id"] + ".webp"), quality=88, method=6)
        ims.append(im)
    print(len(ims), "papers,", sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT) if f.endswith(".webp")) // 1024, "KB")
    if "--sheet" in sys.argv:
        c = 6
        s = Image.new("RGB", (c * 352, (len(ims) + c - 1) // c * 496))
        for k, im in enumerate(ims):
            s.paste(im.resize((352, 496), Image.LANCZOS), (k % c * 352, k // c * 496))
        s.save(sys.argv[sys.argv.index("--sheet") + 1])


if __name__ == "__main__":
    main()
