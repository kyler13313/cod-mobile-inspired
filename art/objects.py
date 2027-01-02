"""Things in the world that move or change state: flags, supply cache, dispensers, shutters, pylons, pickups.
One shared atlas; every object is its own node with its origin on the floor. Parts named *_glow are lit by the game.
Run: /opt/bpy/bin/python art/objects.py [--look]"""
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))
import weapons as W
from gunparts import *
import bakelib as bl
import bmesh  # only exists once bpy has been loaded
from mathutils import Matrix

OUT = os.path.join(os.path.dirname(__file__), "..", "game", "assets", "objects")
bl.SURFACES |= {
    "navy": ((0.030, 0.052, 0.070), 0.52, 0.0, (0.34, 0.35, 0.36), 0.8, 0.12, 500, 0),
    "bone": ((0.42, 0.40, 0.36), 0.50, 0.0, (0.16, 0.15, 0.14), 0.7, 0.10, 500, 0),
    "iron": ((0.060, 0.064, 0.070), 0.50, 0.7, (0.36, 0.36, 0.37), 0.9, 0.12, 400, 0),
}


def bolts(pts, r=0.014, h=0.012, mat="steel", axis="z"):
    rot = {"z": (0, 0, 0), "y": (90, 0, 0), "-y": (90, 0, 0), "x": (0, 90, 0)}[axis]
    return [cyl(r, h, mat, p, rot, seg=6, bevel=r * 0.2) for p in pts]


def stripes(w, h, y, z, n=9, mat=("accent", "void")):
    """Hazard band facing -y: slanted bars inside a strip."""
    out = [box((w, 0.006, h), mat[1], (0, y, z), bevel=0)]
    p = w / n
    for i in range(n):
        x = -w / 2 + p * (i + 0.15)
        pts = [(x, -h / 2), (x + p * 0.5, -h / 2), (min(x + p * 0.5 + h * 0.6, w / 2), h / 2), (min(x + h * 0.6, w / 2), h / 2)]
        out.append(prism(pts, 0.006, mat[0], (0, y - 0.004, z), axis="y"))
    return out


def grid(w, h, nx, nz, x0, z0):
    co = [(x0 + w * i / nx, 0, z0 + h * k / nz) for k in range(nz + 1) for i in range(nx + 1)]
    f = [[k * (nx + 1) + i, k * (nx + 1) + i + 1, (k + 1) * (nx + 1) + i + 1, (k + 1) * (nx + 1) + i] for k in range(nz) for i in range(nx)]
    from modlib import Geo
    li = np.array(f, np.int32).ravel()
    uv = np.array([((co[j][0] - x0) / w, (co[j][2] - z0) / h) for j in li], np.float32)
    return Geo(np.array(co, np.float32), li, np.full(len(f), 4, np.int32), uv, np.full(len(f), mat_id("lens"), np.int32), np.ones((len(li), 3), np.float32))


