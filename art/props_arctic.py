"""Prop kit for polar stations: tracked carrier, snowmobile, dish and search antennas, radome, fuel tanks, sled, mast, tent, rocks.
Same conventions as props.py."""
from props import *
from modlib import _emit

SIGNAL, BONE, ICE = "#b04a1e", "#b9b8ae", "#c9d6dd"


def _belt(path, w, mat="rubber", t=0.05, gap=0.24, c=None):
    """Track belt with grousers around a closed side outline [(x, z)]."""
    pts = [(x, 0.0, z) for x, z in path]
    g = [sweep(pts, rect(t, w), mat, up=(0, 1, 0.001), loop=True, c=c)]
    q = np.array(path + path[:1], float)
    seg = np.linalg.norm(np.diff(q, axis=0), axis=1)
    run = np.concatenate([[0], np.cumsum(seg)])
    mid = q[:-1].mean(0)
    for s in np.arange(0, run[-1] - gap * 0.5, run[-1] / round(run[-1] / gap)):
        i = min(int(np.searchsorted(run, s, side="right")) - 1, len(seg) - 1)
        p = q[i] + (q[i + 1] - q[i]) * (s - run[i]) / seg[i]
        d = (q[i + 1] - q[i]) / seg[i]
        n = np.array([d[1], -d[0]])
        if np.dot(n, p - mid) < 0:
            n = -n
        p = p + n * (t / 2 + 0.018)
        g.append(box((0.045, w * 1.04, 0.045), "steel", (p[0], 0, p[1]), (0, -math.degrees(math.atan2(d[1], d[0])), 0), bevel=0, c="#3a3e41"))
    return merge(g)


@lru_cache(None)
def snowcat(c=SIGNAL, blade=True):
    """Tracked snow carrier, nose at -X: two-person cab, passenger box, dozer blade. An original design."""
    dk = "#22272a"
    path = [(-1.85, 0.05), (1.85, 0.05), (2.72, 0.52), (2.86, 0.78), (2.74, 1.02), (2.5, 1.10), (-2.5, 1.10), (-2.74, 1.02), (-2.86, 0.78), (-2.72, 0.52)]
    belt = _belt(path, 0.82)
    g = []
    for s in (-1, 1):
        y = s * 1.02
        g.append(belt.at((0, y, 0)))
        for x, r in ((-2.45, 0.30), (2.45, 0.30), *((-1.62 + k * 0.81, 0.33) for k in range(5))):
            z = 0.78 if abs(x) > 2 else 0.41
            g += [cyl(r, 0.5, "rubber", (x, y, z), (90, 0, 0), seg=16, bevel=0.02), lathe([(0, 0.27), (0.07, 0.27), (0.09, 0.255), (r * 0.7, 0.24), (r * 0.78, 0.255), (r * 0.8, 0.24)], "paint", (x, y, z), (90 if s < 0 else -90, 0, 0), seg=14, c="#565b55")]
        g.append(box((5.5, 0.98, 0.05), "paint", (0, y, 1.20), c=dk, bevel=0.01))
        g += [box((0.5, 0.96, 0.04), "paint", (sx * 2.92, y, 1.06), (0, sx * 32, 0), c=dk, bevel=0.008) for sx in (-1, 1)]
    g += [box((4.9, 1.14, 0.5), "paint", (0, 0, 0.92), c=dk, bevel=0.03)]
    # cab
    cab = [(-2.95, 1.22), (-2.95, 1.72), (-2.86, 1.84), (-2.52, 2.84), (-2.36, 2.96), (-0.62, 2.96), (-0.52, 2.86), (-0.52, 1.22)]
    g.append(prism(cab, 2.24, "paint", axis="y", bevel=0.06, seg=2, c=c))
    g += [box((0.03, 0.98, 0.80), "smooth", (-2.716, s * 0.53, 2.33), (0, 18.8, 0), c="#0a0f12", bevel=0.01) for s in (-1, 1)]
    for s in (-1, 1):
        g += [prism([(-2.50, 1.95), (-1.78, 1.95), (-1.78, 2.66), (-2.28, 2.66)], 0.02, "smooth", axis="y", c="#0a0f12").at((0, s * 1.122, 0)), box((0.80, 0.02, 0.71), "smooth", (-1.20, s * 1.122, 2.305), c="#0a0f12", bevel=0.01),
              box((1.02, 0.025, 1.56), "paint", (-1.20, s * 1.118, 2.0), c=c, bevel=0.01), box((0.15, 0.05, 0.035), "smooth", (-0.84, s * 1.145, 1.84), c=dk, bevel=0.008), box((0.40, 0.30, 0.04), "treadplate", (-1.2, s * 1.56, 0.86), bevel=0.006)]
        g += [pipe([(-2.5, s * 1.12, 2.2), (-2.66, s * 1.38, 2.2), (-2.66, s * 1.38, 2.32)], 0.014, "steel", 6, 0.05, 2), box((0.05, 0.18, 0.34), "smooth", (-2.66, s * 1.38, 2.42), c=dk, bevel=0.015)]
        g += [cyl(0.10, 0.05, "smooth:glow=1.2", (-2.97, s * 0.78, 1.52), (0, 90, 0), seg=14, c="#ffe9c4", bevel=0.01), lathe([(0.10, -0.03), (0.125, -0.03), (0.125, 0.04), (0.10, 0.04)], "paint", (-2.97, s * 0.78, 1.52), (0, 90, 0), seg=14, c=dk)]
    g += [box((0.04, 0.9, 0.34), "paint", (-2.97, 0, 1.50), c=dk, bevel=0.01)] + [box((0.03, 0.84, 0.03), "paint", (-3.0, 0, 1.39 + k * 0.075), c=c, bevel=0.004) for k in range(4)]
    # passenger box
    g += [box((3.16, 2.34, 1.72), "paint", (1.16, 0, 2.08), c=c, bevel=0.10, seg=2), box((3.18, 2.36, 0.16), "paint", (1.16, 0, 1.62), c=WHITE, bevel=0.01), box((0.16, 1.5, 1.2), "rubber", (-0.46, 0, 2.0), bevel=0.02)]
    for s in (-1, 1):
        for k in range(3):
            x = 0.28 + k * 0.88
            g += [box((0.56, 0.02, 0.46), "smooth", (x, s * 1.174, 2.34), c="#0a0f12", bevel=0.01), box((0.64, 0.015, 0.54), "rubber", (x, s * 1.170, 2.34), bevel=0.01)]
        g.append(pipe([(-0.3, s * 0.98, 2.96), (-0.3, s * 0.98, 3.14), (2.6, s * 0.98, 3.14), (2.6, s * 0.98, 2.96)], 0.022, "steel", 8, 0.06, 3))
    g += [rod((x, -0.98, 3.14), (x, 0.98, 3.14), 0.018, "steel") for x in (0.1, 0.9, 1.7, 2.4)]
    g += [box((0.9, 0.55, 0.36), "paint", (0.6, 0.3, 3.34), c=OLIVE, bevel=0.03), box((1.0, 0.8, 0.26), "canvas", (1.9, -0.1, 3.29), c="#6d6a52", bevel=0.06, seg=2)] + [cyl(0.045, 1.5, "planks", (1.2, -0.72 + k * 0.1, 3.20), (0, 90, 0), seg=8, c="#a8906c") for k in range(3)]
    g += [box((0.03, 0.92, 1.42), "paint", (2.755, 0, 2.05), c=c, bevel=0.01), box((0.02, 0.5, 0.4), "smooth", (2.775, 0, 2.42), c="#0a0f12", bevel=0.01), box((0.05, 0.04, 0.16), "smooth", (2.79, 0.36, 2.0), c=dk, bevel=0.01), box((0.34, 1.1, 0.05), "treadplate", (2.95, 0, 1.02), bevel=0.008)]
    g += [box((0.04, 0.14, 0.10), "smooth:glow=0.8", (2.76, s * 0.95, 1.46), c="#a51f12", bevel=0.008) for s in (-1, 1)]
    g += [box((0.14, 0.22, 0.16), "paint", (-2.2, y, 3.05), c=dk, bevel=0.02) for y in (-0.75, -0.25, 0.25, 0.75)] + [box((0.015, 0.18, 0.12), "smooth:glow=1.5", (-2.275, y, 3.05), c="#fff0d2", bevel=0.005) for y in (-0.75, -0.25, 0.25, 0.75)]
    g += [cyl(0.05, 1.3, "rust", (-0.44, -0.92, 2.55), seg=10), cyl(0.085, 0.6, "steel", (-0.44, -0.92, 2.2), seg=12, c="#4f5456"), rod((2.3, 0.9, 2.9), (2.3, 0.9, 5.0), 0.008, "steel"), beacon("#ff8a1f").geo.at((-1.0, 0.6, 2.96), (0, 0, 0), 0.9)]
    sol = [((5.7, 2.9, 1.22), (0, 0, 0.61), 0), ((2.35, 2.24, 1.8), (-1.7, 0, 2.06), 0), ((3.2, 2.34, 2.2), (1.16, 0, 2.3), 0)]
    if blade:
        arc = [(-3.62 - 0.16 * math.sin(a), 0.14 + 0.86 * (1 - math.cos(a)) / 2) for a in np.linspace(0, math.pi, 7)]
        sec = arc + [(x + 0.05, z) for x, z in arc[::-1]]
        g += [prism(sec, 3.1, "steel", axis="y", c="#8a8f8f"), box((0.06, 3.14, 0.08), "steel", (-3.60, 0, 0.11), c="#5b5f60", bevel=0.01)] + [prism(sec, 0.05, "paint", axis="y", c=c).at((0, s * 1.56, 0)) for s in (-1, 1)]
        g += [beam((-3.56, s * 0.62, 0.45), (-2.3, s * 0.42, 0.82), 0.12, 0.14, "paint", dk) for s in (-1, 1)] + [cyl(0.05, 0.9, "steel", (-3.05, s * 0.3, 0.92), (0, 62, 0), seg=10) for s in (-1, 1)]
        sol.append(((0.22, 3.1, 0.95), (-3.66, 0, 0.55), 0))
    return Prop(g, sol)


