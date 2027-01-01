"""Launcher icons: the evening star over the horizon. Run with any Python that has numpy and Pillow: python3 art/brand.py"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "game", "ui")
COPPER, BONE = np.array([224, 122, 63.0]), np.array([255, 226, 198.0])
STAR = [(0, -1.25), (.15, -.22), (.74, 0), (.15, .22), (0, .85), (-.15, .22), (-.74, 0), (-.15, -.22)]
N = 1024


def mask(draw):
    im = Image.new("L", (N * 2, N * 2))
    draw(ImageDraw.Draw(im))
    return np.asarray(im.resize((N, N), Image.LANCZOS), np.float32) / 255


def star(k, cy=.40):
    return mask(lambda d: d.polygon([((.5 + x * k) * 2 * N, (cy + y * k) * 2 * N) for x, y in STAR], fill=255))


def blur(m, r):
    return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255


y, x = np.mgrid[0:N, 0:N] / N
LINE = .635


def sky():
    """Dusk over dark water."""
    up = np.clip((LINE - y) / LINE, 0, 1)
    glow = np.exp(-up * 4.2) * np.exp(-((x - .5) / .42) ** 2)
    im = np.array([13, 18, 24.0]) + (1 - up[..., None]) * np.array([10, 15, 20.0]) + glow[..., None] * COPPER * .42
    sea = np.array([9, 13, 17.0]) + np.exp(-((x - .5) / .07) ** 2)[..., None] * (np.sin(y * 260) * .5 + .5)[..., None] * COPPER * .30 * np.exp(-(y - LINE) * 7)[..., None]
    return np.where(y[..., None] < LINE, im, sea)


def front(k):
    """Star and horizon with their glow, as colour and coverage."""
    s = star(k)
    ends = np.clip((k * 1.45 - np.abs(x - .5)) / .05, 0, 1)
    line = np.clip(1 - np.abs(y - LINE) / .0065, 0, 1) * ends
    halo = np.clip(blur(s, 60) * 1.1 + blur(s, 18) * .5, 0, 1)
    col = COPPER * (1 - s[..., None] * .55) + BONE * s[..., None] * .55
    return col, np.clip(np.maximum(s, np.maximum(line, halo * .55)), 0, 1)


def save(name, rgb, size, a=None):
    im = np.clip(rgb if a is None else np.dstack([rgb, a * 255]), 0, 255).astype(np.uint8)
    Image.fromarray(im).resize((size, size), Image.LANCZOS).save(f"{OUT}/{name}.png", optimize=True)


os.makedirs(OUT + "/launcher", exist_ok=True)
bg = sky()
c, a = front(.27)
full = bg * (1 - a[..., None]) + c * a[..., None]
save("icon", full, 256)
r = .22
q = np.hypot(np.maximum(np.abs(x - .5) - (.5 - r), 0), np.maximum(np.abs(y - .5) - (.5 - r), 0))
save("launcher/legacy", full, 192, np.clip((r - q) * N / 2, 0, 1))
save("launcher/back", bg, 432)
c, a = front(.19)  # adaptive icons are cropped to their middle two thirds
save("launcher/front", c, 432, a)
line = np.clip(1 - np.abs(y - LINE) / .009, 0, 1) * (np.abs(x - .5) < .24)
save("launcher/mono", np.full((N, N, 3), 255.0), 432, np.maximum(star(.19), line))
