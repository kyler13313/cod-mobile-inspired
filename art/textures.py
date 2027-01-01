"""The game's tileable material library. Run: /opt/bpy/bin/python art/textures.py [name ...]"""
import sys
from multiprocessing import Pool
import numpy as np
from texlib import *

RECIPES = {}


def recipe(f):
    RECIPES[f.__name__] = f
    return f


def grid_dist(nx, ny, shift=0.0):
    """Distance in pixels to the nearest joint of a tile/brick grid, plus tile ids."""
    y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    h, w = N / ny, N / nx
    row = np.floor(y / h)
    xs = x + (row % 2) * shift * w
    col = np.floor(xs / w) % nx
    dx = np.minimum(xs % w, w - xs % w)
    dy = np.minimum(y % h, h - y % h)
    return dx, dy, (row * nx + col).astype(int)


def cracks(seed, count=10, width=1.6, keep=0.55):
    d, _, _ = cells(seed, count)
    edge = warp(d[..., 1] - d[..., 0], seed + 5, 90, 2.2, 2, 200)
    mask = step(fbm(seed + 9, 2.5, 1, 8), keep, keep + 0.15)
    return step(edge, width * 2, 0) * mask


@recipe
def concrete(seed=10):
    """Board-marked cast concrete: 2 m tile, one pour joint, tie holes, air pores, rain streaks."""
    low, mid, fine = fbm(seed, 3, 1, 16), fbm(seed + 1, 2, 6, 120), fbm(seed + 2, 0.6, 60)
    y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    joint = step(np.minimum(x, N - x), 5, 1.5) + step(np.minimum(y, N - y), 5, 1.5)
    joint = np.clip(joint, 0, 1)
    holes = np.zeros((N, N), np.float32)
    for hx in (0.22, 0.78):
        for hy in (0.2, 0.8):
            r = np.hypot(x - hx * N, y - hy * N)
            holes = np.maximum(holes, step(r, 13, 10) + 0.0)
    d, ids, c = cells(seed + 3, 1500)
    size = per_cell(ids, c, seed + 4) ** 6 * 7
    pores = step(d[..., 0], size + 1, size * 0.4) * (size > 0.8)
    crack = cracks(seed + 20, 7, 1.0, 0.62)
    h = 0.62 + 0.10 * (low - 0.5) + 0.10 * (mid - 0.5) + 0.035 * (fine - 0.5) - 0.28 * joint - 0.5 * holes - 0.28 * pores - 0.2 * crack
    streak = fbm(seed + 6, 1.8, 2, 200, sx=1, sy=14) * step(fbm(seed + 7, 2.5, 1, 8), 0.35, 0.8)
    tone = 0.40 + 0.13 * (low - 0.5) + 0.09 * (mid - 0.5) + 0.04 * (fine - 0.5)
    col = mix([1.0, 0.985, 0.95], [0.93, 0.97, 1.0], fbm(seed + 8, 3, 1, 6)) * tone[..., None]
    col = mix(col, [0.17, 0.165, 0.15], np.clip(streak * 0.55 + joint * 0.35 + crack * 0.6 + holes * 0.7 + pores * 0.4, 0, 0.85))
    col = mix(col, [0.62, 0.61, 0.58], step(fbm(seed + 11, 2, 3, 60, 1, 5), 0.78, 0.98) * 0.35)
    save("concrete", col, h, 0.86 - 0.14 * streak + 0.08 * (fine - 0.5), bump=7)