@lru_cache(None)
def snowmobile(c="#2c3c4c", stripe="#b9b8ae"):
    """Two-seat snow scooter, nose at -X."""
    dk = "#1c2023"
    path = [(-0.05, 0.03), (1.15, 0.03), (1.42, 0.20), (1.38, 0.36), (1.2, 0.40), (-0.1, 0.40), (-0.36, 0.34), (-0.40, 0.22)]
    g = [_belt(path, 0.40, t=0.035, gap=0.13)]
    g += [cyl(0.11, 0.32, "rubber", (x, 0, 0.15 if x < 1.2 else 0.22), (90, 0, 0), seg=10) for x in (0.1, 0.45, 0.8, 1.2)]
    body = [(-1.22, 0.42), (-1.30, 0.55), (-1.12, 0.74), (-0.72, 0.90), (-0.40, 0.95), (-0.20, 0.84), (0.05, 0.72), (1.20, 0.66), (1.42, 0.52), (1.38, 0.40), (-0.2, 0.36), (-0.9, 0.32)]
    g += [prism(body, 0.56, "paint", axis="y", bevel=0.07, seg=2, c=c), prism([(-1.20, 0.52), (-1.02, 0.70), (-0.66, 0.83), (-0.42, 0.87), (-0.3, 0.76), (-0.8, 0.58)], 0.60, "paint", axis="y", bevel=0.02, c=stripe)]
    g += [prism([(0.0, 0.70), (0.02, 0.82), (0.12, 0.87), (0.95, 0.84), (1.05, 0.95), (1.22, 0.94), (1.28, 0.66)], 0.36, "rubber", axis="y", bevel=0.04, seg=2)]
    ws = [(-0.62, 0.90), (-0.38, 1.22), (-0.35, 1.22), (-0.55, 0.90)]
    g += [prism(ws, 0.52, "smooth", axis="y", bevel=0.01, c="#11181c")]
    g += [pipe([(-0.24, -0.36, 1.02), (-0.30, -0.12, 1.0), (-0.30, 0.12, 1.0), (-0.24, 0.36, 1.02)], 0.016, "steel", 8, 0.06, 3), *[cyl(0.024, 0.12, "rubber", (-0.235, s * 0.35, 1.02), (84 * s, 0, 8), seg=10) for s in (-1, 1)], pipe([(-0.5, 0, 0.86), (-0.30, 0, 1.0)], 0.022, "paint", 8, c=dk)]
    for s in (-1, 1):
        y = s * 0.44
        g += [sweep([(-1.62, y, 0.30), (-1.50, y, 0.12), (-1.30, y, 0.035), (-0.42, y, 0.035), (-0.34, y, 0.07)], rect(0.022, 0.14), "smooth", c=dk, up=(0, 1, 0.001)), pipe([(-1.56, y, 0.20), (-1.36, y, 0.30), (-1.2, y, 0.06)], 0.012, "steel", 6, 0.05, 2), pipe([(-0.90, s * 0.22, 0.42), (-0.90, y, 0.30), (-0.90, y, 0.05)], 0.024, "steel", 8, 0.05, 2), cyl(0.045, 0.3, "paint", (-0.86, s * 0.34, 0.34), (s * 38, 0, 0), seg=10, c="#a5832c")]
        g += [box((0.10, 0.13, 0.07), "smooth:glow=1.0", (-1.17, s * 0.13, 0.66), (0, -32, 0), c="#ffe9c4", bevel=0.02), box((1.25, 0.16, 0.03), "treadplate", (0.42, s * 0.34, 0.34), bevel=0.008)]
    g += [pipe([(0.9, -0.2, 0.9), (1.36, -0.2, 0.98), (1.36, 0.2, 0.98), (0.9, 0.2, 0.9)], 0.014, "steel", 6, 0.05, 2), box((0.03, 0.3, 0.05), "smooth:glow=0.6", (1.40, 0, 0.62), c="#a51f12", bevel=0.01), box((0.42, 0.34, 0.26), "paint", (1.28, 0, 1.12), c=OLIVE, bevel=0.03)]
    return Prop(g, [((2.7, 0.62, 0.85), (0.05, 0, 0.44), 0), ((0.5, 1.0, 0.3), (-0.95, 0, 0.16), 0)])


