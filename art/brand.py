"""The logo and the launcher icons: steel letters cut by one hot slash.  /opt/bpy/bin/python art/brand.py (needs scipy and Pillow)"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import distance_transform_edt, gaussian_filter, shift

UI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "game", "ui")
FONT = os.path.join(UI, "..", "assets", "fonts", "BarlowCondensed-Bold.ttf")
SLANT = 0.16


def line(word, height, fat, width=None):
    """One word as coverage: fattened, leaning forward, optionally stretched to a width."""
    f = ImageFont.truetype(FONT, int(height / .7))
    gap, adv = fat * 2 + height * .035, [f.getlength(c) for c in word]
    im = Image.new("L", (int(sum(adv) + gap * len(word) + height), int(height * 1.5)))
    d, x = ImageDraw.Draw(im), height * .3
    for c, a in zip(word, adv):
        d.text((x, height * 1.25), c, fill=255, font=f, anchor="ls", stroke_width=int(fat), stroke_fill=255)
        x += a + gap
    im = im.transform(im.size, Image.AFFINE, (1, SLANT, -SLANT * height * 1.25, 0, 1, 0), Image.BICUBIC)
    im = im.crop(im.getbbox())
    return im.resize((int(width or im.width), int(height)), Image.LANCZOS)


def canvas(w, h, parts):
    im = Image.new("L", (int(w), int(h)))
    for p, x, y in parts:
        im.paste(p, (int(x), int(y)), p)
    return np.asarray(im, np.float32) / 255


def forge(m, at, angle, unit, sparks=26, seed=4):
    """Cuts a mask through a point (fractions of the picture) and turns it into steel. unit: height of a letter. Returns colour, coverage, plain mask."""
    rng = np.random.default_rng(seed)
    h, w = m.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx, dy = np.cos(angle), -np.sin(angle)
    along = (xx - at[0] * w) * dx + (yy - at[1] * h) * dy
    knots = np.arange(-3 * w, 3 * w, unit * .11)
    d = (xx - at[0] * w) * dy - (yy - at[1] * h) * dx + np.interp(along, knots, rng.normal(0, unit * .010, len(knots)))  # above the cut: positive
    slip, gap = unit * .055, unit * .034
    up = shift(m, (dy * slip, dx * slip), order=1) * np.clip(d - gap, 0, 1)
    low = shift(m, (-dy * slip, -dx * slip), order=1) * np.clip(-d - gap, 0, 1)
    s = np.clip(up + low, 0, 1)
    b = unit * .045  # bevel
    e = gaussian_filter(np.minimum(distance_transform_edt(s > .5), b), unit * .006)
    gy, gx = np.gradient(e)
    lit = np.clip(gx * .45 + gy * .8, -1, 1)
    brushed = gaussian_filter(rng.normal(0, 1, (h, w)), (unit * .002, unit * .10))
    worn = gaussian_filter(rng.normal(0, 1, (h, w)), unit * .05)
    v = .60 + .30 * (1 - yy / h) + lit * .30 + brushed / brushed.std() * .022 + worn / worn.std() * .020
    steel = np.clip(v, .12, 1.0)[..., None] * np.array([232, 232, 226.0])
    far = np.abs(d) - gap
    heat = np.exp(-np.maximum(far, 0) / (unit * .060))[..., None]
    white = np.exp(-np.maximum(far, 0) / (unit * .016))[..., None]
    hot = np.array([232, 70, 10.0]) * (1 - white) + np.array([255, 226, 160.0]) * white
    col = steel * (1 - heat) + hot * heat
    sp = Image.new("L", (w, h))
    dr = ImageDraw.Draw(sp)
    ends = along[s > .5][np.abs(d[s > .5]) < gap * 2]
    for _ in range(sparks):
        t = ends.max() - abs(rng.normal(0, unit * .45)) + unit * .05
        a = angle + rng.normal(.25, .32)
        r0, ln = rng.uniform(.02, .26) * unit, rng.uniform(.03, .14) * unit
        x0, y0 = at[0] * w + dx * t + np.cos(a) * r0, at[1] * h + dy * t - np.sin(a) * r0
        dr.line((x0, y0, x0 + np.cos(a) * ln, y0 - np.sin(a) * ln), fill=int(rng.uniform(130, 255)), width=max(1, int(unit * rng.uniform(.006, .014))))
    sp = np.asarray(sp, np.float32) / 255
    sp = np.maximum(sp, gaussian_filter(sp, unit * .012))
    edge = s * heat[..., 0]
    glow = np.clip(gaussian_filter(edge, unit * .05) * .75 + gaussian_filter(edge, unit * .16) * .6 + gaussian_filter(sp, unit * .03) * .5, 0, 1) * .75
    a = s + (1 - s) * np.maximum(glow, sp)
    out = np.array([238, 84, 16.0]) * (1 - sp[..., None]) + np.array([255, 205, 130.0]) * sp[..., None]
    return col * s[..., None] + out * (1 - s[..., None]), np.clip(a, 0, 1), s


def save(path, rgb, a=None, size=None, **kw):
    im = Image.fromarray(np.clip(rgb if a is None else np.dstack([rgb, a * 255]), 0, 255).astype(np.uint8))
    im.resize(size, Image.LANCZOS).save(f"{UI}/{path}", **kw) if size else im.save(f"{UI}/{path}", **kw)


def words():
    os.makedirs(UI + "/brand", exist_ok=True)
    u = 300
    low = line("VESPER", u, u * .035)
    top = line("IRON", u * 1.18, u * .045, low.width * .955)
    pad = int(u * .42)
    w, h = low.width + pad * 2, int(u * 2.30) + pad * 2
    m = canvas(w, h, [(top, pad + low.width * .045, pad), (low, pad, pad + u * 1.30)])
    c, a, _ = forge(m, (.5, .50), np.radians(24), u * 1.05, 44)
    save("brand/stacked.webp", c, a, (w * 3 // 5, h * 3 // 5), quality=92)
    i, v = line("IRON", u, u * .035), line("VESPER", u, u * .035)
    w, h = i.width + v.width + int(u * .34) + pad * 2, u + pad * 2
    m = canvas(w, h, [(i, pad, pad), (v, pad + i.width + u * .34, pad)])
    c, a, _ = forge(m, (.5, .53), np.radians(6.5), u)
    save("brand/line.webp", c, a, (w // 2, h // 2), quality=92)


def icon(n, k):
    """IV, k of the width of a square picture."""
    im = Image.new("L", (n, n))
    d = ImageDraw.Draw(im)
    p = lambda q: [((.5 + (x - .5 + (.5 - y) * SLANT) * k) * n, (.5 + (y - .5) * k) * n) for x, y in q]
    d.polygon(p([(.02, .10), (.24, .10), (.24, .90), (.02, .90)]), fill=255)
    d.polygon(p([(.30, .10), (.53, .10), (.64, .58), (.75, .10), (.98, .10), (.77, .90), (.51, .90)]), fill=255)
    return forge(np.asarray(im, np.float32) / 255, (.5, .56), np.radians(24), n * k * .8, 22, 9)


def icons():
    n = 1024
    y, x = np.mgrid[0:n, 0:n] / n
    r = np.hypot(x - .5, y - .55)
    bg = np.array([11, 15, 19.0]) + np.exp(-(r / .42) ** 2)[..., None] * np.array([30, 36, 42.0]) + np.exp(-((y - .5 + (x - .5) * .45) / .16) ** 2 - ((x - .55) / .4) ** 2)[..., None] * np.array([70, 24, 6.0])
    c, a, _ = icon(n, .72)
    full = bg * (1 - a[..., None]) + c * a[..., None]
    save("icon.png", full, None, (256, 256), optimize=True)
    q = np.hypot(np.maximum(np.abs(x - .5) - .28, 0), np.maximum(np.abs(y - .5) - .28, 0))
    save("launcher/legacy.png", full, np.clip((.22 - q) * n / 2, 0, 1), (192, 192), optimize=True)
    save("launcher/back.png", bg, None, (432, 432), optimize=True)
    c, a, s = icon(n, .50)  # adaptive icons are cropped to their middle two thirds
    save("launcher/front.png", c, a, (432, 432), optimize=True)
    save("launcher/mono.png", np.full((n, n, 3), 255.0), s, (432, 432), optimize=True)


if __name__ == "__main__":
    words()
    icons()
