"""Explosions, dust, flames, steam, muzzle fire, blood and damage marks.
The moving ones are filmed from a small 3D fluid simulation (advection, buoyancy, swirl, pressure), not painted.
Run: /opt/bpy/bin/python art/vfx.py [boom dust jet flame steam muzzle blood marks scorch pack]     seconds to two minutes each, several can run at the same time
  -> art/out/fx/<name>.webp; pack stacks them into game/assets/fx/books.webp. marks, scorch and the stains of blood go to game/assets/fx directly.
Sheets of 8 x 8 pictures, read row by row: red = light from above that reaches the smoke, green = heat, blue = glow of the fire inside the smoke, alpha = opacity.
muzzle: 8 x 4, left half from the side (barrel points right), right half from the front."""
import os
import sys

import numpy as np
from PIL import Image
from scipy import fft, ndimage as ndi

from fx import GAME, noise, smooth01

F4 = np.float32
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "fx")
os.makedirs(OUT, exist_ok=True)


class Fluid:
    """x sideways, y into the picture, z up. Speeds in cells per picture."""

    def __init__(s, n, seed):
        s.n, s.rng = n, np.random.default_rng(seed)
        s.u = np.zeros((3, *n), F4)
        s.t, s.d = np.zeros(n, F4), np.zeros(n, F4)
        s.at = np.indices(n, dtype=F4)
        k = [fft.fftfreq(n[0])[:, None, None], fft.fftfreq(n[1])[None, :, None], fft.rfftfreq(n[2])[None, None]]
        s.k = [q.astype(F4) for q in k]
        s.k2 = sum(q * q for q in s.k)
        s.k2[0, 0, 0] = 1

    def noise(s, size):
        g = s.rng.standard_normal([max(3, c // size + 2) for c in s.n]).astype(F4)
        z = ndi.zoom(g, [c / q for c, q in zip(s.n, g.shape)], order=3)[:s.n[0], :s.n[1], :s.n[2]]
        return z / z.std()

    def ball(s, c, r):
        d = np.sqrt(sum((s.at[i] - c[i]) ** 2 for i in range(3)))
        return np.clip((r - d) / 2.5 + 0.5, 0, 1)

    def step(s, swirl=0.3, drag=1.0, extra=None):
        # pressure: take out everything that would squeeze or stretch
        U = [fft.rfftn(q) for q in s.u]
        div = sum(k * q for k, q in zip(s.k, U)) / s.k2
        for i in range(3):
            s.u[i] = fft.irfftn(U[i] - s.k[i] * div, s.n)
        # swirl: give back the small eddies the coarse grid swallows
        d = lambda q, a: (np.roll(q, -1, a) - np.roll(q, 1, a)) * 0.5
        w = [d(s.u[2], 1) - d(s.u[1], 2), d(s.u[0], 2) - d(s.u[2], 0), d(s.u[1], 0) - d(s.u[0], 1)]
        m = np.sqrt(sum(q * q for q in w))
        g = [d(m, a) for a in range(3)]
        l = np.sqrt(sum(q * q for q in g)) + 1e-4
        g = [q / l for q in g]
        for i in range(3):
            a, b = (i + 1) % 3, (i + 2) % 3
            s.u[i] += swirl * (g[a] * w[b] - g[b] * w[a])
        v = s.u if extra is None else s.u + extra
        back = s.at - v
        pull = lambda q: ndi.map_coordinates(q, back, order=1, mode="constant", prefilter=False)
        ahead = s.at + v
        for name in ("t", "d"):  # twice, so that edges stay crisp
            q = getattr(s, name)
            a = pull(q)
            a2 = a + 0.5 * (q - ndi.map_coordinates(a, ahead, order=1, mode="constant", prefilter=False))
            setattr(s, name, np.clip(a2, 0, np.maximum(a * 1.35, a + 0.03)))
        s.u = np.stack([pull(q) for q in s.u]) * drag

    def shot(s, thick, axis=1, flip=False):
        """One picture: light falls from above and a little from the left, the eye looks along an axis."""
        a = s.d * thick
        top = np.exp(-np.cumsum(a[:, :, ::-1], 2)[:, :, ::-1] * 0.55)
        side = np.exp(-np.cumsum(a, 0) * 0.45)
        lit = 0.14 + 0.62 * top + 0.24 * side
        heat = np.clip(s.t, 0, 1.3)
        fire = heat ** 2.2
        glow = ndi.gaussian_filter(fire, 5)
        if flip:
            a, lit, fire, glow = (np.flip(q, axis) for q in (a, lit, fire, glow))
        left = np.exp(-np.cumsum(a, axis))
        seen = np.concatenate([np.ones_like(np.take(left, [0], axis)), np.take(left, range(left.shape[axis] - 1), axis)], axis)
        part = seen * (1 - np.exp(-a))
        op = 1 - left.take(-1, axis)
        shade = (part * lit).sum(axis) / np.maximum(op, 1e-3)
        inner = (part * glow).sum(axis) / np.maximum(op, 1e-3)
        flame = 1 - np.exp(-(seen * fire).sum(axis) * 0.16)
        return np.stack([shade, flame, np.clip(inner * 2.2, 0, 1), op], -1).transpose(1, 0, 2)[::-1]


def crop(shots, floor=None):
    """Cut all pictures alike to the smallest square that holds everything. floor: this row stays at the bottom edge."""
    seen = np.max([np.maximum(p[..., 3], p[..., 1]) for p in shots], 0) > 0.03
    ys, xs = np.where(seen)
    h, w = seen.shape
    x = w // 2 if floor is not None else (xs.min() + xs.max() + 1) // 2
    half = int(max(x - xs.min(), xs.max() + 1 - x)) + 2
    if floor is None:
        y = (ys.min() + ys.max() + 1) // 2
        half = max(half, int(max(y - ys.min(), ys.max() + 1 - y)) + 2)
    else:
        half = max(half, (floor - ys.min()) // 2 + 2)
        y = floor - half
    n = half * 2
    out = []
    for p in shots:
        big = np.zeros((h + 2 * n, w + 2 * n, 4), F4)
        big[n:n + h, n:n + w] = p
        out.append(big[n + y - half:n + y + half, n + x - half:n + x + half])
    return out


def sheet(name, shots, cols=8, px=128, q=90):
    rows = -(-len(shots) // cols)
    out = np.zeros((rows * px, cols * px, 4), F4)
    yy, xx = np.mgrid[0:px, 0:px] / (px - 1) * 2 - 1
    rim = np.clip((1 - np.maximum(abs(xx), abs(yy))) * 9, 0, 1)  # nothing may touch the border of its picture
    for i, p in enumerate(shots):
        h, w = p.shape[:2]
        n = max(h, w)
        big = np.zeros((n, n, 4), F4)
        big[(n - h) // 2:(n - h) // 2 + h, (n - w) // 2:(n - w) // 2 + w] = p
        z = np.stack([ndi.zoom(big[..., c], px / n, order=1)[:px, :px] for c in range(4)], -1)
        z[..., 1:] *= rim[..., None]
        out[i // cols * px:i // cols * px + px, i % cols * px:i % cols * px + px] = z
    holes = out[..., 3] < 0.02  # colour under empty places, so that filtering finds no dark seams
    out[..., 0] = np.where(holes, 0.6, out[..., 0])
    path = f"{OUT}/{name}.webp"
    Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(path, quality=q, method=4, exact=True)
    print(f"  {name:8} {cols}x{rows}  {os.path.getsize(path) // 1024} KB", flush=True)


def boom():
    f = Fluid((104, 88, 104), 4)
    c = np.array((52, 44, 30))
    f.t = f.ball(c, 9) * 1.3
    for _ in range(64):  # torn lumps of burning gas, most of them upward
        v = f.rng.standard_normal(3)
        v[2] = abs(v[2]) * 1.15 - 0.25
        v /= np.linalg.norm(v)
        b = f.ball(c + v * f.rng.uniform(6, 13), f.rng.uniform(2.4, 5.6))
        f.t = np.maximum(f.t, b * f.rng.uniform(0.9, 1.35))
        f.u += b * v[:, None, None, None].astype(F4) * f.rng.uniform(3, 12)
    f.d = f.t * 0.2
    r = np.sqrt(sum((f.at[i] - c[i]) ** 2 for i in range(3))) + 1
    shots = []
    for k in range(64):
        R = 11 + k * 3.0  # the blast itself: everything moves outward
        out = 2.6 * np.exp(-k / 2.2) * np.where(r < R, r / R, (R / r) ** 2)
        f.u[2] += 0.17 * f.t + 0.014 * f.d
        f.u += np.stack([f.noise(8) for _ in range(3)]) * 0.34 * np.clip(f.t * 2.5 + f.d * 0.3, 0, 1) * np.exp(-k / 30)
        f.step(0.46, 0.94, np.stack([(f.at[i] - c[i]) / r * out for i in range(3)]) if k < 10 else None)
        cool = np.clip(f.t * (0.965 if k < 12 else 0.90) - 0.008, 0, 2)
        f.d += (f.t - cool) * 0.95
        f.t = cool
        f.d *= 0.992 if k < 26 else 0.962
        shots.append(f.shot(0.20))
    sheet("boom", crop(shots))


def dust():
    f = Fluid((104, 88, 104), 7)
    c = (52, 44, 50)
    f.d = f.ball(c, 12)
    for _ in range(46):
        v = f.rng.standard_normal(3)
        v /= np.linalg.norm(v)
        b = f.ball(np.array(c) + v * f.rng.uniform(7, 13), f.rng.uniform(2.5, 5.5))
        f.d = np.maximum(f.d, b)
        f.u += b * v[:, None, None, None].astype(F4) * f.rng.uniform(3, 9)
    f.d *= np.clip(0.8 + 0.4 * f.noise(6), 0.1, 1.6)
    shots = []
    for k in range(64):
        f.u += np.stack([f.noise(9) for _ in range(3)]) * 0.16 * np.exp(-k / 26)
        f.u[2] += 0.006 * f.d
        f.step(0.34, 0.95)
        f.d *= 0.988 if k < 30 else 0.955
        shots.append(f.shot(0.15))
    sheet("dust", crop(shots))


def jet():
    """What a bullet knocks out of a wall, standing on the bottom edge: fingers of grit, slowed by the air, that turn into haze.
    Counted from flying grains instead of a fluid, which rounds everything into mushrooms."""
    px, n = 256, 9000
    rng = np.random.default_rng(12)
    fingers = 17
    lean = np.clip(rng.normal(0, 0.44, fingers), -1.25, 1.25)
    force = rng.uniform(0.45, 1.0, fingers) * np.cos(lean * 0.8)
    f = rng.integers(0, fingers, n)
    loose = rng.random(n) < 0.35
    a = np.where(loose, np.clip(rng.normal(0, 0.55, n), -1.45, 1.45), lean[f] + rng.normal(0, 0.055, n))
    v = np.where(loose, rng.uniform(0.05, 0.65, n), force[f] * rng.uniform(0.15, 1.0, n) ** 0.7)
    drag = rng.uniform(2.6, 5.0, n)
    grain = rng.random(n) < 0.16
    drift = rng.normal(0, 1, (n, 2)) * 0.05
    size = rng.choice([1.4, 2.6, 4.6, 8.0], n, p=[0.30, 0.30, 0.25, 0.15])
    rough = noise(px, 1.3, 33)
    shots = []
    for k in range(64):
        t = (k + 0.8) / 64
        go = (1 - np.exp(-drag * t * 2.6)) * v * 0.80
        x = px / 2 + (np.sin(a) * go + drift[:, 0] * t) * px
        fall = np.where(grain, 0.55, 0.05) * t * t
        y = px - 5 - (np.cos(a) * go + drift[:, 1] * t - fall) * px * 0.97
        d = np.zeros((px, px))
        for s in (1.4, 2.6, 4.6, 8.0):
            q = (size == s) & (x >= 0) & (x < px - 1) & (y >= 0) & (y < px - 2)
            h = np.zeros((px, px))
            np.add.at(h, (y[q].astype(int), x[q].astype(int)), np.where(grain[q], 0.5, 1.0))
            w = s * (0.50 + 1.5 * t ** 0.6)
            d += ndi.gaussian_filter(h, w) * (1.0 + 0.5 * s)
        d = d * (0.55 + 0.9 * np.roll(rough, -k, 0)) * 1.35 * (1 - t) ** 0.7
        h = np.zeros((px, px))
        q = grain & (x >= 0) & (x < px - 1) & (y >= 0) & (y < px - 2)
        np.add.at(h, (y[q].astype(int), x[q].astype(int)), 1)
        d += ndi.gaussian_filter(h, 0.8) * 2.2 * (1 - t) ** 1.5
        top = np.exp(-ndi.gaussian_filter(np.cumsum(d, 0), 2) * 0.030)
        p = np.zeros((px, px, 4), F4)
        p[..., 0] = np.clip(0.28 + 0.60 * top + 0.10 * rough, 0, 1)
        p[..., 3] = 1 - np.exp(-d)
        shots.append(p)
    sheet("jet", shots)


def loop(f, feed, warm, thick, n=64, mix=14):
    shots = []
    for k in range(warm + n + mix):
        feed(k)
        if k >= warm:
            shots.append(f.shot(thick))
    for k in range(mix):  # the end runs into the beginning
        a = (k + 1) / (mix + 1)
        shots[k] = shots[k] * a + shots[n + k] * (1 - a)
    return shots[:n]


def flame():
    f = Fluid((80, 72, 120), 21)

    def feed(k):
        b = f.ball((40, 36, 5), 15) * (f.at[2] < 9)
        n = np.clip(0.75 + 0.5 * f.noise(7), 0, 1.3)
        f.t = np.maximum(f.t, b * n)
        f.u[2] += f.t * 0.30
        f.u += np.stack([f.noise(9) for _ in range(3)]) * 0.16 * np.clip(f.t * 2, 0, 1)
        f.u[0] -= (f.at[0] - 40) * 0.010 * np.clip(f.t * 2, 0, 1)
        f.u[1] -= (f.at[1] - 36) * 0.010 * np.clip(f.t * 2, 0, 1)
        f.step(0.36, 0.975)
        cool = np.clip(f.t * 0.955 - 0.011, 0, 2)
        f.d = (f.d + (f.t - cool) * 0.14) * 0.955
        f.t = cool
        f.d *= np.clip((116 - f.at[2]) / 24, 0, 1)
        f.t *= np.clip((116 - f.at[2]) / 16, 0, 1)
    sheet("flame", crop(loop(f, feed, 34, 0.10), 120 - 4))


def steam():
    f = Fluid((88, 72, 128), 31)

    def feed(k):
        b = f.ball((44, 36, 5), 6)
        f.d = np.maximum(f.d, b * np.clip(0.8 + 0.5 * f.noise(6), 0, 1.4))
        f.u[2] += b * 0.9 + f.d * 0.045
        f.u += np.stack([f.noise(12) for _ in range(3)]) * 0.07
        f.step(0.24, 0.975)
        f.d *= 0.975 * np.clip((126 - f.at[2]) / 44, 0, 1) ** 0.12
    sheet("steam", crop(loop(f, feed, 60, 0.12), 128 - 3))


def muzzle():
    """Burning gas tears along its path: noise drawn out away from the barrel eats the edges."""
    px, K = 128, 2
    n = px * K
    y, x = np.mgrid[0:n, 0:n].astype(F4) / (n - 1) * 2 - 1
    out = np.zeros((4 * px, 8 * px, 4), F4)

    def pick(field, u, v):
        return ndi.map_coordinates(field, [v % 1 * 255, u % 1 * 255], order=1, mode="wrap")

    def jet(field, ox, oy, angle, long, wide, k, seed):
        u, v = x - ox, y - oy
        a, b = (u * np.cos(angle) + v * np.sin(angle)) / long, (v * np.cos(angle) - u * np.sin(angle)) / wide
        fan = np.clip(a, 0.02, 2)
        body = np.clip(a * 7, 0, 1) * (0.34 + 0.66 * np.sin(np.clip(a, 0, 1) ** 0.62 * np.pi)) * (a > 0)  # narrow, belly, tip
        q = pick(field, a * 0.35 + seed * 0.37 - k * 0.05, b / (0.5 + fan) * 0.20 + seed * 0.71) * 0.65 + pick(field, a * 0.9 + seed * 0.11, b / (0.5 + fan) * 0.55 + seed * 0.3) * 0.35
        reach = 1.0 - abs(b) / np.maximum(body, 1e-3) - np.clip(a - 0.62, 0, 1) * 2.1
        return np.clip((reach + (q - 0.52) * (1.5 + 0.35 * k)) * 1.5 - 0.10 - 0.13 * k, 0, 1) * (a > 0)

    for s in range(4):
        rng = np.random.default_rng(80 + s)
        field = noise(256, 1.15, 90 + s)
        vents = [(rng.uniform(0.75, 1.15), rng.uniform(0.28, 0.52)), (-rng.uniform(0.75, 1.15), rng.uniform(0.28, 0.52))]
        lobes = rng.integers(3, 6)
        turn = rng.uniform(0, 6.28)
        arms = [(turn + i / lobes * 6.28 + rng.normal() * 0.16, rng.uniform(0.42, 0.86), rng.uniform(0.13, 0.24)) for i in range(lobes)]
        for k in range(4):
            go = 0.80 + 0.13 * k
            h = jet(field, -0.90, 0, rng.normal() * 0.02, 1.62 * go * rng.uniform(0.9, 1.05), 0.34 + 0.05 * k, k, s)
            for i, (a, l) in enumerate(vents):
                h = np.maximum(h, jet(field, -0.84, 0, a, l * go * 1.25, 0.13, k, s + 5 + i) * 0.9)
            heart = np.exp(-(((x + 0.66) / 0.30) ** 2 + (y / 0.12) ** 2)) * (1 - 0.24 * k)
            side = np.clip(h * 0.86 + heart, 0, 1)
            f = np.zeros_like(x)
            for i, (a, l, w) in enumerate(arms):
                f = np.maximum(f, jet(field, 0, 0, a, l * go, w, k, s * 7 + i))
            r = np.hypot(x, y)
            f = np.clip(f * 0.86 + np.exp(-(r / 0.20) ** 2) * (1 - 0.24 * k), 0, 1)
            for im, col in ((side, k), (f, 4 + k)):
                im = im * np.clip((1 - np.maximum(abs(x), abs(y))) * 8, 0, 1)
                im = im.reshape(px, K, px, K).mean((1, 3))
                out[s * px:s * px + px, col * px:col * px + px, 1] = im * (1 - 0.16 * k)
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGBA").save(f"{OUT}/muzzle.webp", quality=92, method=4, exact=True)
    print("  muzzle", flush=True)


def wet(h, c, gloss=1.0, rim=0.0):
    """Shade a layer of liquid: h = its height, 0..1."""
    gy, gx = np.gradient(ndi.gaussian_filter(h, 1.2))
    nz = 1 / np.sqrt(1 + (gx * 9) ** 2 + (gy * 9) ** 2)
    nx, ny = -gx * 9 * nz, -gy * 9 * nz
    lit = np.clip(nx * -0.45 + ny * -0.6 + nz * 0.66, 0, 1)
    hi = np.clip(nx * -0.30 + ny * -0.42 + nz * 0.86, 0, 1) ** 60
    col = np.array(c, F4)[None, None] * (0.45 + 0.75 * lit)[..., None] * (1 - rim * smooth01(0.55, 0.05, h))[..., None]
    return col + hi[..., None] * np.array([0.75, 0.55, 0.5], F4) * gloss * smooth01(0.1, 0.5, h)[..., None]


def drops(n, px, spec):
    """spec: rows of x, y, long, wide, angle, height."""
    y, x = np.mgrid[0:px, 0:px].astype(F4)
    h = np.zeros((px, px), F4)
    for cx, cy, a, b, t, v in spec:
        r = int(max(a, b) * 1.6 + 3)
        x0, x1, y0, y1 = max(0, int(cx) - r), min(px, int(cx) + r), max(0, int(cy) - r), min(px, int(cy) + r)
        if x0 >= x1 or y0 >= y1:
            continue
        dx, dy = x[y0:y1, x0:x1] - cx, y[y0:y1, x0:x1] - cy
        u, w = (dx * np.cos(t) + dy * np.sin(t)) / a, (dy * np.cos(t) - dx * np.sin(t)) / b
        h[y0:y1, x0:x1] += np.clip(1.25 - u * u - w * w, 0, 1) * v
    return h


def blood():
    px, K = 128, 2
    rng = np.random.default_rng(5)
    rows = []
    for seed in range(4):  # 4 bursts of 8 pictures
        n = 190
        a = rng.uniform(0, 2 * np.pi, n)
        sp = rng.gamma(1.6, 1.0, n) * 0.16 + 0.02
        size = np.clip(rng.lognormal(0.55, 0.65, n), 0.6, 9) * (1.3 - np.clip(sp, 0, 0.9))
        for k in range(8):
            t = (k + 0.7) / 8
            go = (1 - np.exp(-3.2 * t)) * 0.62 * px * K
            x, y = px * K / 2 + np.cos(a) * sp * go, px * K / 2 + np.sin(a) * sp * go * 0.9 + 26 * K * t * t * sp
            s = size * K * (1 - 0.55 * t)
            h = drops(n, px * K, [(x[i], y[i], s[i] * (1 + 2.4 * sp[i] * np.exp(-2 * t) * 3), s[i], a[i], 1) for i in range(n)])
            g = ndi.gaussian_filter(h, 2.0)  # drops that touch run together
            m = smooth01(0.30, 0.55, g)
            rgb = wet(np.clip(g, 0, 1), (0.36, 0.018, 0.014))
            im = np.dstack([rgb, m]).astype(F4)
            im = im.reshape(px, K, px, K, 4).mean((1, 3))
            rows.append(im)
    out = np.zeros((4 * px, 8 * px, 4), F4)
    for i, im in enumerate(rows):
        out[i // 8 * px:i // 8 * px + px, i % 8 * px:i % 8 * px + px] = im
    out[..., :3] = np.where(out[..., 3:] < 0.02, np.array([0.28, 0.02, 0.016], F4), out[..., :3])
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGBA").save(f"{OUT}/blood.webp", quality=92, method=4, exact=True)
    # what it leaves on walls and floors
    px = 512
    out = np.zeros((1024, 1024, 4), F4)
    for c in range(4):
        spec = []
        lean = rng.uniform(0, 2 * np.pi)
        for _ in range(26):  # where most of it hit
            r = abs(rng.normal()) * 42
            t = rng.uniform(0, 2 * np.pi)
            s = rng.uniform(10, 34) * np.exp(-r / 90)
            spec.append((256 + np.cos(t) * r, 256 + np.sin(t) * r, s, s * rng.uniform(0.7, 1), t, 0.8))
        for _ in range(330):  # drops flew on and stretched
            t = lean + rng.normal() * (0.8 if rng.random() < 0.7 else 3)
            r = 40 + rng.gamma(1.7, 46)
            s = np.clip(rng.lognormal(0.9, 0.75), 0.9, 12) * np.exp(-r / 420)
            spec.append((256 + np.cos(t) * r, 256 + np.sin(t) * r, s * rng.uniform(1.1, 3.4), s, t, 1))
        for _ in range(4):  # runs
            x = 256 + rng.normal() * 34
            y = 262 + rng.uniform(0, 20)
            for k in range(int(rng.uniform(30, 120))):
                spec.append((x + np.sin(k * 0.13) * 1.5, y + k * 1.2, 3.2, 3.2, 0, 0.5))
        g = ndi.gaussian_filter(np.minimum(drops(0, px, spec), 1.4), 1.6)
        m = smooth01(0.28, 0.5, g) * (0.80 + 0.16 * smooth01(0.4, 1, g))
        rgb = wet(np.clip(g, 0, 1), (0.20, 0.012, 0.010), 0.35, 0.45)
        fade = np.hypot(*(np.mgrid[0:px, 0:px] / 255.5 - 1)) < 0.97
        out[c // 2 * px:c // 2 * px + px, c % 2 * px:c % 2 * px + px] = np.dstack([rgb, m * fade])
    out[..., :3] = np.where(out[..., 3:] < 0.02, np.array([0.16, 0.012, 0.01], F4), out[..., :3])
    im = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGBA")
    Image.merge("RGBA", [b.resize((512, 512), Image.LANCZOS) for b in im.split()]).save(f"{GAME}/fx/stains.webp", quality=92, method=4, exact=True)
    print("  blood, stains", flush=True)


def relief(h, power):
    gy, gx = np.gradient(h)
    nz = 1 / np.sqrt(1 + (gx * power) ** 2 + (gy * power) ** 2)
    return np.clip(((-gx * -0.5 + -gy * -0.62) * power + 0.60) * nz, 0, 1)  # light from above and from the left


def marks():
    px = 256
    y, x = np.mgrid[0:px, 0:px] / (px - 1) * 2 - 1
    r, t = np.hypot(x, y), np.arctan2(y, x)
    out = np.zeros((512, 512, 4), F4)
    N = [noise(px, b, 60 + i) for i, b in enumerate((1.1, 1.7, 0.7, 2.2))]
    around = lambda seed, k: np.interp((t + np.pi) / (2 * np.pi) * 64, np.arange(65), (lambda q: np.append(q, q[0]))(ndi.gaussian_filter1d(np.random.default_rng(seed).random(64), k, mode="wrap")))

    def put(i, rgb, a):
        rgb = np.broadcast_to(rgb, (px, px, 3))
        rgb = np.where(a[..., None] < 0.02, (rgb * a[..., None]).sum((0, 1)) / max(a.sum(), 1e-3), rgb)
        out[i // 2 * px:i // 2 * px + px, i % 2 * px:i % 2 * px + px] = np.dstack([rgb, a])

    # concrete: a shallow bowl of broken edges, fresh and light, with a deep dark heart
    edge = 0.46 + (around(1, 1.0) - 0.5) * 0.34 + (N[0] - 0.5) * 0.16
    bowl = smooth01(edge, edge * 0.45, r)
    h = -bowl * 0.5 - smooth01(0.17, 0.05, r + (N[0] - 0.5) * 0.06) * 0.7 + (N[0] - 0.5) * 0.10 * bowl + (N[2] - 0.5) * 0.05 * bowl
    lit = relief(h, 34)
    deep = smooth01(0.19, 0.06, r + (N[0] - 0.5) * 0.08)
    rgb = (np.array([0.60, 0.58, 0.54]) * (0.35 + 1.05 * lit[..., None])) * (1 - 0.88 * deep[..., None])
    crack = sum(smooth01(0.020, 0.004, abs(np.sin(t - a + (N[1] - 0.5) * 0.9) * r)) * (np.cos(t - a) > 0) * smooth01(l, l * 0.5, r) for a, l in ((0.4, 0.8), (2.3, 0.72), (4.4, 0.85), (5.4, 0.6)))
    halo = smooth01(0.95, 0.4, r + (N[1] - 0.5) * 0.3) * 0.30 * (1 - bowl)
    a = np.clip(np.maximum(smooth01(0.02, 0.2, bowl) * 0.96, np.maximum(crack * 0.75 * (1 - bowl), halo)), 0, 1)
    col = np.where((crack * (1 - bowl) > halo)[..., None], 0.08, np.where((bowl > 0.03)[..., None], rgb, [0.66, 0.64, 0.60]))
    put(0, col, a)
    # metal: paint chipped off around a torn hole, the sheet pushed in
    edge = 0.34 + (around(2, 1.4) - 0.5) * 0.16 + (N[0] - 0.5) * 0.07
    hole = smooth01(0.16, 0.12, r + (around(3, 0.8) - 0.5) * 0.10)
    h = -smooth01(0.62, 0.10, r) * 0.55 + np.exp(-((r - 0.21 - (around(4, 0.9) - 0.5) * 0.08) / 0.045) ** 2) * 0.16
    lit = relief(h, 40)
    chip = smooth01(edge + 0.02, edge - 0.02, r)
    rgb = np.where(chip[..., None] > 0.5, np.array([0.66, 0.67, 0.68]) * (0.25 + 1.15 * lit[..., None]) * (0.85 + 0.3 * N[2][..., None]), 0.02)
    rgb = rgb * (1 - hole[..., None]) + np.array([0.012, 0.012, 0.014]) * hole[..., None]
    dent = smooth01(0.70, 0.36, r) * np.clip(abs(lit - 0.60) * 1.5, 0, 0.55) * (1 - chip)
    rgb = np.where(chip[..., None] > 0.5, rgb, np.where((lit > 0.60)[..., None], 0.9, 0.02))
    put(1, rgb, np.clip(np.maximum(chip, dent), 0, 1))
    # wood: fibres torn open along the grain
    g = np.sin((y * 62 + (N[3] - 0.5) * 16)) * 0.5 + 0.5
    edge = (0.30 + 0.34 * abs(np.cos(t)) ** 3) * (0.72 + 0.6 * around(5, 0.7)) + (g - 0.5) * 0.12
    open_ = smooth01(edge, edge * 0.55, r)
    h = -open_ * 0.35 + g * 0.06 * open_ - smooth01(0.17, 0.08, r) * 0.6
    lit = relief(h, 36)
    deep = smooth01(0.19, 0.09, r + (g - 0.5) * 0.06)
    rgb = np.array([0.72, 0.53, 0.33]) * (0.35 + 1.0 * lit[..., None]) * (0.72 + 0.4 * g[..., None]) * (1 - 0.92 * deep[..., None])
    put(2, rgb, smooth01(0.02, 0.25, open_) * 0.97)
    # glass that holds: crushed white heart, rays and rings of cracks
    rays = np.zeros_like(r)
    q = np.random.default_rng(8)
    for a in np.sort(q.uniform(0, 2 * np.pi, 17)):
        l = q.uniform(0.45, 0.97)
        rays = np.maximum(rays, smooth01(0.016, 0.003, abs(np.sin(t - a + (N[1] - 0.5) * 0.35)) * r) * (np.cos(t - a) > 0) * smooth01(l, l * 0.7, r))
    for k in (0.26, 0.40, 0.58):
        rays = np.maximum(rays, smooth01(0.018, 0.004, abs(r - k - (around(int(k * 90), 1.1) - 0.5) * 0.14)) * (around(int(k * 50), 1.0) > 0.45) * 0.8)
    heart = smooth01(0.20, 0.08, r + (N[0] - 0.5) * 0.14)
    lit = relief(-heart * 0.4 + N[2] * 0.15 * heart, 30)
    a = np.clip(np.maximum(rays * 0.85, heart * 0.9) + smooth01(0.5, 0.1, r) * 0.10, 0, 1)
    put(3, np.array([0.80, 0.88, 0.90]) * (0.55 + 0.6 * np.where(heart > 0.1, lit, 0.7))[..., None] * (1 - 0.85 * smooth01(0.07, 0.03, r))[..., None], a)
    Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGBA").save(f"{GAME}/fx/marks.webp", quality=94, method=4, exact=True)
    print("  marks", flush=True)


def scorch():
    px = 512
    y, x = np.mgrid[0:px, 0:px] / (px - 1) * 2 - 1
    r, t = np.hypot(x, y), np.arctan2(y, x)
    a1 = ndi.gaussian_filter1d(np.random.default_rng(3).random(900), 2.2, mode="wrap")
    a2 = ndi.gaussian_filter1d(np.random.default_rng(4).random(900), 14, mode="wrap")
    at = lambda q: np.interp((t + np.pi) / (2 * np.pi) * 900, np.arange(901), np.append(q, q[0]))
    ray, lobe = (at(a1) - 0.5) * 2, (at(a2) - 0.5) * 8
    n, m, s = noise(px, 1.3, 71), noise(px, 0.8, 72), noise(px, 0.3, 73)
    reach = 0.62 + 0.10 * lobe + 0.34 * ray * smooth01(0.2, 0.7, r) + (n - 0.5) * 0.22
    soot = smooth01(reach, reach * 0.25, r) * (0.72 + 0.35 * m)
    ash = smooth01(0.34, 0.05, r + (n - 0.5) * 0.3) * 0.55
    fleck = (s > 0.965) * smooth01(0.95, 0.3, r) * 0.8
    c = (0.030 + 0.16 * ash * (0.5 + m) + 0.02 * n)[..., None] * np.array([1.0, 0.95, 0.88])
    a = np.clip(np.maximum(soot * 0.94, fleck), 0, 1) * smooth01(1.0, 0.86, r)
    Image.fromarray((np.clip(np.dstack([c, a]), 0, 1) * 255).astype(np.uint8), "RGBA").save(f"{GAME}/fx/scorch.webp", quality=92, method=4, exact=True)
    print("  scorch", flush=True)


def pack():
    """Six layers of 8 x 8 pictures on top of each other; the order is known to shaders/particle.gdshader."""
    out = Image.new("RGBA", (1024, 6144))
    for y, name in ((0, "dust"), (1024, "boom"), (2048, "jet"), (3072, "flame"), (4096, "steam"), (5120, "muzzle"), (5632, "blood")):
        out.paste(Image.open(f"{OUT}/{name}.webp").convert("RGBA"), (0, y))
    out.save(f"{GAME}/fx/books.webp", quality=92, method=4, exact=True)
    print("  books", os.path.getsize(f"{GAME}/fx/books.webp") // 1024, "KB", flush=True)


if __name__ == "__main__":
    for name in sys.argv[1:] or ("boom", "dust", "jet", "flame", "steam", "muzzle", "blood", "marks", "scorch", "pack"):
        globals()[name]()