@lru_cache(None)
def dish(R=5.0, tilt=42.0, h=5.4, c="#c3c6c0"):
    """Steerable parabolic antenna. Looks along -Y, raised by `tilt` degrees; the axis is at height h. Stands on its own concrete foot."""
    f = 0.42 * 2 * R
    prof = [(r, r * r / (4 * f)) for r in np.linspace(0, R, 9)]
    dk = "#4d565a"
    bowl = [lathe(prof[::-1], "panel", seg=40, c=c), lathe([(r, z - 0.07) for r, z in prof], "panel", seg=40, c="#8b9192"), lathe([(R, prof[-1][1] - 0.07), (R + 0.03, prof[-1][1] - 0.03), (R, prof[-1][1])], "paint", seg=40, c=dk)]
    for k in range(20):
        a = k * 2 * math.pi / 20
        pts = [(r * math.cos(a), r * math.sin(a), r * r / (4 * f) - 0.10 - 0.42 * (1 - r / R) ** 1.0 - 0.02) for r in (0.5, R * 0.38, R * 0.7, R * 0.985)]
        bowl.append(sweep(pts, rect(0.05, 0.10), "paint", c=dk, up=(0, 0, 1), caps=False))
    for r in (R * 0.38, R * 0.7):
        bowl.append(lathe([(r - 0.03, r * r / (4 * f) - 0.62 + 0.42 * r / R), (r + 0.03, r * r / (4 * f) - 0.62 + 0.42 * r / R), (r + 0.03, r * r / (4 * f) - 0.52 + 0.42 * r / R), (r - 0.03, r * r / (4 * f) - 0.52 + 0.42 * r / R), (r - 0.03, r * r / (4 * f) - 0.62 + 0.42 * r / R)], "paint", seg=24, c=dk))
    bowl += [cyl(0.95, 0.55, "paint", (0, 0, -0.62), seg=20, c=dk, bevel=0.04)]
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        r = R * 0.66
        bowl.append(rod((r * math.cos(a), r * math.sin(a), r * r / (4 * f)), (0.16 * math.cos(a), 0.16 * math.sin(a), f - 0.35), 0.045, "paint", c, 6))
    bowl += [cyl(0.24, 0.55, "paint", (0, 0, f - 0.2), seg=14, c=c, bevel=0.02), cyl(0.16, 0.5, "paint", (0, 0, f - 0.65), seg=14, r2=0.24, c=dk), rod((0.1, 0.1, 0.0), (0.1, 0.1, f - 0.8), 0.02, "rubber")]
    # local +Z becomes the viewing direction
    g = [merge(bowl).at((0, -0.55, h), (90 - tilt, 0, 0))]
    for s in (-1, 1):
        g += [prism([(0.75, h - 2.5), (0.95, h - 0.2), (0.55, h + 0.38), (-0.35, h + 0.38), (-0.65, h - 0.1), (-0.85, h - 2.5)], 0.26, "paint", (s * 1.35, 0, 0), axis="x", c="#6a7476", bevel=0.03), cyl(0.24, 0.5, "steel", (s * 1.35, 0, h), (0, 90, 0), seg=16, bevel=0.02)]
        g += [beam((s * 0.95, 0.1, h - 0.1), (s * 0.8, 1.9, h + 0.65), 0.16, 0.24, "paint", "#6a7476"), box((0.5, 0.75, 0.75), "paint", (s * 0.8, 2.15, h + 0.75), (-tilt * 0.3, 0, 0), c=dk, bevel=0.04)]
    g += [cyl(1.75, 0.35, "paint", (0, 0, h - 2.6), seg=28, c="#6a7476", bevel=0.04), cyl(1.45, h - 3.9, "panel", (0, 0, 1.15 + (h - 3.9) / 2), seg=28, c="#9aa19f"), lathe([(1.45, 1.15), (1.62, 1.15), (1.62, 1.3), (1.45, 1.3)], "steel", seg=28), box((0.9, 0.08, 1.35), "paint", (0, -1.45, 1.85), c="#55666a", bevel=0.015) if h > 5 else None]
    oct_ = [(math.cos(math.pi / 8 + i * math.pi / 4) * 2.5, math.sin(math.pi / 8 + i * math.pi / 4) * 2.5) for i in range(8)]
    g += [prism(oct_, 1.15, "concrete", (0, 0, 0.575), axis="z", bevel=0.04)] + [cyl(0.03, 0.06, "steel", (1.53 * math.cos(a), 1.53 * math.sin(a), 1.33), seg=6) for a in np.linspace(0, 2 * math.pi, 17)[:-1]]
    g += [railing([(-0.6, -2.3, 1.15), (-2.2, -0.9, 1.15), (-2.2, 0.9, 1.15)], kick=False), box((0.7, 0.32, 1.15), "paint", (1.5, -1.5, 1.72), (0, 0, 45), c="#69726f", bevel=0.015), pipe([(1.7, -1.7, 1.2), (2.2, -2.2, 1.2), (2.2, -2.2, 0.0)], 0.05, "rubber", 8, 0.1, 3)]
    return Prop([x for x in g if x], [((4.6, 4.6, 1.15), (0, 0, 0.575), 0), ((4.6, 4.6, 1.15), (0, 0, 0.575), 45), ((2.5, 2.5, h - 1.2), (0, 0, 1.15 + (h - 1.2) / 2), 0)], "concrete")