@recipe
def concrete_floor(seed=40):
    """Power-floated slab, 3 m tile: expansion joint, oil stains, polished traffic wear."""
    low, mid, fine = fbm(seed, 3, 1, 10), fbm(seed + 1, 2.2, 4, 90), fbm(seed + 2, 0.5, 80)
    dx, dy, _ = grid_dist(2, 2)
    joint = step(np.minimum(dx, dy), 4, 1.5)
    crack = cracks(seed + 20, 9, 1.0, 0.5)
    pits = step(fbm(seed + 3, 0.8, 50, 300), 0.93, 1.0)
    h = 0.6 + 0.07 * (low - 0.5) + 0.05 * (mid - 0.5) + 0.02 * (fine - 0.5) - 0.3 * joint - 0.22 * crack - 0.12 * pits
    wear = step(fbm(seed + 4, 2.4, 1, 20), 0.45, 0.8)
    oil = step(fbm(seed + 5, 2.6, 2, 40), 0.78, 0.95)
    tone = 0.33 + 0.10 * (low - 0.5) + 0.10 * (mid - 0.5) + 0.03 * (fine - 0.5) + 0.05 * wear
    col = np.array([1, 0.98, 0.94], np.float32) * tone[..., None]
    col = mix(col, [0.09, 0.085, 0.08], np.clip(oil * 0.6 + joint * 0.7 + crack * 0.7, 0, 0.9))
    scr = lines(seed + 6, 60, 260, 1.0, curve=1.5)
    col = mix(col, [0.5, 0.49, 0.47], scr * 0.25)
    save("concrete_floor", col, h, 0.78 - 0.30 * wear - 0.28 * oil + 0.1 * (mid - 0.5), bump=5)


@recipe
def asphalt(seed=70):
    """Coarse aggregate in bitumen, 3 m tile, with tar-sealed cracks."""
    d, ids, c = cells(seed, 16000, 2)
    gap = d[..., 1] - d[..., 0]
    stone = step(gap, 0.4, 3.0)
    lvl = per_cell(ids, c, seed + 1)
    low, mid, fine = fbm(seed + 2, 3, 1, 8), fbm(seed + 3, 2, 8, 100), fbm(seed + 4, 0.4, 100)
    worn = step(low, 0.35, 0.8)
    crack = cracks(seed + 20, 14, 2.0, 0.45)
    seal = step(blur(cracks(seed + 30, 4, 4.0, 0.3), 3), 0.12, 0.3)
    h = 0.45 + 0.30 * stone * (0.45 + 0.55 * lvl) + 0.10 * (mid - 0.5) - 0.35 * crack
    h = mix(h, 0.66 + 0.03 * fine, seal)
    tint = per_cell(ids, c, seed + 5)
    rock = mix(mix([0.20, 0.20, 0.20], [0.30, 0.28, 0.25], tint), [0.44, 0.43, 0.41], (per_cell(ids, c, seed + 6) > 0.9).astype(np.float32))
    col = mix([0.055, 0.055, 0.058], rock, stone * (0.25 + 0.55 * worn))
    col = mix(col * (0.85 + 0.3 * mid)[..., None], [0.03, 0.03, 0.032], np.clip(crack * 0.8 + seal * 0.85, 0, 1))
    save("asphalt", col, h, mix(0.92 - 0.12 * worn + 0.05 * fine, 0.55, seal), bump=6)


def chips(seed, amount):
    big = fbm(seed, 1.9, 4, 400)
    gate = step(fbm(seed + 1, 2.6, 1, 10), 0.35, 0.85)
    return step(big * 0.75 + gate * 0.25, 1 - amount, 1 - amount + 0.03)


@recipe
def paint(seed=100):
    """Neutral industrial paint on steel. Tinted per material in the engine, so it is kept nearly white."""
    low, orange, fine = fbm(seed, 3, 1, 10), fbm(seed + 1, 1.0, 40, 160), fbm(seed + 2, 0.3, 120)
    chip = chips(seed + 3, 0.10)
    halo = step(blur(chip, 5), 0.06, 0.5) * (1 - chip)
    scr = lines(seed + 5, 130, 200, 0.8, curve=0.6)
    run = fbm(seed + 6, 1.8, 2, 200, sx=1, sy=18) * step(fbm(seed + 7, 2.6, 1, 8), 0.45, 0.9)
    h = 0.6 + 0.012 * (orange - 0.5) + 0.02 * (low - 0.5) - 0.10 * chip - 0.05 * scr + 0.01 * (fine - 0.5)
    col = np.array([0.80, 0.80, 0.79], np.float32) * (0.90 + 0.16 * (low - 0.5) + 0.05 * (fine - 0.5))[..., None]
    col = mix(col, [0.36, 0.20, 0.11], halo * 0.55)
    col = mix(col, mix([0.30, 0.20, 0.14], [0.45, 0.43, 0.41], fbm(seed + 8, 1.5, 10)), chip)
    col = mix(col, [0.24, 0.21, 0.18], np.clip(run * 0.24, 0, 1))
    col = mix(col, [0.52, 0.51, 0.49], scr * 0.45)
    save("paint", col, h, 0.44 + 0.14 * (low - 0.5) + 0.25 * run + 0.18 * chip + 0.1 * scr, metal=chip * 0.55, bump=9)


