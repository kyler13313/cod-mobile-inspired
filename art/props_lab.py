"""Prop kit for underground and research levels: reactor, specimen tanks, cryo pods, ward and laboratory furniture. Same conventions as props.py."""
from props import *

STEEL, PALE, CHALK, FROST = "#8b9497", "#a9afab", "#c9ccc4", "#b9d6e2"


def _ring(r, w, z, h, mat="steel", c=None, seg=32):
    """Flat hoop: radius, width outwards, bottom, height."""
    return lathe([(r, z), (r + w, z), (r + w, z + h), (r, z + h), (r, z)], mat, seg=seg, c=c)


def reactor(H=9.0, light="#62c4ff"):
    """Landmark of the hall: fins around a burning column, collared at floor and ceiling. Footprint radius 2.7 m."""
    g = [lathe([(2.70, 0), (2.70, 0.22), (2.45, 0.24), (2.45, 0.50), (2.05, 0.54), (2.05, 0.9), (1.62, 1.1), (1.62, 1.35), (0, 1.36)], "concrete", seg=40, tint=0.9)]
    g += [cyl(1.12, 4.3, "smooth:glow=9", (0, 0, 3.5), seg=32, c=light, caps=False)]
    for k in range(16):
        g.append(prism([(1.20, 1.30), (1.75, 1.30), (2.02, 1.9), (2.02, 4.7), (1.70, 5.3), (1.20, 5.5)], 0.13, "steel", c="#4b555a", axis="y", bevel=0.015).at((0, 0, 0), (0, 0, k * 22.5)))
    g += [_ring(1.16, 0.94, z, 0.16, "paint", "#39454b", 40) for z in (1.28, 2.55, 3.95, 5.30)] + [_ring(1.98, 0.10, z + 0.03, 0.10, "paint", "#b8862d", 40) for z in (2.55, 3.95)]
    g += [lathe([(1.45, 5.45), (1.62, 5.6), (1.62, 6.3), (1.25, 6.7), (1.05, 7.4), (1.05, H - 0.5), (1.7, H - 0.3), (1.7, H)], "paint", seg=36, c="#56636a"), _ring(1.05, 0.10, 7.7, 0.14, "steel", "#39454b"), _ring(1.60, 0.09, 5.9, 0.12, "smooth:glow=5", light)]
    for k in range(8):  # coolant risers
        a = math.radians(k * 45 + 11)
        c, s = math.cos(a), math.sin(a)
        g.append(pipe([(c * 2.28, s * 2.28, 0.5), (c * 2.28, s * 2.28, 5.9), (c * 1.55, s * 1.55, 6.1)], 0.085, "paint", 8, 0.35, 4, c="#7d8a8c" if k % 2 else "#8a3a26"))
        g += [cyl(0.13, 0.05, "steel", (c * 2.28, s * 2.28, z), seg=10, c="#5a6468") for z in (0.62, 3.25, 5.2)]
    for k in range(4):  # instrument boxes on the plinth
        g += [merge([box((0.62, 0.26, 0.52), "paint", (0, -2.56, 0.74), c="#3c4a50", bevel=0.02), box((0.40, 0.01, 0.20), "smooth:glow=2.4", (-0.04, -2.695, 0.80), c="#7fe3ff", bevel=0), cyl(0.02, 0.02, "smooth:glow=7", (0.23, -2.695, 0.86), (90, 0, 0), seg=8, c="#ff6a3a")]).at((0, 0, 0), (0, 0, 45 + k * 90))]
    return Prop(g, [((4.1, 4.1, 5.5), (0, 0, 2.75), 0), ((4.1, 4.1, 5.5), (0, 0, 2.75), 45), ((5.0, 2.1, 0.5), (0, 0, 0.25), 0), ((2.1, 5.0, 0.5), (0, 0, 0.25), 0), ((5.0, 2.1, 0.5), (0, 0, 0.25), 45), ((2.1, 5.0, 0.5), (0, 0, 0.25), 45)])