def objects():
    o = {}
    a8 = [(math.cos(t), math.sin(t)) for t in np.arange(8) * math.pi / 4 + math.pi / 8]
    # ---- Domination flag
    o["flagpole"] = merge([lathe([(0, 0.10), (0.10, 0.10), (0.36, 0.085), (0.42, 0.06), (0.43, 0), (0, 0)], "iron", seg=24), lathe([(0.075, 0.08), (0.075, 0.55), (0.060, 0.58), (0.048, 0.58)], "gunmetal", seg=18),
                           *[prism([(0.06, 0.07), (0.30, 0.09), (0.07, 0.40)], 0.014, "iron", axis="y", bevel=0.003).at(rot=(0, 0, 45 + 90 * i)) for i in range(4)], *bolts([(x * 0.33, y * 0.33, 0.092) for x, y in a8], 0.018, 0.02),
                           cyl(0.034, 3.9, "grey", (0, 0, 2.45), seg=16, r2=0.022, bevel=0.002), cyl(0.045, 0.06, "darksteel", (0, 0, 4.38), seg=16, bevel=0.01), blob((0.10, 0.10, 0.11), "copper", (0, 0, 4.46), seg=(16, 10), e=(1, 1)),
                           box((0.05, 0.14, 0.03), "darksteel", (0, -0.05, 1.25), bevel=0.01), box((0.03, 0.03, 0.16), "darksteel", (0, -0.10, 1.25), bevel=0.008), pipe([(0, -0.09, 1.3), (0.01, -0.052, 2.4), (0, -0.045, 4.3)], 0.005, "rubber", seg=5), pipe([(0, -0.11, 1.2), (-0.02, -0.07, 2.2), (0.01, -0.055, 4.3)], 0.005, "rubber", seg=5),
                           *[lathe([(0.030, -0.01), (0.044, -0.01), (0.044, 0.01), (0.030, 0.01), (0.030, -0.01)], "steel", (0, 0, z), seg=14) for z in (3.42, 3.82, 4.22)]])
    o["flagpole_glow"] = lathe([(0.445, 0.02), (0.465, 0.02), (0.465, 0.05), (0.445, 0.05), (0.445, 0.02)], "lens", seg=32)
    o["flag_cloth"] = grid(1.55, 0.92, 18, 6, 0.04, 3.36)
    # ---- supply cache
    L, D, H = 1.62, 0.72, 0.56
    sec = [(-D / 2 + 0.05, 0.06), (D / 2 - 0.05, 0.06), (D / 2, 0.12), (D / 2, H), (-D / 2, H), (-D / 2, 0.12)]
    shell_ = prism(sec, L, "navy", axis="x", bevel=0.012, seg=2)
    o["cache"] = merge([cut(shell_, box((L - 0.10, D - 0.10, H), "void", (0, 0, H * 0.5 + 0.14), bevel=0)), *[box((0.10, D + 0.035, 0.05), "iron", (x, 0, 0.04), bevel=0.01) for x in (-0.6, 0.6)],
                        *[box((0.055, D + 0.03, H - 0.10), "iron", (x, 0, 0.33), bevel=0.012, seg=2) for x in (-0.79, -0.38, 0.38, 0.79)], *[box((0.10, 0.045, 0.14), "darksteel", (x, -D / 2 - 0.015, H - 0.07), bevel=0.01, seg=2) for x in (-0.52, 0.52)],
                        *[pipe([(s * (L / 2 + 0.01), -0.16, 0.40), (s * (L / 2 + 0.07), -0.16, 0.34), (s * (L / 2 + 0.07), 0.16, 0.34), (s * (L / 2 + 0.01), 0.16, 0.40)], 0.014, "grip", bend=0.04) for s in (-1, 1)],
                        *bolts([(x, -D / 2 - 0.018, z) for x in (-0.79, -0.38, 0.38, 0.79) for z in (0.16, 0.48)], 0.012, 0.01, axis="y"), box((0.42, 0.02, 0.20), "bone", (0, -D / 2 - 0.004, 0.30), bevel=0.006), *stripes(0.40, 0.045, -D / 2 - 0.014, 0.235, 7)])
    o["cache_lid"] = merge([prism([(-D / 2, H), (D / 2, H), (D / 2, H + 0.10), (D / 2 - 0.08, H + 0.17), (-D / 2 + 0.08, H + 0.17), (-D / 2, H + 0.10)], L, "navy", axis="x", bevel=0.012, seg=2), *[box((0.055, D + 0.028, 0.13), "iron", (x, 0, H + 0.075), bevel=0.012) for x in (-0.79, -0.38, 0.38, 0.79)],
                            box((0.50, 0.22, 0.025), "iron", (0, 0, H + 0.18), bevel=0.008), *[box((0.08, 0.05, 0.09), "darksteel", (x, -D / 2 - 0.02, H + 0.035), bevel=0.01) for x in (-0.52, 0.52)]])
    o["cache_glow"] = merge([box((L - 0.16, 0.008, 0.018), "lens", (0, s * (D / 2 + 0.006), H - 0.02), bevel=0) for s in (-1, 1)] + [box((0.24, 0.10, 0.008), "lens", (0, 0, H + 0.196), bevel=0), box((L - 0.2, D - 0.2, 0.006), "lens", (0, 0, 0.16), bevel=0)])
    # ---- dispenser (perks)
    side_ = [(-0.34, 0.06), (0.34, 0.06), (0.34, 2.02), (-0.16, 2.02), (-0.26, 1.90), (-0.26, 1.62), (-0.20, 1.52), (-0.20, 1.02), (-0.34, 0.90)]
    body = cut(prism(side_, 0.92, "bone", axis="x", bevel=0.018, seg=2), box((0.56, 0.40, 0.40), "void", (0.09, -0.20, 1.27), bevel=0), box((0.50, 0.30, 0.24), "void", (0.0, -0.36, 0.56), bevel=0))
    o["dispenser"] = merge([body, box((0.98, 0.76, 0.07), "iron", (0, 0, 0.035), bevel=0.012), box((0.98, 0.56, 0.05), "iron", (0, 0.07, 2.04), bevel=0.012), *[box((0.035, 0.70, 1.94), "iron", (s * 0.475, 0.0, 1.05), bevel=0.01) for s in (-1, 1)],
                            *[merge([cyl(0.075, 0.30, "grey", (0.09 + x, -0.10, 1.24), seg=18, bevel=0.012), cyl(0.078, 0.05, "accent", (0.09 + x, -0.10, 1.30), seg=18), cyl(0.03, 0.05, "darksteel", (0.09 + x, -0.10, 1.41), seg=12, bevel=0.006)]) for x in (-0.18, 0, 0.18)],
                            box((0.13, 0.05, 0.24), "polymer", (-0.33, -0.21, 1.26), bevel=0.01, seg=2), *[box((0.026, 0.02, 0.022), "grip", (-0.365 + (i % 3) * 0.035, -0.240, 1.20 + (i // 3) * 0.034), bevel=0.004) for i in range(9)], box((0.44, 0.03, 0.18), "polymer", (0, -0.31, 0.58), (-14, 0, 0), bevel=0.008),
                            *[box((0.012, 0.50, 0.026), "void", (s * 0.495, 0.05, 1.30 + i * 0.06), bevel=0) for s in (-1, 1) for i in range(7)], *[pipe([(s * 0.30, 0.34, 1.9), (s * 0.30, 0.42, 1.8), (s * 0.30, 0.42, 0.2), (s * 0.30, 0.34, 0.12)], 0.022, "rubber", bend=0.05) for s in (-1, 1)], box((0.70, 0.012, 0.05), "iron", (0, -0.342, 0.80), bevel=0.004), *bolts([(x, -0.345, z) for x in (-0.41, 0.41) for z in (0.14, 0.84)], 0.012, 0.012, axis="y")])
    o["dispenser_glow"] = merge([box((0.78, 0.012, 0.20), "lens", (0, -0.264, 1.76), bevel=0), *[box((0.014, 0.012, 0.86), "lens", (s * 0.43, -0.345, 0.47), bevel=0) for s in (-1, 1)], box((0.52, 0.012, 0.016), "lens", (0.09, -0.195, 1.48), bevel=0), box((0.09, 0.006, 0.05), "lens", (-0.33, -0.238, 1.34), bevel=0)])
    # ---- blast shutter for a 2.4 x 2.6 m opening; slides up
    W_, Hh = 2.44, 2.62
    o["shutter"] = merge([box((W_, 0.12, Hh), "iron", (0, 0, Hh / 2), bevel=0.012), *[merge([box((W_ - 0.10, 0.17, 0.30), "grey", (0, 0, 0.30 + i * 0.42), bevel=0.02, seg=2), box((W_ - 0.3, 0.178, 0.04), "iron", (0, 0, 0.30 + i * 0.42), bevel=0.006)]) for i in range(6)], *[box((0.12, 0.19, Hh - 0.02), "iron", (s * (W_ / 2 - 0.07), 0, Hh / 2), bevel=0.014, seg=2) for s in (-1, 1)],
                          box((W_, 0.20, 0.12), "iron", (0, 0, 0.06), bevel=0.014, seg=2), *stripes(W_ - 0.3, 0.10, -0.103, 0.065, 15), *[g.at(rot=(0, 0, 180)) for g in stripes(W_ - 0.3, 0.10, -0.103, 0.065, 15)],
                          *[merge([box((0.44, 0.05, 0.46), "navy", (0, s * 0.10, 1.35), bevel=0.02, seg=2), lathe([(0.13, -0.014), (0.17, -0.014), (0.17, 0.014), (0.13, 0.014), (0.13, -0.014)], "accent", (0, s * 0.15, 1.35), (90, 0, 0), seg=24), cyl(0.035, 0.08, "darksteel", (0, s * 0.14, 1.35), (90, 0, 0), seg=14, bevel=0.006), *[box((0.30, 0.016, 0.022), "accent", (0, s * 0.15, 1.35), (0, r, 0), bevel=0.004) for r in (0, 60, 120)]]) for s in (-1, 1)]])
    o["shutter_glow"] = merge([box((0.20, 0.008, 0.035), "lens", (0, s * 0.128, 1.62), bevel=0) for s in (-1, 1)])
    # ---- main breaker
    o["switch"] = merge([box((0.62, 0.20, 0.86), "grey", (0, 0.02, 1.35), bevel=0.02, seg=2), box((0.50, 0.03, 0.62), "iron", (0, -0.085, 1.30), bevel=0.01), box((0.07, 0.05, 0.42), "void", (0.0, -0.095, 1.30), bevel=0.006), *stripes(0.50, 0.07, -0.088, 1.68, 7), *[cyl(0.022, 0.03, "accent", (x, -0.11, 1.08), (90, 0, 0), seg=14, bevel=0.005) for x in (-0.17, -0.10)], *[box((0.10, 0.02, 0.05), "polymer", (0.16, -0.10, 1.16 + i * 0.10), bevel=0.005) for i in range(4)],
                         *[pipe([(x, 0.02, 1.75), (x, 0.02, 2.5)], 0.03, "iron") for x in (-0.16, 0.0, 0.16)], *bolts([(x, -0.09, z) for x in (-0.27, 0.27) for z in (0.97, 1.74)], 0.014, 0.014, axis="y")])
    o["switch_arm"] = merge([box((0.045, 0.20, 0.045), "darksteel", (0, -0.17, 1.30), bevel=0.008), cyl(0.028, 0.22, "accent", (0, -0.28, 1.30), (0, 90, 0), seg=16, bevel=0.008, bseg=2)])
    o["switch_glow"] = merge([cyl(0.022, 0.012, "lens", (x, -0.105, 1.55), (90, 0, 0), seg=14) for x in (-0.18, -0.10)])
    # ---- containment pylon
    o["pylon"] = merge([prism([(x * 0.46, y * 0.46) for x, y in a8], 0.16, "iron", (0, 0, 0.08), axis="z", bevel=0.02, seg=2), prism([(x * 0.34, y * 0.34) for x, y in a8], 0.10, "grey", (0, 0, 0.21), axis="z", bevel=0.015), lathe([(0.16, 0.25), (0.13, 0.5), (0.10, 1.2), (0.10, 1.62)], "darksteel", seg=20), *[lathe([(0.10, z - 0.03), (0.21, z - 0.022), (0.21, z + 0.022), (0.10, z + 0.03)], "copper", seg=24) for z in np.arange(0.62, 1.30, 0.105)],
                        *[sweep(rounded([(0.38, 0, 0.18), (0.34, 0, 0.95), (0.24, 0, 1.52), (0.13, 0, 1.60)], 0.12, 4), rect(0.06, 0.035, 0.008), "navy", up=(0, 1, 0)).at(rot=(0, 0, 90 * i + 45)) for i in range(4)], lathe([(0.13, 1.56), (0.20, 1.58), (0.20, 1.66), (0.13, 1.70), (0.06, 1.72)], "iron", seg=24), lathe([(0.0, 2.02), (0.09, 2.0), (0.13, 1.95), (0.09, 1.92)], "iron", seg=20), *[cyl(0.012, 0.28, "steel", (x * 0.11, y * 0.11, 1.82), seg=8) for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1))]])
    o["pylon_glow"] = merge([blob((0.15, 0.15, 0.20), "lens", (0, 0, 1.82), seg=(16, 10), e=(1, 1)), *[lathe([(0.345, 0.262), (0.36, 0.262), (0.36, 0.275), (0.345, 0.275), (0.345, 0.262)], "lens", seg=32)]])
    # ---- data core
    o["core"] = merge([cyl(0.10, 0.05, "iron", (0, 0, 0.035), seg=20, bevel=0.01), cyl(0.10, 0.05, "iron", (0, 0, 0.315), seg=20, bevel=0.01), *[cyl(0.011, 0.25, "steel", (x * 0.085, y * 0.085, 0.175), seg=8) for x, y in a8[::2]], pipe([(-0.05, 0, 0.34), (-0.05, 0, 0.40), (0.05, 0, 0.40), (0.05, 0, 0.34)], 0.011, "grip", bend=0.02), box((0.05, 0.03, 0.05), "accent", (0, -0.10, 0.315), bevel=0.006)])
    o["core_glow"] = cyl(0.058, 0.23, "lens", (0, 0, 0.175), seg=16)
    # ---- terminal
    o["terminal"] = merge([prism([(-0.36, 0.0), (0.36, 0.0), (0.36, 1.12), (0.16, 1.12), (0.02, 0.96), (-0.36, 0.82)], 1.56, "grey", axis="x", bevel=0.016, seg=2), *[box((0.03, 0.74, 1.16), "iron", (s * 0.79, 0.0, 0.57), bevel=0.01) for s in (-1, 1)], *[merge([box((0.47, 0.06, 0.34), "polymer", (x, 0.24, 1.36), (-6, 0, 0), bevel=0.012, seg=2), box((0.05, 0.05, 0.16), "iron", (x, 0.28, 1.17), bevel=0.006)]) for x in (-0.5, 0.0, 0.5)],
                            box((0.50, 0.17, 0.022), "polymer", (-0.10, -0.20, 0.895), (20, 0, 0), bevel=0.006), *[box((0.026, 0.022, 0.012), "grip", (-0.32 + i * 0.033, -0.25 + k * 0.032, 0.893 + k * 0.0117), (20, 0, 0), bevel=0.003) for k in range(4) for i in range(14)], *[cyl(0.062, 0.05, "iron", (0.36 + i * 0.15, -0.14, 0.915), (20, 0, 0), seg=18, bevel=0.008) for i in range(3)], *[box((0.32, 0.012, 0.42), "iron", (x, -0.362, 0.40), bevel=0.006) for x in (-0.5, 0, 0.5)], *[box((0.24, 0.01, 0.012), "void", (x, -0.370, 0.30 + i * 0.035), bevel=0) for x in (-0.5, 0, 0.5) for i in range(7)]])
    scr = lambda x, w=0.42, h=0.29: box((w, 0.004, h), "lens", (x, 0.208, 1.363), (-6, 0, 0), bevel=0)
    o["terminal_glow"] = merge([scr(-0.5), scr(0.0), scr(0.5), *[lathe([(0.040, -0.004), (0.048, -0.004), (0.048, 0.004), (0.040, 0.004), (0.040, -0.004)], "lens", (0.36 + i * 0.15, -0.149, 0.942), (20, 0, 0), seg=18) for i in range(3)]])
    # ---- wall rack for a weapon
    o["rack"] = merge([box((1.36, 0.05, 0.56), "iron", (0, 0.0, 0), bevel=0.012, seg=2), box((1.24, 0.03, 0.44), "navy", (0, -0.022, 0), bevel=0.006), *[box((1.36, 0.10, 0.05), "iron", (0, -0.03, z), bevel=0.01) for z in (-0.28, 0.28)], *[merge([box((0.035, 0.12, 0.03), "darksteel", (x, -0.08, -0.055), bevel=0.006), box((0.035, 0.02, 0.07), "rubber", (x, -0.135, -0.03), bevel=0.006)]) for x in (-0.24, 0.20)], *bolts([(x, -0.085, z) for x in (-0.62, 0.62) for z in (-0.28, 0.28)], 0.012, 0.01, axis="y")])
    o["rack_glow"] = box((1.20, 0.03, 0.012), "lens", (0, -0.055, 0.250), bevel=0)
    # ---- pickups: solid emblems in a ring
    ring = lathe([(0.27, -0.02), (0.30, -0.02), (0.30, 0.02), (0.27, 0.02), (0.27, -0.02)], "iron", (0, 0, 0), (90, 0, 0), seg=36)
    sym = lambda pts, d=0.05: prism(pts, d, "lens", axis="y", bevel=0.006)
    poly = lambda n, r, a=0.0, z=0.0, x=0.0: [(x + r * math.cos(2 * math.pi * i / n + a), z + r * math.sin(2 * math.pi * i / n + a)) for i in range(n)]
    em = dict(resupply=[prism([(x - 0.032, -0.13), (x + 0.032, -0.13), (x + 0.032, 0.05), (x + 0.018, 0.11), (x, 0.14), (x - 0.018, 0.11), (x - 0.032, 0.05)], 0.05, "lens", axis="y", bevel=0.006) for x in (-0.09, 0, 0.09)],
              overkill=[sym([(s * 0.16, z), (s * 0.16, z + 0.055), (0, z - 0.055), (0, z - 0.11)][:: -s]) for s in (-1, 1) for z in (-0.02, 0.10)],
              windfall=[sym([(r * math.sin(math.pi * i / 4), r * math.cos(math.pi * i / 4)) for i, r in enumerate([0.19, 0.05] * 4)][::-1])],
              purge=[*[sym([(0.055 * math.cos(t - 0.5), 0.055 * math.sin(t - 0.5)), (0.18 * math.cos(t - 0.5), 0.18 * math.sin(t - 0.5)), (0.19 * math.cos(t), 0.19 * math.sin(t)), (0.18 * math.cos(t + 0.5), 0.18 * math.sin(t + 0.5)), (0.055 * math.cos(t + 0.5), 0.055 * math.sin(t + 0.5))]) for t in (math.pi / 2, math.pi / 2 + 2.094, math.pi / 2 + 4.189)], sym(poly(12, 0.032))])
    for k, v in em.items():
        o["drop_" + k] = ring.copy()
        o[f"drop_{k}_glow"] = merge(v)
    return o


def drop_faces(ob, where):
    """Removes the faces whose middle fulfils a condition."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if where(f.calc_center_median())], context="FACES")
    bm.to_mesh(ob.data)
    bm.free()


if __name__ == "__main__":
    look = "--look" in sys.argv
    W.reset()
    parts = objects()
    obs = [to_object(g, k) for k, g in parts.items()]
    print({o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs}, flush=True)
    plain = [o for o in obs if o.name.endswith(("_glow", "_cloth"))]
    solid = [o for o in obs if o not in plain]
    if look:
        x = {}
        cur = 0.0
        for o in solid:
            w = o.dimensions[0]
            base = o.name.split("_")[0]
            if o.name in ("cache_lid", "switch_arm"):
                x[o.name] = x[base]
            else:
                cur += w / 2 + 0.15
                x[o.name] = cur
                cur += w / 2 + 0.15
            o.location.x = x[o.name]
            if o.name.startswith(("rack", "drop")):
                o.location.z = 1.2
        for o in plain:
            k = o.name.removesuffix("_glow").replace("flag_cloth", "flagpole")
            o.location = bpy.data.objects[k].location
        bl.look(obs, f"{os.environ.get('PREVIEW_DIR', '/tmp')}/look_objects.jpg", cam=(cur * 0.42, -cur * 0.62, 3.4), look=(cur / 2, 0, 1.0), fov=60, res=(1800, 720), samples=12, sun=5.0)
        sys.exit()
    os.makedirs(OUT, exist_ok=True)
    # people stand right in front of the shutter: it gets a texture set of its own, and its back repeats the front
    door = bpy.data.objects["shutter"]
    solid.remove(door)
    drop_faces(door, lambda c: c.y > 0.001)
    for group, name, hi, lo in ((solid, "objects", 2048, 1024), ([door], "door", 2048, 1024)):
        bl.unwrap(group, margin=0.0014)
        bl.bake_set(group, f"{OUT}/{name}", hi, lo, edge=0.005, ao_dist=0.14)
    back = door.copy()
    back.data = door.data.copy()
    bpy.context.collection.objects.link(back)
    drop_faces(back, lambda c: c.y > -0.001)
    back.data.transform(Matrix.Rotation(math.pi, 4, "Z"))
    bl.select(back, door)
    bpy.context.view_layer.objects.active = door
    bpy.ops.object.join()
    for o in obs:
        o.data.materials.clear()
        o.data.materials.append(blender_mat("objects"))
        o.data.color_attributes.remove(o.data.color_attributes[0])
    export_glb(f"{OUT}/objects.glb", obs, vertex_color="NONE")
    print("objects done", bl.stretch_report(solid[0]), flush=True)