@recipe
def steel(seed=130):
    """Hot-dip galvanised steel: spangle crystals, brushed wear, white oxide."""
    d, ids, c = cells(seed, 700)
    sp = per_cell(ids, c, seed + 1)
    low, fine = fbm(seed + 2, 3, 1, 12), fbm(seed + 3, 0.5, 60)
    brush = fbm(seed + 4, 1.0, 20, 500, sx=1, sy=40)
    scr = lines(seed + 5, 160, 240, 0.8, curve=0.4)
    oxide = step(fbm(seed + 6, 2, 3, 80), 0.66, 0.95)
    h = 0.5 + 0.02 * (sp - 0.5) + 0.02 * (brush - 0.5) - 0.05 * scr + 0.03 * oxide * fine
    tone = 0.50 + 0.10 * (sp - 0.5) + 0.10 * (low - 0.5) + 0.05 * (brush - 0.5)
    col = mix(np.array([0.97, 0.985, 1.0], np.float32) * tone[..., None], [0.60, 0.60, 0.59], oxide * 0.5)
    save("steel", col, h, 0.40 + 0.16 * (sp - 0.5) + 0.12 * (low - 0.5) + 0.35 * oxide, metal=1 - 0.75 * oxide, bump=8)


@recipe
def rust(seed=160):
    a, b, fine = fbm(seed, 2.0, 2, 300), fbm(seed + 1, 2.4, 1, 60), fbm(seed + 2, 0.6, 60)
    flake = step(fbm(seed + 3, 1.7, 6, 200), 0.55, 0.62)
    h = 0.45 + 0.20 * (a - 0.5) + 0.12 * flake + 0.08 * (fine - 0.5)
    col = mix(mix([0.10, 0.055, 0.04], [0.36, 0.155, 0.065], a), [0.52, 0.27, 0.11], step(b, 0.55, 0.95) * 0.8)
    col = mix(col, [0.16, 0.12, 0.11], flake * 0.5) * (0.85 + 0.3 * fine)[..., None]
    save("rust", col, h, 0.90 - 0.15 * flake, metal=0.12 * flake, bump=7)


@recipe
def treadplate(seed=190):
    """Five-bar tread plate, 1 m tile, polished on the crowns."""
    y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    p = N / 12
    h = np.zeros((N, N), np.float32)
    for odd in (0, 1):
        u, v = (x + odd * p) % (2 * p) - p, (y + odd * p) % (2 * p) - p
        a = np.pi / 4 if odd else -np.pi / 4
        s, t = u * np.cos(a) + v * np.sin(a), -u * np.sin(a) + v * np.cos(a)
        h = np.maximum(h, np.clip(1 - (s / (p * 0.62)) ** 2 - (t / (p * 0.17)) ** 2, 0, 1) ** 0.5)
    low, fine, scr = fbm(seed, 2.5, 1, 30), fbm(seed + 1, 0.6, 60), lines(seed + 2, 220, 160, 0.8, curve=0.4)
    dirt = step(low, 0.35, 0.85) * (1 - step(h, 0.15, 0.7))
    col = mix([0.34, 0.34, 0.345], [0.62, 0.62, 0.61], step(h, 0.55, 1.0) * 0.8 + scr * 0.3)
    col = mix(col * (0.86 + 0.28 * low)[..., None], [0.11, 0.095, 0.08], dirt * 0.75)
    save("treadplate", col, 0.3 + 0.5 * h - 0.02 * scr + 0.02 * fine, 0.52 - 0.20 * step(h, 0.5, 1) + 0.35 * dirt, metal=1 - 0.8 * dirt, bump=7)