@lru_cache(None)
def specimen(light="#58ff9c", body=True):
    """Glass cylinder with something in it. The glass itself is added by the level as sheets on radius 0.46 between z 0.52 and 2.02."""
    g = [lathe([(0.62, 0), (0.62, 0.10), (0.56, 0.14), (0.56, 0.44), (0.50, 0.50), (0.50, 0.54), (0, 0.54)], "paint", seg=24, c="#4c585d"), lathe([(0, 2.00), (0.50, 2.00), (0.50, 2.06), (0.56, 2.10), (0.56, 2.34), (0.44, 2.46), (0, 2.46)], "paint", seg=24, c="#4c585d")]
    g += [cyl(0.43, 0.02, "smooth:glow=7", (0, 0, 0.55), seg=20, c=light), cyl(0.43, 0.02, "smooth:glow=5", (0, 0, 1.99), seg=20, c=light), *[cyl(0.022, 1.5, "steel", (math.cos(a) * 0.475, math.sin(a) * 0.475, 1.27), seg=6) for a in np.radians([45, 135, 225, 315])]]
    g += [box((0.34, 0.06, 0.24), "smooth", (0, -0.575, 0.30), c="#20272a", bevel=0.01), box((0.24, 0.008, 0.12), "smooth:glow=2.5", (-0.02, -0.61, 0.32), c=light, bevel=0)]
    g += [pipe([(0.2, 0.1, 2.44), (0.2, 0.1, 2.9), (0.2, 0.5, 2.95), (0.2, 0.9, 2.95)], 0.045, "rubber", 6), pipe([(-0.15, 0.1, 2.44), (-0.15, 0.1, 2.8), (-0.15, 0.9, 2.82)], 0.03, "steel", 6)]
    if body:  # a curled shape, feet off the ground
        k = dict(c="#31463b", e=(1, 1), seg=(10, 7))
        g += [blob((0.30, 0.24, 0.50), "canvas", loc=(0, 0.02, 1.25), rot=(18, 0, 0), **k), blob((0.20, 0.22, 0.25), "canvas", loc=(0.0, -0.10, 1.60), rot=(25, 0, 0), **k)]
        g += [blob((0.13, 0.15, 0.46), "canvas", loc=(s * 0.10, -0.10, 0.98), rot=(-38, 0, 0), **k) for s in (-1, 1)] + [blob((0.11, 0.12, 0.42), "canvas", loc=(s * 0.10, 0.02, 0.72), rot=(30, 0, 0), **k) for s in (-1, 1)] + [blob((0.09, 0.10, 0.40), "canvas", loc=(s * 0.18, -0.10, 1.25), rot=(-25, s * 12, 0), **k) for s in (-1, 1)]
    return Prop(g, [((1.1, 1.1, 2.46), (0, 0, 1.23), 0)], "glass")


@lru_cache(None)
def cryo(open_=False, seed=0):
    """Upright sleeper pod. open_ leaves the door ajar and the inside dark."""
    w, d, h = 0.98, 0.88, 2.30
    side = [(-d / 2, 0.16), (-d / 2 + 0.08, 0.06), (d / 2, 0.06), (d / 2, h - 0.05), (-d / 2 + 0.24, h), (-d / 2 + 0.06, h - 0.18)]
    g = [prism(side, w, "paint", c="#8fa1a8", axis="x", bevel=0.03, seg=2), box((w + 0.06, d + 0.04, 0.08), "steel", (0, 0, 0.04), c="#4a555a", bevel=0.01), *[box((0.05, d - 0.14, h - 0.5), "steel", (s * (w / 2 + 0.01), 0.02, h / 2), c="#4f5a5f", bevel=0.01) for s in (-1, 1)]]
    door = [box((0.70, 0.06, 1.84), "panel", (0, 0, 0), c="#a7b6bb", bevel=0.04, seg=2), box((0.42, 0.02, 0.86), "smooth:glow=0.10" if open_ else "smooth:glow=0.55", (0, -0.034, 0.28), c="#9fe6ff", bevel=0.008), box((0.50, 0.018, 0.94), "steel", (0, -0.030, 0.28), c="#39444a", bevel=0.01), box((0.05, 0.05, 0.34), "steel", (0.29, -0.05, -0.32), c="#39444a", bevel=0.01)]
    g += [p.at((-0.35, -d / 2 - 0.02, 1.17), (0, 0, -62 if open_ else 0)).at((0.0, 0, 0)) if open_ else p.at((0, -d / 2 - 0.02, 1.17)) for p in ([q.at((0.35, 0, 0)) for q in door] if open_ else door)]
    if open_:
        g += [box((0.66, 0.02, 1.78), "smooth", (0, -d / 2 - 0.004, 1.17), c="#0b1014", bevel=0)]
    g += [box((0.20, 0.03, 0.10), "smooth", (0, -d / 2 - 0.02, 0.17), c="#1b2226", bevel=0.006), *[box((0.022, 0.006, 0.014), f"smooth:glow={6 if (k + seed) % 3 else 1}", (-0.06 + k * 0.04, -d / 2 - 0.037, 0.17), c="#ff6a3a" if open_ or (seed + k) % 4 == 0 else "#69ffb0", bevel=0) for k in range(4)]]
    g += [pipe([(s * 0.25, 0.15, h - 0.08), (s * 0.25, 0.15, h + 0.35), (s * 0.25, 0.60, h + 0.42)], 0.05, "rubber", 8) for s in (-1, 1)]
    return Prop(g, [((w, d, h), (0, 0, h / 2), 0)])