@lru_cache(None)
def search(w=5.2, h=2.3):
    """Rotating search antenna for the inside of a radome, looking along -Y. About 5 m tall."""
    dk, gr = "#3e484c", "#8b9496"
    g = [lathe([(0.95, 0), (0.95, 0.18), (0.72, 0.28), (0.62, 0.9), (0.62, 1.5), (0.78, 1.56), (0.78, 1.78), (0, 1.78)], "paint", seg=28, c=gr), cyl(0.34, 0.75, "paint", (0, 0, 2.1), seg=20, c=dk, bevel=0.03)]
    g += [cyl(0.03, 0.07, "steel", (0.85 * math.cos(a), 0.85 * math.sin(a), 0.20), seg=6) for a in np.linspace(0, 2 * math.pi, 13)[:-1]]
    g += [box((0.5, 0.36, 0.7), "paint", (0.66, 0.5, 0.95), (0, 0, 40), c=dk, bevel=0.02), cyl(0.12, 0.34, "steel", (-0.5, 0.52, 1.75), seg=12)]
    # curved reflector made of slats
    bow = lambda x: 0.42 - 0.85 * (x / (w / 2)) ** 2
    zc = 3.75
    xs = np.linspace(-w / 2, w / 2, 13)
    for k in range(15):
        z = zc - h / 2 + h * k / 14
        lean = 0.34 * ((z - zc) / (h / 2)) ** 2
        g.append(sweep([(x, bow(x) - lean + 0.35, z) for x in xs], rect(0.018, 0.085), "steel", c="#a9b0ae", up=(0, 0, 1)))
    for x in xs[::2]:
        g.append(sweep([(x, bow(x) - 0.34 * ((z - zc) / (h / 2)) ** 2 + 0.40, z) for z in np.linspace(zc - h / 2, zc + h / 2, 5)], rect(0.05, 0.07), "paint", c=dk, up=(0, 1, 0)))
    for z in (zc - h * 0.42, zc + h * 0.42):
        g.append(sweep([(x, bow(x) + 0.16, z) for x in xs], rect(0.06, 0.06), "paint", c=dk, up=(0, 0, 1)))
    g += [beam((s * 1.1, 0.95, zc - 0.9), (0, 0.25, 2.35), 0.09, 0.11, "paint", dk) for s in (-1, 1)] + [beam((0, 1.0, zc + 0.4), (0, 0.3, 2.4), 0.11, 0.13, "paint", dk), beam((0, 0.3, 2.35), (0, -1.9, 2.75), 0.10, 0.12, "paint", dk)]
    g += [prism([(-0.28, -0.12), (0.28, -0.12), (0.12, 0.25), (-0.12, 0.25)], 0.4, "paint", (0, -1.95, 3.05), (0, 0, 0), axis="z", c=gr, bevel=0.02), box((0.24, 0.3, 0.3), "paint", (0, -1.85, 2.9), c=dk, bevel=0.02), box((0.7, 0.3, 0.34), "paint", (0, 1.35, 2.75), c=dk, bevel=0.03)]
    return Prop(g, [((1.7, 1.7, 1.8), (0, 0, 0.9), 0), ((0.9, 2.6, 1.0), (0, -0.3, 2.3), 0), ((w * 0.7, 0.8, h), (0, 0.75, zc), 0)])