@recipe
def brick(seed=220):
    """Running-bond brickwork: each brick has its own firing colour, tilt and chipped arrises."""
    dx, dy, ids = grid_dist(8, 26, 0.5)
    rough_edge = (fbm(seed, 1.6, 8, 200) - 0.5) * 9
    face = step(np.minimum(dx, dy) + rough_edge * 0.6, 3.5, 8.0)
    k = 8 * 26
    lvl, hue, tilt = (per_cell(ids, k, seed + i) for i in (1, 2, 3))
    mid, fine, low = fbm(seed + 4, 1.8, 6, 300), fbm(seed + 5, 0.6, 60), fbm(seed + 6, 3, 1, 8)
    spall = step(fbm(seed + 7, 2, 3, 80), 0.86, 0.93) * face
    h = 0.30 + 0.05 * fine + face * (0.34 + 0.08 * (lvl - 0.5) + 0.09 * (mid - 0.5)) - 0.18 * spall
    col = mix([0.30, 0.125, 0.085], [0.42, 0.20, 0.13], hue)
    col = mix(col, [0.19, 0.11, 0.095], step(tilt, 0.72, 0.9)) * (0.78 + 0.44 * mid)[..., None]
    col = mix(col, [0.46, 0.24, 0.16], spall * 0.6)
    col = mix(mix([0.36, 0.345, 0.32], [0.22, 0.21, 0.20], low), col, face)
    soot = step(fbm(seed + 8, 2.4, 1, 20, 1, 3), 0.5, 0.95)
    save("brick", mix(col, [0.07, 0.065, 0.06], soot * 0.22), h, 0.90 - 0.06 * face + 0.04 * fine, bump=8)


@recipe
def plaster(seed=250):
    """Painted interior plaster, near-white for tinting: roller stipple, scuffs, damp, flaked patches."""
    low, stip, mid = fbm(seed, 3, 1, 8), fbm(seed + 1, 1.0, 50, 200), fbm(seed + 2, 2, 4, 80)
    flake = step(fbm(seed + 3, 2.2, 2, 200) * 0.7 + fbm(seed + 4, 2.8, 1, 6) * 0.3, 0.82, 0.835)
    rim = step(blur(flake, 3), 0.1, 0.5) * (1 - flake)
    damp = step(fbm(seed + 5, 2.5, 1, 30), 0.62, 0.95)
    scuff = lines(seed + 6, 70, 130, 1.5, angle=0, spread=0.6, curve=0.5)
    h = 0.62 + 0.03 * (stip - 0.5) + 0.03 * (mid - 0.5) + 0.03 * rim - 0.16 * flake
    col = np.array([0.74, 0.735, 0.71], np.float32) * (0.92 + 0.12 * (low - 0.5) + 0.05 * (stip - 0.5))[..., None]
    col = mix(col, [0.47, 0.42, 0.33], damp * 0.2)
    col = mix(col, [0.20, 0.19, 0.185], scuff * 0.45)
    col = mix(col, mix([0.50, 0.47, 0.43], [0.38, 0.36, 0.34], mid), flake)
    save("plaster", col, h, 0.72 + 0.1 * (stip - 0.5) + 0.18 * flake, bump=8)


@recipe
def floor_tile(seed=280):
    """Worn 30 cm vinyl tiles with grime in the joints, 1.8 m tile."""
    dx, dy, ids = grid_dist(6, 6)
    edge = np.minimum(dx, dy)
    joint = step(edge, 2.6, 1.0)
    k = 36
    lvl = per_cell(ids, k, seed)
    low, mid, fine = fbm(seed + 1, 2.8, 1, 10), fbm(seed + 2, 2, 5, 120), fbm(seed + 3, 0.3, 120)
    fleck = step(fbm(seed + 4, 0.7, 60, 300), 0.80, 0.92)
    scr = lines(seed + 5, 150, 170, 0.9, curve=1.2)
    chip = step(fbm(seed + 6, 1.8, 6, 200), 0.88, 0.9) * step(edge, 34, 6)
    col = np.array([0.50, 0.505, 0.48], np.float32) * (0.86 + 0.12 * lvl + 0.10 * (low - 0.5))[..., None]
    col = mix(col, [0.33, 0.34, 0.33], fleck * 0.35)
    grime = np.clip(step(edge, 26, 0) * 0.35 + step(mid, 0.55, 1.0) * 0.5, 0, 0.8)
    col = mix(mix(col, [0.17, 0.15, 0.125], grime), [0.70, 0.69, 0.66], scr * 0.25)
    col = mix(col, [0.06, 0.055, 0.05], np.clip(joint * 0.9 + chip * 0.8, 0, 1))
    h = 0.6 + 0.03 * (lvl - 0.5) + 0.015 * (mid - 0.5) - 0.25 * joint - 0.22 * chip - 0.03 * scr
    save("floor_tile", col, h, 0.36 + 0.38 * grime + 0.18 * scr + 0.06 * fine, bump=6)