@lru_cache(None)
def gurney(c="#7f8f88", messy=0):
    """Wheeled bed; the head end is at +X."""
    g = [box((1.90, 0.62, 0.05), "steel", (0, 0, 0.62), c="#8d979a", bevel=0.01), blob((1.84, 0.60, 0.15), "canvas", (0, 0, 0.71), e=(0.3, 0.25), seg=(16, 6), c=c), blob((0.38, 0.48, 0.13), "canvas", (0.68, 0.02, 0.81), e=(0.6, 0.6), seg=(10, 6), c=CHALK)]
    g += [cyl(0.018, 0.56, "steel", (x, y, 0.34), seg=8) for x in (-0.75, 0.75) for y in (-0.26, 0.26)] + [cyl(0.055, 0.03, "rubber", (x, y, 0.06), (90, 0, 0), seg=10) for x in (-0.75, 0.75) for y in (-0.26, 0.26)]
    g += [pipe([(-0.5, s * 0.34, 0.62), (-0.5, s * 0.34, 0.92), (0.45, s * 0.34, 0.92), (0.45, s * 0.34, 0.62)], 0.014, "steel", 6, 0.06) for s in ((1,) if messy else (-1, 1))] + [beam((-0.75, 0, 0.24), (0.75, 0, 0.24), 0.04, 0.03, "steel")]
    if messy:
        g += [sweep([(-0.3, -0.28, 0.78), (-0.25, -0.38, 0.6), (-0.1, -0.44, 0.3), (0.1, -0.6, 0.03)], rect(0.7, 0.02, 0.0), "canvas", c=CHALK, up=(1, 0, 0))]
    return Prop(g, [((1.9, 0.66, 0.85), (0, 0, 0.43), 0)], "fabric")


@lru_cache(None)
def iv():
    g = [cyl(0.012, 1.9, "steel", (0, 0, 1.0), seg=6), *[beam((0, 0, 0.09), (math.cos(a) * 0.28, math.sin(a) * 0.28, 0.05), 0.025, 0.02, "steel") for a in np.radians(np.arange(5) * 72)], pipe([(-0.14, 0, 1.88), (-0.12, 0, 1.94), (0.12, 0, 1.94), (0.14, 0, 1.88)], 0.008, "steel", 5, 0.03)]
    g += [blob((0.13, 0.05, 0.22), "smooth", (0.13, 0, 1.72), e=(0.6, 0.5), seg=(8, 6), c="#8c5148"), pipe([(0.13, 0, 1.6), (0.16, -0.05, 1.2), (0.05, -0.02, 0.95)], 0.005, "rubber", 4)]
    return Prop(g)


@lru_cache(None)
def labware(seed=0, w=1.8):
    """What stands on a bench: bottles, racks, a microscope, a centrifuge. Stands on z = 0."""
    r = np.random.default_rng(seed)
    g, x = [], -w / 2 + 0.15
    while x < w / 2 - 0.18:
        k = int(r.integers(5))
        y = r.normal() * 0.05
        if k == 0:
            g += [merge([box((0.16, 0.22, 0.03), "smooth", (0, 0, 0.015), c="#20262a", bevel=0.006), beam((0, 0.08, 0.03), (0, 0.05, 0.30), 0.05, 0.05, "smooth", "#2a3236"), cyl(0.024, 0.16, "steel", (0, -0.03, 0.33), (-35, 0, 0), seg=8), cyl(0.03, 0.06, "smooth", (0, 0.0, 0.20), seg=8, c=CHALK), box((0.12, 0.12, 0.012), "steel", (0, -0.01, 0.13), bevel=0.003)]).at((x, y, 0), (0, 0, float(r.normal() * 30)))]
            x += 0.30
        elif k == 1:
            g += [box((0.32, 0.30, 0.20), "smooth", (x + 0.05, y, 0.10), c=CHALK, bevel=0.03, seg=2), cyl(0.11, 0.05, "smooth", (x + 0.05, y, 0.22), seg=14, c="#4b585e", bevel=0.01), box((0.10, 0.006, 0.05), "smooth:glow=3", (x + 0.05, y - 0.153, 0.11), c="#7dffb4", bevel=0)]
            x += 0.46
        elif k == 2:
            g += [box((0.24, 0.10, 0.05), "smooth", (x + 0.05, y, 0.025), c="#2f5b5d", bevel=0.005)] + [cyl(0.010, 0.13, "smooth", (x - 0.04 + i * 0.03, y, 0.085), seg=6, c=("#7c2a22", "#a5832c", "#31503f")[int(r.integers(3))]) for i in range(7)]
            x += 0.34
        else:
            for i in range(int(r.integers(2, 5))):
                h, rr = r.uniform(0.10, 0.26), r.uniform(0.025, 0.05)
                px, py = x + r.uniform(-0.05, 0.16), y + r.uniform(-0.12, 0.12)
                g += [lathe([(rr, 0), (rr, h * 0.62), (rr * 0.4, h * 0.8), (rr * 0.4, h)], "smooth", (px, py, 0), seg=8, c=("#6b4a24", "#8fa9a4", "#7c8f5a", "#c9ccc4")[int(r.integers(4))])]
            x += 0.30
    return Prop(g)