def radome(R, zc, z0, holes=(), doors=(), glow=(0.5, 0.22), c="#dfe2dc", light="#ffd7a6", fine=3):
    """Geodesic dome around the origin: ball of radius R with its middle at zc, cut off at z0. Lit from inside: the skin glows, strongest near the floor.
    holes: (azimuth, elevation, radius in degrees) where panels are gone. doors: (azimuth, width, height) cut out cleanly. Returns (skin, frame)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=fine, radius=R)
    bmesh.ops.transform(bm, matrix=modlib.Matrix.Translation((0, 0, zc)), verts=bm.verts)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, z0), plane_no=(0, 0, 1), clear_inner=True)
    mid = np.array((0, 0, zc))
    look = lambda a, e=0: np.array([math.cos(math.radians(e)) * math.sin(math.radians(a)), math.cos(math.radians(e)) * math.cos(math.radians(a)), math.sin(math.radians(e))])

    def behind_door(p, grow=0.0):
        for a, w, h in doors:
            f, r = look(a), look(a + 90)
            if np.dot(p, f) > 0 and abs(np.dot(p, r)) < w / 2 + grow and p[2] < z0 + h + grow:
                return True
        return False
    frame = []
    for e in bm.edges:
        a, b = (np.array(v.co) for v in e.verts)
        if abs(a[2] - z0) < 1e-3 and abs(b[2] - z0) < 1e-3:
            continue
        o = [q - (q - mid) / R * 0.02 for q in (a, b)]  # flush: the seams show on the outside
        n = max(1, math.ceil(math.dist(a, b) / 0.45)) if any(behind_door(a + (b - a) * t, 0.3) for t in np.linspace(0, 1, 7)) else 1
        for k in range(n):  # struts stop where a door begins
            p, q = (o[0] + (o[1] - o[0]) * t for t in (k / n, (k + 1) / n))
            if n == 1 or not behind_door((p + q) / 2, 0.05):
                frame.append(sweep([tuple(p), tuple(q)], rect(0.05, 0.09), "paint", up=tuple((p + q) / 2 - mid), caps=False, c="#71797a"))
    for a, w, h in doors:
        f, r = look(a), look(a + 90)
        for co, no in ((r * w / 2, r), (-r * w / 2, r), (np.array((0, 0, z0 + h)), (0, 0, 1))):
            near = [x for x in bm.faces if np.dot(np.array(x.calc_center_median()), f) > 0.3 * R]
            bmesh.ops.bisect_plane(bm, geom=near + list({v for x in near for v in x.verts}) + list({e for x in near for e in x.edges}), plane_co=tuple(co), plane_no=tuple(no))
    skin = []
    for f in bm.faces:
        p = [np.array(v.co) for v in f.verts]
        m = sum(p) / len(p)
        if behind_door(m):
            continue
        d = (m - mid) / np.linalg.norm(m - mid)
        if any(np.dot(d, look(a, e)) > math.cos(math.radians(w)) for a, e, w in holes):
            for a, b in zip(p, p[1:] + p[:1]):  # teeth of torn panel left in the frame
                t = a + (b - a) * 0.5 + (m - a) * 0.22
                skin += [_tri(a, b, t, "canvas", c), _tri(b, a, t, "canvas", "#a89f8c")]
            continue
        t = (m[2] - z0) / (zc + R - z0)
        out = f"smooth:glow={round(glow[0] * (1 - t) + glow[1] * t, 2)}"
        q = [mid + (k - mid) * (1 - 0.03 / R) for k in p]
        for i in range(1, len(p) - 1):
            skin.append(_tri(p[0], p[i], p[i + 1], out, light))
            a = [q[0], q[i + 1], q[i]]  # inside: light is kept in the corners, and those of the panel lie under the struts, so it gets inner ones
            c0 = sum(a) / 3
            n = [k + (c0 - k) * 0.17 for k in a]
            skin.append(_tri(*n, "canvas", c))
            for k in range(3):
                j = (k + 1) % 3
                skin += [_tri(a[k], a[j], n[j], "canvas", c), _tri(a[k], n[j], n[k], "canvas", c)]
    bm.free()
    return merge(skin), merge(frame)


def _tri(a, b, d, mat, c):
    bm = bmesh.new()
    bm.faces.new([bm.verts.new(tuple(p)) for p in (a, b, d)])
    return _emit(bm, mat, tint=T(mat, c))


@lru_cache(None)
def worklight():
    """Folding lamp on the floor, shines along -Y and up."""
    g = [rod((s * 0.05, 0.04, 0.50), (s * 0.24, dy, 0.02), 0.012, "steel") for s, dy in ((-1, 0.16), (1, 0.16), (-1, -0.14), (1, -0.14))] + [cyl(0.02, 0.014, "rubber", (s * 0.24, dy, 0.007), seg=8) for s in (-1, 1) for dy in (0.16, -0.14)]
    g += [box((0.40, 0.11, 0.27), "smooth", (0, 0, 0.60), (-38, 0, 0), c="#b58a22", bevel=0.02, seg=2), box((0.34, 0.012, 0.21), "smooth:glow=20", (0, -0.047, 0.637), (-38, 0, 0), c="#ffe0b0", bevel=0)]
    g += [pipe([(-0.17, 0.05, 0.66), (-0.17, 0.15, 0.78), (0.17, 0.15, 0.78), (0.17, 0.05, 0.66)], 0.011, "rubber", 6)]
    return Prop(g)


@lru_cache(None)
def tank(L=7.0, r=1.45, c="#a9ada8"):
    """Horizontal fuel tank along X on saddles."""
    z = r + 0.55
    end = [(r, 0), (r * 0.96, 0.16), (r * 0.78, 0.34), (r * 0.45, 0.46), (0, 0.5)]
    prof = [(a, -L / 2 - b) for a, b in end[::-1]] + [(r, -L / 6), (r, L / 6)] + [(a, L / 2 + b) for a, b in end]
    g = [lathe(prof, "panel", (0, 0, z), (0, 90, 0), seg=32, c=c)]
    g += [lathe([(r + 0.002, x - 0.05), (r + 0.025, x - 0.05), (r + 0.025, x + 0.05), (r + 0.002, x + 0.05)], "steel", (0, 0, z), (0, 90, 0), seg=32, c="#7a7f7f") for x in (-L * 0.36, 0, L * 0.36)]
    for x in (-L * 0.34, L * 0.34):
        a = [(math.cos(t) * (r + 0.02), z + math.sin(t) * (r + 0.02)) for t in np.linspace(math.radians(205), math.radians(335), 9)]
        g.append(prism([(-r * 0.95, 0.0), *a, (r * 0.95, 0.0)], 0.32, "concrete", (x, 0, 0), axis="x", bevel=0.0))
    g += [cyl(0.32, 0.25, "steel", (0.4, 0, z + r + 0.08), seg=18, c="#7a7f7f", bevel=0.02), cyl(0.05, 0.5, "steel", (-1.2, 0, z + r + 0.2), seg=8), box((L * 0.72, 0.5, 0.04), "treadplate", (0, 0.0, z + r + 0.03), bevel=0)]
    g.append(ladder(z + r + 0.1).at((L * 0.25, -r - 0.18, 0)))
    g += [piping([(-L / 2 - 0.45, 0, z - r * 0.5), (-L / 2 - 0.95, 0, z - r * 0.5), (-L / 2 - 0.95, 0, 0.32), (-L / 2 - 0.95, -2.2, 0.32)], 0.07, "#8a2f20"), lathe([(0.10, -0.012), (0.15, -0.012), (0.15, 0.012), (0.10, 0.012), (0.10, -0.012)], "paint", (-L / 2 - 0.95, -0.14, 0.9), (90, 0, 0), seg=14, c="#a5832c")]
    return Prop(g, [((L + 0.7, 2 * r * 0.84, 2 * r * 0.93), (0, 0, z), 0), ((L * 0.76, 2 * r * 0.95, 0.9), (0, 0, 0.45), 0)])


@lru_cache(None)
def sled(L=3.2, w=1.3):
    """Cargo sled along X; the deck is at 0.42 m."""
    g = []
    for s in (-1, 1):
        y = s * w * 0.40
        g += [sweep([(-L / 2 - 0.35, y, 0.44), (-L / 2 - 0.2, y, 0.22), (-L / 2 + 0.1, y, 0.06), (L / 2, y, 0.06)], rect(0.12, 0.05), "planks", c="#8a6f4c", up=(0, 1, 0.001))]
        g += [beam((x, y, 0.05), (x, y, 0.38), 0.07, 0.07, "planks", "#8a6f4c") for x in np.linspace(-L * 0.36, L * 0.42, 4)]
    g += [box((0.16, w, 0.035), "planks", (x, 0, 0.405), c="#9a7f5a", bevel=0) for x in np.linspace(-L / 2 + 0.05, L / 2 - 0.05, round(L / 0.2))]
    g += [pipe([(-L / 2 - 0.35, -w * 0.4, 0.42), (-L / 2 - 1.1, 0, 0.3), (-L / 2 - 0.35, w * 0.4, 0.42)], 0.018, "canvas", 6, 0.1, 2)]
    return Prop(g, [((L, w, 0.42), (0, 0, 0.21), 0)], "wood")


@lru_cache(None)
def mast(h=24.0, w=0.6, c="#a63a22"):
    """Guyed lattice mast with aerials; bands of red and white."""
    leg = [(w / math.sqrt(3) * math.cos(a), w / math.sqrt(3) * math.sin(a)) for a in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)]
    g = [cyl(0.55, 0.3, "concrete", (0, 0, 0.15), seg=8, bevel=0.03)]
    n = round(h)
    for k in range(n):
        col = c if (k // 4) % 2 == 0 else WHITE
        z0, z1 = 0.3 + k * (h - 0.3) / n, 0.3 + (k + 1) * (h - 0.3) / n
        for i in range(3):
            a, b = leg[i], leg[(i + 1) % 3]
            g += [rod((*a, z0), (*a, z1), 0.03, "paint", col, 5), rod((*a, z1), (*b, z1), 0.014, "paint", col, 3), rod((*(a if k % 2 else b), z0), (*(b if k % 2 else a), z1), 0.014, "paint", col, 3)]
    for z, r in ((h * 0.5, 6.0), (h * 0.92, 9.5)):
        for a in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6):
            g.append(rod((0.3 * math.cos(a), 0.3 * math.sin(a), z), (r * math.cos(a), r * math.sin(a), 0.1), 0.010, "steel", "#6b7072", 3))
    g += [cyl(0.03, 2.6, "paint", (0, 0, h + 1.3), seg=6, c=WHITE)]
    for z, a in ((h * 0.62, 20), (h * 0.74, 150), (h * 0.84, 265)):
        g += [lathe([(0.0, 0), (0.3, 0.05), (0.52, 0.17), (0.55, 0.17), (0.31, 0.02), (0.0, -0.05)], "paint", (0, -0.62, 0), (90, 0, 0), seg=18, c=BONE).at((0, 0, z), (0, 0, a)), rod((0, 0, z), (-0.62 * -math.sin(math.radians(a)), -0.62 * math.cos(math.radians(a)), z), 0.03, "steel")]
    for z, a in ((h * 0.55, 80), (h * 0.9, 200)):
        d = (math.cos(math.radians(a)), math.sin(math.radians(a)))
        g += [rod((0, 0, z), (d[0] * 2.0, d[1] * 2.0, z), 0.02, "steel", None, 4)] + [rod((d[0] * t - d[1] * l, d[1] * t + d[0] * l, z), (d[0] * t + d[1] * l, d[1] * t - d[0] * l, z), 0.010, "steel", None, 3) for t, l in ((0.5, 0.5), (0.85, 0.44), (1.2, 0.4), (1.55, 0.36), (1.9, 0.33))]
    return Prop(g, [((1.0, 1.0, 4.0), (0, 0, 2.0), 0)])


@lru_cache(None)
def marker(c="#b5381d"):
    """Route pole: keeps people on the path in a whiteout."""
    g = [cyl(0.022, 1.9, "paint", (0, 0, 0.95), seg=8, c=c)] + [cyl(0.0235, 0.18, "paint", (0, 0, z), seg=8, c=WHITE) for z in (0.95, 1.45)] + [box((0.11, 0.016, 0.11), "smooth:glow=0.5", (0, -0.02, 1.83), c="#ffb23a", bevel=0.004)]
    return Prop(g, [])


@lru_cache(None)
def weather():
    """Louvred instrument shelter and wind mast."""
    g = [box((0.05, 0.05, 1.15), "planks", (x, y, 0.575), c=WHITE, bevel=0) for x in (-0.26, 0.26) for y in (-0.22, 0.22)]
    g += [box((0.62, 0.54, 0.04), "planks", (0, 0, 1.15), c=WHITE, bevel=0.005), box((0.74, 0.66, 0.05), "planks", (0, 0, 1.74), (4, 0, 0), c=WHITE, bevel=0.01), box((0.5, 0.42, 0.52), "planks", (0, 0, 1.44), c="#4f5555", bevel=0)]
    g += [box((0.6, 0.06, 0.012), "planks", (0, s * 0.245, 1.21 + k * 0.075), (s * 38, 0, 0), c=WHITE, bevel=0) for s in (-1, 1) for k in range(7)] + [box((0.06, 0.5, 0.012), "planks", (s * 0.285, 0, 1.21 + k * 0.075), (0, s * -38, 0), c=WHITE, bevel=0) for s in (-1, 1) for k in range(7)]
    g += [cyl(0.03, 3.4, "steel", (0.75, 0.1, 1.7), seg=8), rod((0.45, 0.1, 3.1), (1.05, 0.1, 3.1), 0.014, "steel")] + [blob((0.10, 0.10, 0.08), "smooth", (1.05 + 0.13 * math.cos(a), 0.1 + 0.13 * math.sin(a), 3.24), seg=(8, 5), c=DARK) for a in (0, 2.09, 4.19)] + [box((0.34, 0.012, 0.10), "smooth", (0.45, 0.1, 3.26), (0, 0, 30), c="#b5381d", bevel=0)]
    return Prop(g, [((0.7, 0.6, 1.75), (0, 0, 0.88), 0)], "wood")


def rock(size=(2.4, 1.8, 1.3), seed=0, c="#454b50"):
    """One weathered boulder, sunk a little into the ground. Plain geometry: levels add it with its own shape as collision."""
    rng = np.random.default_rng(seed)
    g = blob((size[0], size[1], size[2] * 1.3), "rock", (0, 0, size[2] * 0.35), (rng.normal() * 8, rng.normal() * 8, rng.random() * 360), e=(0.62, 0.7), seg=(12, 7), noise=0.13 * min(size), seed=seed, c=c)
    return g


@lru_cache(None)
def tent(c="#b0531f"):
    """Four-sided polar tent, 2.4 m square, 2.5 m high, entrance at -Y."""
    b, h = 1.2, 2.45
    g = []
    rng = np.random.default_rng(2)
    for k in range(4):
        a0, a1 = math.radians(45 + 90 * k), math.radians(135 + 90 * k)
        p0, p1 = (np.array((math.cos(a) * b * 1.414, math.sin(a) * b * 1.414, 0.0)) for a in (a0, a1))
        top = np.array((0, 0, h))
        rings = []
        for t in np.linspace(0, 0.94, 7):
            q0, q1 = p0 + (top - p0) * t, p1 + (top - p1) * t
            n = np.cross(q1 - q0, top - p0)
            n = n / np.linalg.norm(n)
            rings.append([tuple(q0 + (q1 - q0) * u - n * (math.sin(u * math.pi) * 0.10 * (1 - t) + rng.normal() * 0.006 * (0 < u < 1))) for u in np.linspace(0, 1, 6)])
        g.append(loft(rings, "canvas", c=c, closed=False, flip=True))
        g += [rod(tuple(p0), tuple(p0 + (top - p0) * 1.06), 0.024, "planks", "#9a7f5a", 6)]
        m = (p0 + p1) / 2
        d = m / np.linalg.norm(m)
        g.append(sweep([tuple(p0 * 1.06 + (0, 0, 0.03)), tuple(m * 1.10 + (0, 0, 0.05)), tuple(p1 * 1.06 + (0, 0, 0.03))], rect(0.34, 0.14, 0.03), "snow", up=(0, 0, 1)))
    g += [lathe([(0.34, 0.0), (0.38, 0.10), (0.34, 0.5), (0.30, 0.52)], "canvas", (0, -1.0, 0.55), (76, 0, 0), seg=16, c="#8d4117"), cyl(0.31, 0.04, "canvas", (0, -1.02, 0.56), (76, 0, 0), seg=16, c="#3a2418")]
    return Prop(g, [((2.3, 2.3, 0.9), (0, 0, 0.45), 0), ((1.4, 1.4, 1.1), (0, 0, 1.3), 0)], "dirt")


@lru_cache(None)
def turbine(h=9.0):
    """Small wind generator, standing still in the ice."""
    g = [cyl(0.5, 0.25, "concrete", (0, 0, 0.12), seg=8, bevel=0.02), cyl(0.13, h, "paint", (0, 0, h / 2), seg=12, r2=0.09, c=BONE), box((0.9, 0.24, 0.26), "paint", (0.15, 0, h + 0.1), c=BONE, bevel=0.06, seg=2), box((0.7, 0.02, 0.5), "paint", (0.95, 0, h + 0.16), c=SIGNAL, bevel=0.005), lathe([(0, -0.18), (0.10, -0.1), (0.14, 0.05), (0.14, 0.1), (0, 0.1)], "paint", (-0.36, 0, h + 0.1), (0, 90, 0), seg=12, c=SIGNAL)]
    for k in range(3):
        a = math.radians(17 + 120 * k)
        d = np.array((0, math.cos(a), math.sin(a)))
        g.append(sweep([tuple(np.array((-0.36, 0, h + 0.1)) + d * r) for r in (0.1, 0.4, 1.0, 1.7)], rect(0.20, 0.025, 0.008), "smooth", c=BONE, up=(1, 0.2, 0)))
    return Prop(g, [((0.5, 0.5, 3), (0, 0, 1.5), 0)])


@lru_cache(None)
def blocks(L=2.6, rows=3, seed=0):
    """Wind wall of cut snow blocks, the polar answer to sandbags."""
    rng = np.random.default_rng(seed)
    g, n = [], max(2, round(L / 0.64))
    for r in range(rows):
        for i in range(n + r % 2):
            w = L / n * (0.5 if r % 2 and i in (0, n) else 1.0)
            x = -L / 2 + (i * L / n if not r % 2 else max(0, i - 0.5) * L / n) + w / 2
            if r == rows - 1 and rng.random() < 0.18:
                continue
            g.append(box((w - 0.015, 0.40 - r * 0.02 + rng.normal() * 0.01, 0.335), "snow", (x + rng.normal() * 0.006, rng.normal() * 0.02, 0.165 + r * 0.335), (rng.normal() * 1.2, rng.normal() * 1.2, rng.normal() * 2.5), c=["#bcc6cf", "#aebac6", "#c6ced4"][int(rng.integers(3))], bevel=0.035, seg=2))
    return Prop(g, [((L, 0.42, rows * 0.335), (0, 0, rows * 0.1675), 0)], "snow")


@lru_cache(None)
def plot(light="#3fd8c0"):
    """Round plotting table with a lit map under glass; decals go on top at z = 0.96."""
    g = [lathe([(0.55, 0.0), (0.62, 0.0), (0.62, 0.08), (0.46, 0.14), (0.42, 0.62), (0.62, 0.74), (1.30, 0.80), (1.34, 0.84), (1.34, 0.95), (1.18, 0.95), (1.16, 0.93)], "paint", seg=36, c="#333d41"), cyl(1.165, 0.02, "smooth:glow=1.6", (0, 0, 0.925), seg=36, c=light)]
    for k in range(6):
        a = math.radians(30 + 60 * k)
        g += [box((0.34, 0.16, 0.05), "paint", (1.25 * math.cos(a), 1.25 * math.sin(a), 0.965), (0, 0, 60 * k + 120), c="#1d2427", bevel=0.01)] + [box((0.03, 0.03, 0.02), "smooth:glow=5" if (k + i) % 3 == 0 else "smooth", (1.25 * math.cos(a) - math.sin(a) * (i - 1.5) * 0.07, 1.25 * math.sin(a) + math.cos(a) * (i - 1.5) * 0.07, 0.995), (0, 0, 60 * k + 120), c="#ffb54a" if (k + i) % 3 == 0 else "#8b9496", bevel=0.004) for i in range(4)]
    return Prop(g, [((2.5, 1.5, 0.96), (0, 0, 0.48), 0), ((1.5, 2.5, 0.96), (0, 0, 0.48), 0)])


@lru_cache(None)
def parkas(n=5, seed=0):
    """Row of cold-weather coats on hooks, hanging on a wall behind +Y; hooks at 1.75 m."""
    rng = np.random.default_rng(seed)
    w = n * 0.52
    g = [box((w + 0.1, 0.03, 0.14), "planks", (0, 0.0, 1.78), c="#6a5a44", bevel=0.006)]
    for i in range(n):
        x = (i - (n - 1) / 2) * 0.52
        g += [pipe([(x, -0.01, 1.80), (x, -0.09, 1.78), (x, -0.10, 1.84)], 0.008, "steel", 6, 0.02, 2)]
        if rng.random() < 0.14:
            continue
        col = [SIGNAL, SIGNAL, "#32424e", "#5b5f43"][int(rng.integers(4))]
        k = 0.95 + rng.random() * 0.12
        ring = lambda z, a, b, off=0.0: [(x + a * math.cos(t) + rng.normal() * 0.004, -0.15 + off + b * math.sin(t) + rng.normal() * 0.004, z) for t in np.linspace(0, 2 * math.pi, 13)[:-1]]
        rings = [ring(1.72 - 0.90 * k, 0.235, 0.10), ring(1.72 - 0.60 * k, 0.215, 0.105), ring(1.72 - 0.30 * k, 0.225, 0.115), ring(1.56, 0.225, 0.095), ring(1.63, 0.12, 0.08, 0.01), ring(1.67, 0.07, 0.06, 0.02)]
        g += [loft(rings, "canvas", c=col, flip=True), loft([ring(1.72 - 0.52 * k, 0.222, 0.110), ring(1.72 - 0.47 * k, 0.222, 0.112)], "smooth", c="#cfd2c4", flip=True)]
        for s in (-1, 1):
            g.append(sweep([(x + s * 0.17, -0.15, 1.55), (x + s * 0.245, -0.155, 1.36), (x + s * 0.255, -0.17, 1.08), (x + s * 0.245, -0.18, 0.94)], circle(0.062, 8, 0.85), "canvas", c=col, up=(0, 1, 0), scale=[1.1, 1.05, 0.95, 0.85]))
        g += [blob((0.24, 0.16, 0.26), "canvas", (x, -0.15, 1.66), (16, 0, 0), e=(0.8, 0.8), seg=(10, 6), c=col), lathe([(0.075, -0.02), (0.11, -0.025), (0.115, 0.01), (0.08, 0.02), (0.075, -0.02)], "canvas", (x, -0.235, 1.67), (72, 0, 0), seg=12, c="#8a7a66")]
    return Prop(g, [((w, 0.28, 1.0), (0, -0.14, 1.3), 0)], "fabric")


@lru_cache(None)
def cores(w=2.2, seed=0):
    """Freezer rack of drilled ice cores in metal tubes."""
    rng = np.random.default_rng(seed)
    g = [box((0.05, 0.05, 2.05), "steel", (x, y, 1.025), c="#8b9496", bevel=0) for x in (-w / 2, 0, w / 2) for y in (-0.38, 0.38)]
    n = int((w / 2 - 0.1) / 0.19)
    for r in range(5):
        z = 0.24 + r * 0.38
        g += [box((w, 0.05, 0.04), "steel", (0, y, z - 0.10), c="#8b9496", bevel=0) for y in (-0.34, 0.34)]
        for h in (-1, 1):
            for i in range(n):
                if rng.random() < 0.16:
                    continue
                x = h * w / 4 + (i - (n - 1) / 2) * 0.185
                y = rng.normal() * 0.02 - 0.02
                g += [cyl(0.072, 0.92, "steel", (x, y, z), (90, 0, 0), seg=10, c="#b4bcbf"), cyl(0.060, 0.012, "smooth:glow=0.35" if rng.random() < 0.3 else "smooth", (x, y - 0.463, z), (90, 0, 0), seg=10, c="#bfe6f5" if rng.random() < 0.6 else "#d8d4c4")]
    g += [box((w + 0.06, 0.84, 0.04), "steel", (0, 0, 2.06), c="#8b9496", bevel=0.004)]
    return Prop(g, [((w + 0.06, 0.96, 2.08), (0, 0, 1.04), 0)])


@lru_cache(None)
def range_(c="#3b4347"):
    """Galley stove with pots and a flue."""
    g = [box((1.5, 0.72, 0.84), "paint", (0, 0, 0.44), c=c, bevel=0.02), box((1.54, 0.76, 0.05), "steel", (0, 0, 0.89), c="#6d7476", bevel=0.01), box((1.5, 0.05, 0.42), "steel", (0, 0.35, 1.12), c="#8d9496", bevel=0.005)]
    g += [box((0.62, 0.03, 0.46), "paint", (s * 0.36, -0.37, 0.46), c="#2a3033", bevel=0.01) for s in (-1, 1)] + [cyl(0.014, 0.5, "steel", (s * 0.36, -0.40, 0.66), (0, 90, 0), seg=6) for s in (-1, 1)] + [cyl(0.025, 0.03, "smooth", (-0.6 + k * 0.17, -0.375, 0.80), (90, 0, 0), seg=8, c=DARK) for k in range(8)]
    g += [cyl(0.15, 0.02, "steel", (x, y, 0.925), seg=16, c="#26292b") for x in (-0.48, 0.0, 0.48) for y in (-0.16, 0.18)]
    g += [cyl(0.15, 0.22, "steel", (-0.48, 0.16, 1.045), seg=18, c="#9aa1a3", bevel=0.01), cyl(0.155, 0.02, "steel", (-0.48, 0.16, 1.165), seg=18, c="#9aa1a3"), cyl(0.11, 0.12, "paint", (0.48, -0.14, 0.995), seg=16, c="#7c3328", bevel=0.01), sweep([(0.58, -0.14, 1.02), (0.84, -0.20, 1.06)], rect(0.03, 0.02), "smooth", c=DARK), lathe([(0.0, 0.0), (0.12, 0.0), (0.13, 0.05), (0.09, 0.15), (0.03, 0.17), (0, 0.17)], "steel", (0.0, 0.18, 0.935), seg=14), pipe([(0.12, 0.18, 1.0), (0.20, 0.18, 1.08)], 0.016, "steel", 6)]
    g += [box((1.3, 0.62, 0.34), "steel", (0, 0.05, 2.0), c="#8d9496", bevel=0.02, taper=(0.6, 0.6)), box((0.34, 0.3, 1.0), "steel", (0, 0.1, 2.66), c="#8d9496", bevel=0.01)]
    return Prop(g, [((1.54, 0.76, 0.95), (0, 0, 0.47), 0)])


@lru_cache(None)
def trestle(h=3.7, w=1.2):
    """Steel portal that carries pipes across a road, in the YZ plane; top at h."""
    g = [beam((0, s * w * 0.55, 0), (0, s * w * 0.42, h), 0.16, 0.16, "paint", "#5c5142", 0.01) for s in (-1, 1)] + [beam((0, -w * 0.62, h), (0, w * 0.62, h), 0.18, 0.16, "paint", "#5c5142", 0.01), beam((0, -w * 0.52, h * 0.25), (0, w * 0.45, h * 0.72), 0.06, 0.06, "paint", "#5c5142"), beam((0, w * 0.52, h * 0.25), (0, -w * 0.45, h * 0.72), 0.06, 0.06, "paint", "#5c5142")] + [box((0.42, 0.42, 0.16), "concrete", (0, s * w * 0.55, 0.06), bevel=0.02) for s in (-1, 1)]
    return Prop(g, [((0.24, w * 1.2, h), (0, 0, h / 2), 0)])