@recipe
def ceiling_tile(seed=310):
    """Mineral-fibre ceiling tiles in a T-bar grid, 1.2 m tile, with water stains."""
    dx, dy, ids = grid_dist(2, 2)
    edge = np.minimum(dx, dy)
    bar = step(edge, 11, 9)
    worm = step(fbm(seed, 1.2, 30, 110), 0.76, 0.86) * (1 - bar)
    low, fine = fbm(seed + 1, 2.8, 1, 10), fbm(seed + 2, 0.4, 100)
    stain = fbm(seed + 3, 2.7, 1, 14)
    ring = step(np.abs(stain - 0.78), 0.05, 0.0)
    col = np.array([0.66, 0.65, 0.61], np.float32) * (0.92 + 0.1 * low + 0.06 * (fine - 0.5))[..., None]
    col = mix(col, [0.16, 0.15, 0.14], worm * 0.75)
    col = mix(col, [0.36, 0.25, 0.13], np.clip(step(stain, 0.72, 0.9) * 0.12 + ring * 0.10, 0, 0.8) * (1 - bar))
    col = mix(col, [0.70, 0.70, 0.69], bar)
    save("ceiling_tile", col, 0.45 + 0.04 * (fine - 0.5) - 0.25 * worm + 0.22 * bar, 0.93 - 0.45 * bar, metal=0.0, bump=6)


@recipe
def planks(seed=340):
    """Rough-sawn boards running along V, 1.2 m tile, six boards, nail heads."""
    y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    n = 6
    w = N / n
    b = np.floor(x / w).astype(int)
    dx = np.minimum(x % w, w - x % w)
    gap = step(dx + (fbm(seed, 2, 2, 60, 1, 8) - 0.5) * 4, 4.5, 2.0)
    off = np.random.default_rng(seed).random(n)[b] * N
    ring = fbm(seed + 1, 2.2, 1, 40, sx=1, sy=9)
    yy = (y + off) % N
    ring = ndi.map_coordinates(ring, [yy, x], order=1, mode="grid-wrap")
    grain = 0.5 + 0.5 * np.sin(ring * 46 + x * 0.05)
    fibre = fbm(seed + 2, 1.0, 20, 500, sx=1, sy=45)
    lvl = np.random.default_rng(seed + 3).random(n).astype(np.float32)[b]
    nails = np.zeros((N, N), np.float32)
    for i in range(n):
        for ny in (0.06, 0.56):
            for s in (0.25, 0.75):
                nails = np.maximum(nails, step(np.hypot(x - (i + s) * w, y - ny * N), 6, 4.5))
    col = mix([0.23, 0.165, 0.105], [0.42, 0.325, 0.22], 0.55 * grain + 0.45 * fibre) * (0.78 + 0.4 * lvl)[..., None]
    col = mix(col, [0.20, 0.19, 0.175], step(fbm(seed + 4, 2.6, 1, 20), 0.45, 0.95) * 0.5)
    col = mix(col, [0.04, 0.035, 0.03], gap * 0.95)
    col = mix(col, [0.22, 0.17, 0.14], nails)
    h = 0.55 + 0.07 * (grain - 0.5) + 0.08 * (fibre - 0.5) + 0.05 * (lvl - 0.5) - 0.5 * gap + 0.04 * nails
    save("planks", col, h, 0.84 - 0.05 * fibre, bump=7)