@lru_cache(None)
def bench(w=2.4, seed=0, shelf_=True):
    """Laboratory island with cupboards, used from both sides."""
    d = 1.1
    g = [box((w, d, 0.05), "smooth", (0, 0, 0.90), c="#2b3236", bevel=0.008), box((w - 0.10, d - 0.16, 0.80), "panel", (0, 0, 0.46), c=PALE, bevel=0.008, drop="-z"), box((w - 0.16, d - 0.24, 0.08), "smooth", (0, 0, 0.04), c=DARK, bevel=0, drop="-z")]
    n = round(w / 0.6)
    for i in range(n):
        x = (i + 0.5) * (w - 0.12) / n - (w - 0.12) / 2
        g += [merge([box(((w - 0.12) / n - 0.02, 0.018, 0.70), "panel", (0, 0, 0.47), c=CHALK, bevel=0.005), box((0.02, 0.03, 0.14), "steel", (0.2, -0.02, 0.70), bevel=0.004)]).at((x, s * (d / 2 - 0.075), 0), (0, 0, 0 if s < 0 else 180)) for s in (-1, 1)]
    if shelf_:
        g += [box((0.04, 0.20, 0.62), "steel", (s * (w / 2 - 0.15), 0, 1.24), bevel=0.005) for s in (-1, 1)] + [box((w - 0.24, 0.24, 0.025), "steel", (0, 0, z), c="#98a2a5", bevel=0.004) for z in (1.26, 1.54)] + [labware(seed + 20, w - 0.4).geo.at((0, 0, 1.553), scale=0.8)]
    g += [labware(seed + s + 1, w * 0.9).geo.at((0, s * 0.34, 0.925), (0, 0, 0 if s < 0 else 180)) for s in (-1, 1)]
    return Prop(g, [((w, d, 1.0 if not shelf_ else 1.6), (0, 0, 0.5 if not shelf_ else 0.8), 0)])


@lru_cache(None)
def hood(seed=0):
    """Fume cupboard against a wall at y = +0.4."""
    g = [box((1.5, 0.78, 0.86), "panel", (0, 0, 0.45), c=PALE, bevel=0.012), box((1.5, 0.80, 0.05), "smooth", (0, 0, 0.90), c="#2b3236", bevel=0.008), *[box((0.07, 0.78, 1.36), "panel", (s * 0.715, 0, 1.60), c=CHALK, bevel=0.01) for s in (-1, 1)], box((1.5, 0.06, 1.36), "panel", (0, 0.36, 1.60), c=PALE, bevel=0.0), box((1.5, 0.78, 0.16), "panel", (0, 0, 2.34), c=CHALK, bevel=0.02)]
    g += [box((1.30, 0.03, 0.03), "smooth:glow=14", (0, -0.20, 2.235), c="#e4fff2", bevel=0), box((1.36, 0.03, 0.05), "steel", (0, -0.36, 1.62), bevel=0.004), labware(seed, 1.2).geo.at((0, 0.02, 0.925)), box((0.4, 0.34, 0.9), "panel", (0.2, 0.15, 2.85), c="#8b9192", bevel=0.01)]
    return Prop(g, [((1.5, 0.78, 2.42), (0, 0, 1.21), 0)])


@lru_cache(None)
def console(w=1.8, c="#3a464b", seed=0):
    """Standing control desk; screens go on the slope from the level. Operator stands at -Y."""
    r = np.random.default_rng(seed)
    g = [prism([(-0.42, 0), (0.42, 0), (0.42, 1.32), (0.28, 1.36), (0.06, 0.98), (-0.42, 0.84)], w, "paint", c=c, axis="x", bevel=0.015), *[box((0.04, 0.88, 1.38), "steel", (s * (w / 2 + 0.01), 0.0, 0.68), c="#242b2e", bevel=0.01) for s in (-1, 1)]]
    u = math.degrees(math.atan2(0.14, 0.48))
    for i in range(int(w / 0.10) - 1):
        for k in range(4):
            if r.random() < 0.62:
                lit = r.random() < 0.22
                g.append(box((0.045, 0.03, 0.016), "smooth:glow=5" if lit else "smooth", (-w / 2 + 0.11 + i * 0.10, -0.36 + k * 0.10, 0.868 + k * 0.0292), (u, 0, 0), c=("#ff6a3a", "#69ffb0", "#ffcf5a")[int(r.integers(3))] if lit else ("#5d686c", "#a5aca8", "#7a2c20")[int(r.integers(3))], bevel=0.003))
    return Prop(g, [((w, 0.84, 1.3), (0, 0, 0.65), 0)])


@lru_cache(None)
def pump(c="#2f5b5d"):
    """Coolant pump with its motor, along X."""
    g = [box((1.9, 0.72, 0.16), "concrete", (0, 0, 0.08), bevel=0.02, drop="-z"), cyl(0.27, 0.86, "paint", (-0.42, 0, 0.52), (0, 90, 0), seg=18, c=c, bevel=0.03, bseg=2), *[box((0.80, 0.02, 0.05), "paint", (-0.42, math.cos(a) * 0.285, 0.52 + math.sin(a) * 0.285), (math.degrees(a) + 90, 0, 0), c=c, bevel=0) for a in np.radians(np.arange(0, 360, 30))], cyl(0.06, 0.34, "steel", (0.16, 0, 0.52), (0, 90, 0), seg=10)]
    g += [cyl(0.36, 0.26, "paint", (0.52, 0, 0.52), (0, 90, 0), seg=22, c="#7d8a8c", bevel=0.05, bseg=2), cyl(0.15, 0.30, "paint", (0.78, 0, 0.52), (0, 90, 0), seg=14, c="#7d8a8c"), cyl(0.23, 0.04, "steel", (0.94, 0, 0.52), (0, 90, 0), seg=14), pipe([(0.52, -0.20, 0.72), (0.52, -0.20, 1.5), (0.52, 0.3, 1.9), (0.52, 0.9, 1.9)], 0.12, "paint", 10, 0.3, 5, c="#7d8a8c"), cyl(0.19, 0.05, "steel", (0.52, -0.20, 1.1), seg=14)]
    g += [cyl(0.10, 0.03, "smooth", (0.52, -0.34, 1.32), (90, 0, 0), seg=14, c=CHALK), box((0.26, 0.20, 0.22), "paint", (-0.42, 0, 0.90), c="#3a464b", bevel=0.015), *[box((0.12, 0.60, 0.20), "steel", (x, 0, 0.25), c="#39444a", bevel=0.01) for x in (-0.72, -0.12, 0.52)]]
    return Prop(g, [((1.9, 0.74, 1.05), (0, 0, 0.52), 0)])


@lru_cache(None)
def transformer(c="#55645f"):
    """Oil-cooled transformer with radiator fins and bushings."""
    g = [box((1.5, 0.80, 1.45), "paint", (0, 0, 0.88), c=c, bevel=0.03, seg=2), box((1.7, 0.95, 0.16), "steel", (0, 0, 0.08), c="#2f3739", bevel=0.01, drop="-z"), box((1.56, 0.86, 0.06), "paint", (0, 0, 1.63), c=c, bevel=0.01), cyl(0.15, 1.0, "paint", (0.1, 0.18, 1.98), (0, 90, 0), seg=14, c=c, bevel=0.03)]
    g += [box((0.035, 0.24, 1.05), "paint", (-0.62 + k * 0.138, s * 0.51, 0.90), c=c, bevel=0.0) for k in range(10) for s in (-1, 1)]
    for x in (-0.5, -0.1, 0.3):
        g += [lathe([(0.06, 1.66)] + [(0.045 + 0.035 * (k % 2), 1.68 + k * 0.045) for k in range(9)] + [(0.02, 2.10), (0.0, 2.16)], "smooth", (x, -0.18, 0), seg=10, c="#6a3526"), pipe([(x, -0.18, 2.14), (x, -0.16, 2.5), (x, 0.5, 2.75)], 0.018, "rubber", 5, 0.2)]
    return Prop(g, [((1.6, 1.3, 2.1), (0, 0, 1.05), 0)])


@lru_cache(None)
def decon(w=2.4, h=2.6):
    """Spray arch standing in a passage that runs along Y."""
    g = [box((0.14, 0.30, h), "panel", (s * (w / 2 - 0.07), 0, h / 2), c=CHALK, bevel=0.02) for s in (-1, 1)] + [box((w, 0.30, 0.14), "panel", (0, 0, h - 0.07), c=CHALK, bevel=0.02)]
    g += [cyl(0.03, 0.06, "steel", (s * (w / 2 - 0.16), 0, z), (0, 90, 0), seg=8) for s in (-1, 1) for z in (0.5, 1.0, 1.5, 2.0)] + [box((0.012, 0.03, h - 0.5), "smooth:glow=9", (s * (w / 2 - 0.145), 0.11, h / 2), c="#8ff5ea", bevel=0) for s in (-1, 1)]
    return Prop(g, [((0.14, 0.3, h), (s * (w / 2 - 0.07), 0, h / 2), 0) for s in (-1, 1)])


def bars(w, h=2.9, gap=0.13, door=None):
    """Cell front along X. door: (centre, width) leaves an opening."""
    xs = [x for x in np.arange(-w / 2 + gap / 2, w / 2, gap) if not door or abs(x - door[0]) > door[1] / 2]
    g = [cyl(0.014, h, "paint", (x, 0, h / 2), seg=6, c="#56625f", caps=False) for x in xs]
    spans = [(-w / 2, w / 2)] if not door else [(-w / 2, door[0] - door[1] / 2), (door[0] + door[1] / 2, w / 2)]
    for a, b in spans:
        if b - a > 0.05:
            g += [box((b - a, 0.05, 0.06), "paint", ((a + b) / 2, 0, z), c="#4a5552", bevel=0.005) for z in (0.03, 1.1, 2.15)]
    g += [box((w, 0.07, 0.08), "paint", (0, 0, h - 0.04), c="#4a5552", bevel=0.005)]
    if door:
        g += [box((0.07, 0.09, h), "paint", (door[0] + s * door[1] / 2, 0, h / 2), c="#4a5552", bevel=0.008) for s in (-1, 1)]
    return Prop(g, [((b - a, 0.06, h), ((a + b) / 2, 0, h / 2), 0) for a, b in spans if b - a > 0.05])