@recipe
def canvas(seed=370):
    """Heavy woven cotton duck, neutral for tinting: sandbags, tarps, webbing. 0.5 m tile."""
    y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    f = 2 * np.pi * 96 / N
    warp_t, weft = np.sin(x * f), np.sin(y * f)
    chk = (np.floor(x * 96 / N) + np.floor(y * 96 / N)) % 2
    weave = np.where(chk > 0, np.abs(warp_t), np.abs(weft)).astype(np.float32)
    slub = fbm(seed, 1.2, 10, 300, 1, 12) * 0.5 + fbm(seed + 1, 1.2, 10, 300, 12, 1) * 0.5
    low, mid = fbm(seed + 2, 2.8, 1, 12), fbm(seed + 3, 2.2, 3, 60)
    fold = blur(fbm(seed + 4, 3.2, 1, 14, 1, 1.8), 2)
    tone = 0.56 * (0.70 + 0.30 * weave) * (0.82 + 0.36 * slub) * (0.84 + 0.32 * low)
    col = mix(np.array([1.0, 0.97, 0.90], np.float32) * tone[..., None], [0.19, 0.155, 0.115], step(mid, 0.5, 1.0) * 0.45)
    save("canvas", col, 0.3 + 0.10 * weave + 0.05 * slub + 0.55 * fold, 0.93, bump=5, ao=0.72 + 0.28 * weave)


@recipe
def rubber(seed=400):
    low, fine, scr = fbm(seed, 2.6, 1, 30), fbm(seed + 1, 0.6, 50), lines(seed + 2, 120, 120, 1, curve=1)
    dust = step(low, 0.4, 0.95)
    col = mix([0.035, 0.035, 0.037], [0.15, 0.135, 0.115], dust * 0.55 + scr * 0.2)
    save("rubber", col, 0.5 + 0.05 * (fine - 0.5) + 0.04 * (low - 0.5) - 0.04 * scr, 0.74 + 0.18 * dust - 0.06 * fine, bump=6)


@recipe
def dirt(seed=430):
    """Compacted mud and gravel, 3 m tile."""
    d, ids, c = cells(seed, 2600, 2)
    sz = per_cell(ids, c, seed + 1)
    r = 3 + 11 * sz ** 3
    dome = np.sqrt(np.clip(1 - (d[..., 0] / r) ** 2, 0, 1)) * (sz > 0.35)
    low, mid, fine = fbm(seed + 2, 3, 1, 12), fbm(seed + 3, 2, 5, 120), fbm(seed + 4, 0.8, 40)
    h = 0.35 + 0.26 * (low - 0.5) + 0.16 * (mid - 0.5) + 0.07 * (fine - 0.5) + 0.28 * dome * (r / 14)
    soil = mix([0.115, 0.088, 0.064], [0.23, 0.18, 0.135], 0.6 * mid + 0.4 * low) * (0.8 + 0.4 * fine)[..., None]
    rock = mix([0.24, 0.225, 0.205], [0.40, 0.375, 0.34], per_cell(ids, c, seed + 5))
    wet = step(mid * 0.6 + low * 0.4, 0.36, 0.20) * 0.7
    col = mix(mix(soil, rock, step(dome, 0.05, 0.35) * 0.9), [0.05, 0.04, 0.03], wet * 0.5)
    save("dirt", col, h, 0.93 - 0.45 * wet, bump=9)


@recipe
def snow(seed=460):
    low, mid, fine = fbm(seed, 3, 1, 10), fbm(seed + 1, 2.2, 3, 60), fbm(seed + 2, 0.5, 90)
    crust = step(fbm(seed + 3, 2.1, 2, 90), 0.55, 0.60)
    h = 0.45 + 0.34 * (low - 0.5) + 0.18 * (mid - 0.5) + 0.05 * (fine - 0.5) + 0.08 * crust
    col = mix([0.70, 0.76, 0.84], [0.88, 0.90, 0.92], step(h, 0.3, 0.65)) * (0.95 + 0.07 * (fine - 0.5))[..., None]
    col = mix(col, [0.45, 0.42, 0.38], step(fbm(seed + 5, 2, 4, 200), 0.93, 1.0) * 0.5)
    save("snow", col, h, 0.72 - 0.25 * step(fine, 0.75, 1.0) * crust, bump=7)