@lru_cache(None)
def rubble(seed=0, w=2.2, h=1.5):
    """Collapsed concrete with bent reinforcement."""
    r = np.random.default_rng(seed)
    g = [blob((w * 1.1, w * 0.9, h * 0.8), "dirt", (0, 0.1, 0.02), e=(1, 1), seg=(16, 7), noise=0.09, seed=seed, c="#5b5a55")]
    for k in range(20):
        a, q = r.uniform(0, 6.28), r.uniform(0, 1) ** 0.6
        z = h * 0.42 * (1 - q) + 0.05
        s = r.uniform(0.18, 0.55) * (1.25 - q * 0.6)
        g.append(box((s * r.uniform(0.8, 1.6), s, s * r.uniform(0.35, 0.7)), "concrete", (math.cos(a) * w * 0.55 * q, math.sin(a) * w * 0.45 * q, z), tuple(r.uniform(-40, 40, 3)), bevel=0.02, tint=float(r.uniform(0.75, 1.05))))
    for k in range(7):
        x, y = r.uniform(-w * 0.35, w * 0.35), r.uniform(-w * 0.2, w * 0.3)
        g.append(pipe([(x, y, 0.2), (x + r.normal() * 0.1, y, h * 0.6), (x + r.normal() * 0.35, y - 0.25, h * r.uniform(0.7, 1.1))], 0.010, "rust", 5, 0.15, 3))
    return Prop(g, [((w * 0.95, w * 0.7, h * 0.55), (0, 0.05, h * 0.27), 0)], "concrete")


@lru_cache(None)
def lift(w=2.6, h=2.5):
    """Closed lift doors in a deep portal; the wall is at y = 0."""
    g = [box((0.28, 0.34, h + 0.28), "steel", (s * (w / 2 + 0.14), -0.05, (h + 0.28) / 2), c="#6d787c", bevel=0.02) for s in (-1, 1)] + [box((w + 0.56, 0.34, 0.34), "steel", (0, -0.05, h + 0.17), c="#6d787c", bevel=0.02)]
    g += [box((w / 2 - 0.01, 0.06, h), "panel", (s * w / 4, 0.02, h / 2), c="#7b878b", bevel=0.006) for s in (-1, 1)] + [box((w / 2 - 0.2, 0.02, 0.9), "panel", (s * w / 4, -0.02, z), c="#8c989c", bevel=0.015) for s in (-1, 1) for z in (0.62, 1.78)]
    g += [box((0.46, 0.03, 0.20), "smooth", (0, -0.235, h + 0.17), c="#121619", bevel=0.006), box((0.20, 0.06, 0.34), "smooth", (w / 2 + 0.14, -0.24, 1.25), c="#22292c", bevel=0.01), cyl(0.03, 0.02, "smooth:glow=8", (w / 2 + 0.14, -0.275, 1.31), (90, 0, 0), seg=10, c="#ff5a3a")]
    return Prop(g, [((w + 0.56, 0.3, h), (0, 0.0, h / 2), 0)])


@lru_cache(None)
def frame(w=2.4, h=2.6, d=0.5):
    """Armoured surround for a shutter; the wall plane is y = 0."""
    g = [box((0.20, d, h + 0.1), "steel", (s * (w / 2 + 0.06), 0, (h + 0.1) / 2), c="#4a555a", bevel=0.02, drop="-z") for s in (-1, 1)]
    return Prop(g)


@lru_cache(None)
def bodybag(seed=0):
    g = [blob((1.85, 0.56, 0.30), "rubber", (0, 0, 0.13), e=(0.75, 0.6), seg=(18, 8), noise=0.03, seed=seed, c="#171b1e"), box((1.5, 0.012, 0.012), "steel", (0, 0, 0.285), bevel=0)]
    return Prop(g, [((1.7, 0.5, 0.25), (0, 0, 0.12), 0)], "fabric")


@lru_cache(None)
def restraint():
    """Upright frame with cuffs, torn open."""
    g = [box((1.7, 1.5, 0.14), "steel", (0, 0, 0.07), c="#4a555a", bevel=0.02, drop="-z"), *[box((0.16, 0.16, 2.9), "paint", (s * 0.72, 0.3, 1.55), c="#5a676c", bevel=0.02) for s in (-1, 1)], box((1.75, 0.16, 0.18), "paint", (0, 0.3, 2.95), c="#5a676c", bevel=0.02), box((0.5, 0.10, 1.5), "canvas", (0, 0.32, 1.5), (-4, 0, 0), c="#3a3f3c", bevel=0.03)]
    for s in (-1, 1):
        for z, bend in ((1.95, 0.5), (0.55, 0.2)):
            g += [pipe([(s * 0.64, 0.3, z), (s * 0.45, 0.15, z + bend * 0.2), (s * 0.30, -0.15, z - bend * 0.4)], 0.035, "steel", 6, 0.1, 3, c="#8b9497"), lathe([(0.10, -0.04), (0.125, -0.04), (0.125, 0.04), (0.10, 0.04), (0.10, -0.04)], "steel", (s * 0.28, -0.2, z - bend * 0.45), (70, 20 * s, 0), seg=12, arc=250, c="#9aa3a6")]
    return Prop(g, [((1.7, 0.6, 2.9), (0, 0.3, 1.45), 0)])


@lru_cache(None)
def nitrogen(h=3.3):
    """Frosted storage vessel for the cold rooms."""
    g = [lathe([(0.0, 0.34), (0.45, 0.38), (0.66, 0.55), (0.70, 0.85), (0.70, h - 0.5), (0.60, h - 0.18), (0.30, h), (0, h)], "snow", seg=22, c="#c3d4da"), *[box((0.10, 0.10, 0.62), "steel", (math.cos(a) * 0.52, math.sin(a) * 0.52, 0.31), (0, 0, math.degrees(a)), c="#5d696e", bevel=0.01) for a in np.radians([45, 135, 225, 315])], _ring(0.70, 0.03, 1.1, 0.10, "paint", "#2d5f86", 22), _ring(0.70, 0.03, h - 0.75, 0.10, "paint", "#2d5f86", 22)]
    g += [pipe([(0, 0, h - 0.05), (0, 0, h + 0.35), (0, 0.9, h + 0.35)], 0.06, "snow", 8, 0.2), cyl(0.10, 0.05, "smooth", (0, -0.72, 1.55), (90, 0, 0), seg=14, c=CHALK), pipe([(0.25, -0.66, 1.2), (0.25, -0.82, 1.2), (0.25, -0.82, 0.3), (0.25, -0.4, 0.2)], 0.03, "steel", 6, 0.08), cyl(0.07, 0.03, "paint", (0.25, -0.90, 1.0), (90, 0, 0), seg=10, c=RED)]
    return Prop(g, [((1.3, 1.3, h), (0, 0, h / 2), 0)])


@lru_cache(None)
def folding(c="#6f8a80", seed=0):
    """Three-part hospital screen."""
    r = np.random.default_rng(seed)
    g, sol, x, y, a = [], [], -0.95, 0.0, 0.0
    for k in range(3):
        a = (18, -24, 16)[k] + r.normal() * 5
        dx, dy = math.cos(math.radians(a)) * 0.68, math.sin(math.radians(a)) * 0.68
        cx, cy = x + dx / 2, y + dy / 2
        g += [box((0.64, 0.012, 1.30), "canvas", (cx, cy, 1.05), (0, 0, a), c=c, bevel=0), *[cyl(0.014, 1.75, "steel", (px, py, 0.9), seg=6) for px, py in ((x, y), (x + dx, y + dy))], beam((x, y, 1.74), (x + dx, y + dy, 1.74), 0.022, 0.022, "steel"), beam((x, y, 0.38), (x + dx, y + dy, 0.38), 0.022, 0.022, "steel")]
        sol.append(((0.68, 0.06, 1.75), (cx, cy, 0.875), a))
        x, y = x + dx, y + dy
    return Prop(g, sol, "fabric")


@lru_cache(None)
def counter(w=3.0, d=1.6, c="#3d4f52"):
    """Reception or nurses' station: a U open to +Y."""
    g, sol = [], []
    for size, loc in (((w, 0.55, 1.06), (0, -d / 2 + 0.275, 0.53)), ((0.55, d - 0.55, 1.06), (-w / 2 + 0.275, 0.275, 0.53)), ((0.55, d - 0.55, 1.06), (w / 2 - 0.275, 0.275, 0.53))):
        g += [box((size[0] - 0.05, size[1] - 0.05, size[2]), "panel", loc, c=c, bevel=0.012, drop="-z"), box((size[0], size[1], 0.05), "smooth", (loc[0], loc[1], 1.085), c="#1f2528", bevel=0.01), box((size[0] - 0.02, size[1] - 0.02, 0.09), "smooth", (loc[0], loc[1], 0.045), c=DARK, bevel=0, drop="-z")]
        sol.append(((size[0], size[1], 1.1), (loc[0], loc[1], 0.55), 0))
    g += [box((w - 0.3, 0.012, 0.03), "smooth:glow=6", (0, -d / 2 + 0.016, 0.90), c="#ffb46a", bevel=0)]
    return Prop(g, sol, "wood")


@lru_cache(None)
def surgical():
    """Theatre lamp hanging from the ceiling at z = 0, three heads pointing down."""
    g = [cyl(0.13, 0.06, "smooth", (0, 0, -0.03), seg=14, c=CHALK), cyl(0.03, 0.9, "steel", (0, 0, -0.45), seg=8)]
    for a in (20, 150, 265):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        g += [pipe([(0, 0, -0.85), (c * 0.5, s * 0.5, -0.85), (c * 0.75, s * 0.75, -1.05)], 0.022, "steel", 6, 0.1), lathe([(0.0, -0.06), (0.20, -0.055), (0.22, 0.0), (0.12, 0.08), (0, 0.10)], "smooth", (c * 0.78, s * 0.78, -1.12), seg=16, c=CHALK), cyl(0.17, 0.012, "smooth:glow=24", (c * 0.78, s * 0.78, -1.185), seg=14, c="#f2fbff")]
    return Prop(g)