@recipe
def rock(seed=490):
    ridged = 1 - np.abs(fbm(seed, 2.4, 1, 80) - 0.5) * 2
    strata = fbm(seed + 1, 2.0, 2, 100, sx=7, sy=1)
    mid, fine = fbm(seed + 2, 1.8, 6, 300), fbm(seed + 3, 0.7, 60)
    d, ids, c = cells(seed + 4, 60, 2)
    facet = warp(per_cell(ids, c, seed + 5), seed + 6, 40)
    crack = cracks(seed + 20, 26, 2.2, 0.2)
    h = 0.40 + 0.22 * (ridged - 0.5) + 0.16 * (strata - 0.5) + 0.16 * (facet - 0.5) + 0.12 * (mid - 0.5) + 0.04 * (fine - 0.5) - 0.25 * crack
    col = mix([0.15, 0.145, 0.14], [0.36, 0.345, 0.32], unit(0.6 * h + 0.4 * strata)) * (0.8 + 0.4 * mid)[..., None]
    save("rock", mix(col, [0.05, 0.048, 0.045], crack * 0.7), h, 0.88 + 0.06 * (fine - 0.5), bump=12)


@recipe
def panel(seed=520):
    """White laboratory wall panels, 1.2 x 1.2 m tile, with gasket seams and recessed fasteners."""
    dx, dy, _ = grid_dist(1, 2)
    seam = step(np.minimum(dx, dy), 5, 2.5)
    y, x = np.mgrid[0:N, 0:N].astype(np.float32)
    screw = np.zeros((N, N), np.float32)
    for sx in (0.045, 0.955):
        for sy in (0.06, 0.25, 0.44, 0.56, 0.75, 0.94):
            r = np.hypot(x - sx * N, y - sy * N)
            screw = np.maximum(screw, step(r, 9, 7.5) - 0.8 * step(r, 4, 3))
    low, mid, orange = fbm(seed, 3, 1, 8), fbm(seed + 1, 2, 5, 100), fbm(seed + 2, 1, 50, 200)
    run = fbm(seed + 3, 1.7, 2, 200, 1, 16) * step(fbm(seed + 4, 2.6, 1, 8), 0.4, 0.9)
    scr = lines(seed + 5, 60, 150, 0.9, curve=0.5)
    chip = chips(seed + 6, 0.04)
    col = np.array([0.68, 0.70, 0.69], np.float32) * (0.92 + 0.10 * (low - 0.5) + 0.05 * (mid - 0.5))[..., None]
    col = mix(col, [0.27, 0.235, 0.19], np.clip(run * 0.26, 0, 1))
    col = mix(col, [0.34, 0.33, 0.32], scr * 0.35 + chip * 0.8)
    col = mix(col, [0.06, 0.06, 0.062], seam * 0.9)
    col = mix(col, [0.42, 0.42, 0.42], np.clip(screw, 0, 1) * 0.7)
    h = 0.62 + 0.008 * (orange - 0.5) - 0.35 * seam - 0.15 * np.clip(screw, 0, 1) - 0.06 * chip
    save("panel", col, h, 0.34 + 0.3 * run + 0.25 * chip + 0.5 * seam, metal=np.clip(screw, 0, 1) * 0.7, bump=7)


@recipe
def roofing(seed=550):
    """Bitumen felt laid in strips, for flat roofs."""
    d, ids, c = cells(seed, 20000, 2)
    lvl, low, mid = per_cell(ids, c, seed + 1), fbm(seed + 2, 3, 1, 10), fbm(seed + 3, 2, 5, 100)
    y = np.mgrid[0:N, 0:N][0].astype(np.float32)
    lap = step(np.abs((y + (fbm(seed + 4, 2, 1, 30) - 0.5) * 16) % (N / 2) - N / 4), 7, 2)
    col = np.array([0.135, 0.14, 0.145], np.float32) * (0.6 + 0.8 * lvl * 0.6 + 0.3 * low)[..., None]
    col = mix(col, [0.03, 0.03, 0.03], lap * 0.8)
    save("roofing", col, 0.5 + 0.09 * lvl + 0.12 * (mid - 0.5) + 0.10 * lap, 0.90 - 0.35 * lap, bump=5)


if __name__ == "__main__":
    names = sys.argv[1:] or list(RECIPES)
    with Pool(4) as pool:
        jobs = [pool.apply_async(RECIPES[n]) for n in names]
        for n, j in zip(names, jobs):
            j.get()
            print("ok", n, flush=True)