def chamber(h=4.2, light="#ff7a2e"):
    """The broken vessel that held Subject Zero. Front -Y; radius 1.5 m."""
    g = [lathe([(1.75, 0), (1.75, 0.16), (1.58, 0.20), (1.58, 0.62), (1.40, 0.70), (0, 0.72)], "steel", seg=32, c="#465157"), lathe([(0, h - 0.7), (1.40, h - 0.7), (1.58, h - 0.6), (1.58, h - 0.15), (1.2, h), (0, h)], "steel", seg=32, c="#465157"), cyl(1.15, 0.02, "smooth:glow=2.2", (0, 0, 0.735), seg=28, c=light), cyl(1.0, 0.02, "smooth:glow=1.6", (0, 0, h - 0.71), seg=28, c=light)]
    for a in (15, 60, 120, 165, 205, 335):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        g += [box((0.16, 0.10, h - 1.3), "paint", (c * 1.42, s * 1.42, h / 2), (0, 0, a), c="#5d6a6f", bevel=0.015)]
    r = np.random.default_rng(4)
    for k in range(30):  # teeth of armoured glass left in the frame, and shards in front of it
        a = math.radians(200 + k * 140 / 30)
        q = r.uniform(0.15, 0.7)
        g.append(box((0.17, 0.02, q), "smooth:glow=0.05", (math.cos(a) * 1.30, math.sin(a) * 1.30, 0.72 + q / 2), (r.uniform(-12, 12), r.uniform(-14, 14), math.degrees(a) + 90), c="#7f9a97", bevel=0, taper=(0.15, 1)))
    for k in range(16):
        g.append(box((r.uniform(0.08, 0.3), r.uniform(0.05, 0.16), 0.02), "smooth:glow=0.1", (r.normal() * 0.9, -1.9 - abs(r.normal()) * 0.8, 0.012), (0, 0, r.uniform(0, 180)), c="#a9c8c4", bevel=0))
    for s in (-1, 1):  # torn restraint arms and supply hoses
        g += [pipe([(s * 1.1, 0.6, 2.9), (s * 0.7, 0.2, 2.5), (s * 0.55, -0.5, 1.9), (s * 0.9, -0.9, 1.5)], 0.06, "steel", 8, 0.3, 4, c="#8b9497"), lathe([(0.15, -0.06), (0.19, -0.06), (0.19, 0.06), (0.15, 0.06), (0.15, -0.06)], "steel", (s * 0.95, -1.0, 1.42), (60, 30 * s, 0), seg=14, arc=230, c="#9aa3a6"), pipe([(s * 0.8, 1.2, h - 0.1), (s * 0.8, 1.4, h + 0.7), (s * 0.8, 1.9, h + 0.9)], 0.12, "rubber", 8, 0.3)]
    return Prop(g, [((2.5, 2.5, h), (0, 0, h / 2), 0), ((2.5, 2.5, h), (0, 0, h / 2), 45)])


@lru_cache(None)
def breach(seed=0, r0=0.75):
    """Where something dug itself out of the floor: lifted slabs around loose earth. Low enough to walk over."""
    r = np.random.default_rng(seed)
    g = [blob((r0 * 2.0, r0 * 1.8, 0.16), "dirt", (0, 0, 0.0), e=(1, 1), seg=(14, 5), noise=0.05, seed=seed, c="#3a322a")]
    for k in range(9):
        a = math.radians(k * 40 + r.uniform(-10, 10))
        q = r0 * r.uniform(0.95, 1.15)
        g.append(box((r.uniform(0.34, 0.55), r.uniform(0.28, 0.42), 0.07), "concrete", (math.cos(a) * q, math.sin(a) * q, 0.07), (0, -r.uniform(10, 24), math.degrees(a) + r.uniform(-14, 14)), bevel=0.008, tint=0.8))
    for k in range(7):
        a, q = r.uniform(0, 6.28), r0 * r.uniform(1.15, 1.9)
        g.append(box(tuple(r.uniform(0.05, 0.16, 3)), "concrete", (math.cos(a) * q, math.sin(a) * q, 0.04), tuple(r.uniform(0, 90, 3)), bevel=0.01, tint=0.85))
    return Prop(g)


@lru_cache(None)
def seats(n=4, c="#39464a"):
    """Waiting-room bench."""
    w = n * 0.56
    g = [box((w, 0.06, 0.06), "steel", (0, 0.02, 0.34), bevel=0.006)] + [box((0.05, 0.5, 0.05), "steel", (s * (w / 2 - 0.2), 0, 0.03), bevel=0.005) for s in (-1, 1)] + [box((0.05, 0.05, 0.3), "steel", (s * (w / 2 - 0.2), 0.02, 0.18), bevel=0.005) for s in (-1, 1)]
    for i in range(n):
        x = (i - (n - 1) / 2) * 0.56
        g += [box((0.50, 0.46, 0.05), "smooth", (x, -0.02, 0.42), c=c, bevel=0.02, seg=2), box((0.50, 0.05, 0.42), "smooth", (x, 0.24, 0.68), (-12, 0, 0), c=c, bevel=0.02, seg=2)]
    return Prop(g, [((w, 0.5, 0.45), (0, 0, 0.23), 0), ((w, 0.10, 0.9), (0, 0.24, 0.45), 0)], "metal")
