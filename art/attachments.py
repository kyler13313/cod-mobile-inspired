"""Attachments and equipment. Each set shares one atlas; every object is exported as its own node at its mounting point.
Run: /opt/bpy/bin/python art/attachments.py [attach gear] [--look]"""
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))
import weapons as W
from gunparts import *
import bakelib as bl


def ring_clamp(y, z, r, mat="gunmetal"):
    return merge([lathe([(r, -7), (r + 4.5, -7), (r + 4.5, 7), (r, 7), (r, -7)], mat, (0, y, z), (-90, 0, 0), seg=28), box((24, 14, z - r), mat, (0, y, (z - r) / 2), bevel=2), *[screw(s * (r + 3), y, z + 1, 2.4) for s in (-1, 1)]])


def mount(y0, y1, w=29):
    c = (y0 + y1) / 2
    return merge([box((w, y1 - y0, 9), "gunmetal", (0, c, 3.5), bevel=1.6, seg=2), box((5, (y1 - y0) * 0.6, 9), "darksteel", (-w / 2 - 1.5, c, 2.5), bevel=1.4), cyl(4.6, 6, "darksteel", (w / 2 + 2, c, 3), (0, 90, 0), seg=14, bevel=0.8)])


def disc(r, y, z, face=-1):
    """Lens disc with a 0..1 UV across it."""
    g = cyl(r, 0.01, "lens", seg=28)
    top = prism([(r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 29)[:-1]], 0.2, "lens", axis="y").at((0, y, z))
    uv = top.co[top.li]
    top.uv = np.stack([0.5 + uv[:, 0] / (2 * r) * -face, 0.5 + (uv[:, 2] - z) / (2 * r)], 1).astype(np.float32)
    return top


def quad(w, h, y, z):
    g = prism([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], 0.2, "lens", axis="y").at((0, y, z))
    uv = g.co[g.li]
    g.uv = np.stack([0.5 + uv[:, 0] / w, 0.5 + (uv[:, 2] - z) / h], 1).astype(np.float32)
    return g


def attach():
    o = {}
    frame = lambda w, h, t, d, y, z, c: cut(bar(octa(w + 2 * t, h + 2 * t, c + t * 0.6), y - d / 2, y + d / 2, "gunmetal", z, bevel=1.0, seg=2), bar(octa(w, h, c), y - d, y + d, "void", z))
    o["reflex"] = merge([mount(-22, 24), slab2([(-22, 8), (-20, 15), (2, 17), (18, 17), (24, 8)], 27, "gunmetal", bevel=2, seg=2), frame(26, 24, 2.6, 9, 14, 31, 6), box((9, 12, 5), "grip", (0, -10, 17), bevel=1.4), screw(-14, 8, 12, 2.2), screw(14, 8, 12, 2.2), box((3, 9, 5), "accent", (-14.2, -8, 12), bevel=0.8)])
    o["reflex_lens"] = quad(25.5, 23.5, 14, 31)
    o["holo"] = merge([mount(-40, 38, 31), box((38, 84, 17), "gunmetal", (0, 0, 15), bevel=3, seg=2), frame(32, 27, 3.4, 44, 14, 38, 5), slab2([(-44, 22), (-40, 30), (-12, 33), (-12, 20)], 34, "polymer", bevel=3, seg=2), cyl(8, 20, "darksteel", (11, -38, 20), (90, 0, 0), seg=18, bevel=1.4),
                       *[box((4, 9, 6), "grip", (-19.5, -26 + i * 13, 15), bevel=1.2) for i in range(3)], *[screw(s * 20.5, y, 38, 2.4) for s in (-1, 1) for y in (0, 28)]])
    o["holo_lens"] = quad(31.5, 26.5, 30, 38)
    o["prism"] = merge([mount(-34, 38, 30), turned([(12.5, -60), (17, -60), (18.5, -56), (18.5, -40), (15.5, -34), (16, 26), (20.5, 40), (20.5, 70), (18.5, 72), (16, 72), (16, 60)], "gunmetal", 41, seg=28), slab2([(-36, 8), (-32, 28), (30, 28), (38, 8)], 22, "gunmetal", bevel=3, seg=2), box((15, 72, 8), "accent", (0, 2, 57.5), bevel=2.5, seg=2),
                        cyl(8, 10, "darksteel", (0, -26, 60), seg=18, bevel=1.4), cyl(8, 10, "darksteel", (19, -8, 41), (0, 90, 0), seg=18, bevel=1.4), turned([(12.5, -66), (18, -66), (18, -58), (12.5, -58)], "rubber", 41, seg=28)])
    o["prism_lens"] = merge([disc(12.6, -57, 41), disc(16.2, 62, 41, 1)])
    o["scope"] = merge([ring_clamp(-46, 46, 15), ring_clamp(44, 46, 15), mount(-62, 60, 26), turned([(17, -152), (21, -152), (22.5, -148), (22.5, -112), (19, -104), (15, -96), (15, 72), (28, 120), (28, 176), (26, 180), (24, 180), (24, 166)], "gunmetal", 46, seg=32), turned([(15, -94), (20, -94), (20, -80), (15, -80)], "grip", 46, seg=28),
                        box((34, 32, 34), "gunmetal", (0, 0, 46), bevel=7, seg=3), cyl(11.5, 20, "darksteel", (0, 0, 72), seg=24, bevel=1.6), cyl(11.5, 20, "darksteel", (26, 0, 46), (0, 90, 0), seg=24, bevel=1.6), cyl(10, 14, "darksteel", (-23, 0, 46), (0, 90, 0), seg=24, bevel=1.6), turned([(17, -164), (23.5, -164), (23.5, -148), (17, -148)], "rubber", 46, seg=32)])
    o["scope_lens"] = merge([disc(17.2, -146, 46), disc(24.2, 168, 46, 1)])
    o["suppressor"] = merge([turned([(0, -6), (12, -6), (14, 0), (19, 6), (19.5, 12), (19.5, 158), (17.5, 164), (5, 164), (5, 150), (0, 150)], "gunmetal", 0, seg=28), *[rod(19.9, 24 + i * 9, 29 + i * 9, "darksteel", 0, seg=28, bevel=0.6) for i in range(4)]])
    o["comp"] = merge([muzzle_brake(-4, 0, 15, 62, 3, style="brake")])
    o["vgrip"] = merge([box((27, 60, 10), "polymer", (0, 0, -3), bevel=2.5, seg=2), slab2([(-15, -4), (-17, -50), (-15, -88), (15, -88), (17, -50), (15, -4)], 29, "polymer", bevel=9, seg=3), *[box((30.5, 35, 4), "grip", (0, 0, -24 - i * 9), bevel=1.8) for i in range(6)], box((28, 33, 5), "polymer", (0, 0, -90), bevel=2, seg=2), pin(20, -3, 2.6, 27)])
    o["agrip"] = merge([box((27, 110, 9), "polymer", (0, 6, -3), bevel=2.5, seg=2), slab2([(-46, -4), (-44, -40), (-36, -46), (-26, -40), (54, -8), (58, -4)], 26, "polymer", bevel=7, seg=3), slab2([(-38, -12), (-36, -36), (20, -14), (18, -10)], 27.6, "grip", bevel=2, seg=2), pin(44, -3, 2.6, 27)])
    o["laser"] = merge([box((17, 66, 26), "polymer", (-8, 0, 2), bevel=3.5, seg=2), cyl(6.5, 8, "darksteel", (-9, 35, 8), (-90, 0, 0), seg=16, bevel=1), cyl(4, 1.5, "lens", (-9, 39.4, 8), (-90, 0, 0), seg=14), cyl(5, 6, "darksteel", (-9, 34, -5), (-90, 0, 0), seg=16, bevel=1), box((10, 12, 4), "accent", (-8, -16, 16), bevel=1), pipe([(-8, -32, 2), (-8, -52, 4), (4, -74, 20), (6, -120, 26)], 2.2, "rubber", seg=6, bend=14)])
    return o


def gear():
    o = {}
    o["frag"] = merge([blob((58, 58, 66), "olive", e=(0.95, 0.85), seg=(20, 12)), *[lathe([(28.2 * math.cos(t) + 0.8, 32 * math.sin(t) - 1.5), (28.2 * math.cos(t) + 0.8, 32 * math.sin(t) + 1.5)], "gunmetal", seg=20) for t in (-0.5, 0, 0.5)], cyl(11, 16, "darksteel", (0, 0, 38), seg=18, bevel=1.5), box((12, 30, 5), "steel", (0, 9, 48), (-14, 0, 0), bevel=1), sweep(rounded([(0, 20, 46), (0, 34, 30), (0, 36, -14)], 12, 4), rect(11, 2.6, 0.6), "steel", up=(1, 0, 0)), lathe([(11, -1.2), (13.4, -1.2), (13.4, 1.2), (11, 1.2), (11, -1.2)], "steel", (-12, -8, 42), (90, 0, 30), seg=20)])
    can = lambda col: merge([cyl(25, 104, "gunmetal", seg=28, bevel=3, bseg=2), cyl(25.5, 22, col, (0, 0, 16), seg=28), cyl(25.6, 4, "grey", (0, 0, -6), seg=28), *[cyl(3.4, 2, "void", (math.cos(a) * 16, math.sin(a) * 16, 52), seg=10) for a in np.arange(4) * math.pi / 2], cyl(10, 14, "darksteel", (0, 0, 58), seg=16, bevel=1.5), sweep(rounded([(0, 6, 64), (0, 30, 56), (0, 31, -20)], 12, 4), rect(11, 2.6, 0.6), "steel", up=(1, 0, 0)), lathe([(11, -1.2), (13.4, -1.2), (13.4, 1.2), (11, 1.2), (11, -1.2)], "steel", (-10, -8, 60), (90, 0, 30), seg=20)])
    o["smoke"] = can("grey")
    o["flash"] = can("accent")
    o["charge"] = merge([box((380, 260, 110), "olive", (0, 0, 55), bevel=14, seg=3), box((386, 266, 8), "gunmetal", (0, 0, 74), bevel=2), *[box((34, 14, 26), "darksteel", (x, -134, 72), bevel=3, seg=2) for x in (-120, 120)], box((200, 130, 18), "polymer", (-40, 10, 114), bevel=6, seg=2), box((130, 46, 4), "lens", (-56, 42, 124), bevel=1),
                         *[box((18, 18, 7), "grip", (-98 + (i % 4) * 27, -4 - (i // 4) * 25, 125), bevel=3, seg=2) for i in range(8)], box((58, 150, 34), "fde", (126, 8, 124), bevel=6, seg=2), box((64, 18, 38), "grip", (126, 40, 125), bevel=4), box((64, 18, 38), "grip", (126, -24, 125), bevel=4),
                         pipe([(60, 60, 122), (80, 86, 150), (120, 70, 146)], 3, "accent", bend=16), pipe([(60, 40, 122), (84, 60, 160), (130, 30, 146)], 3, "copper", bend=16), pipe([(60, 20, 122), (78, 20, 150), (110, 0, 146)], 3, "rubber", bend=16), cyl(7, 14, "accent", (40, -36, 126), seg=14, bevel=2), pipe([(-60, -130, 60), (-60, -160, 60), (60, -160, 60), (60, -130, 60)], 7, "grip", bend=12)])
    blade = prism([(0, -14), (128, -14), (160, 2), (172, 15), (150, 15), (60, 13), (0, 13)], 5, "steel", axis="x", bevel=1.9, seg=1)
    o["knife"] = merge([blade, box((1.2, 96, 3), "void", (2.7, 62, 5), bevel=0.4), box((1.2, 96, 3), "void", (-2.7, 62, 5), bevel=0.4), box((16, 9, 46), "darksteel", (0, -3, 0), bevel=3, seg=2), slab2([(-8, 15), (-8, -15), (-40, -18), (-70, -14), (-116, -19), (-122, 14), (-60, 17)], 22, "grip", bevel=7, seg=3), *[box((23.5, 4, 26), "polymer", (0, -28 - i * 15, -1), bevel=1.6) for i in range(5)], cyl(5, 24, "darksteel", (0, -112, -2), (0, 90, 0), seg=14, bevel=1)])
    o["syringe"] = merge([cyl(11, 92, "grey", (0, 0, 0), (-90, 0, 0), seg=20, bevel=2), cyl(11.6, 40, "lens", (0, 6, 0), (-90, 0, 0), seg=20, bevel=1), cyl(13.5, 12, "accent", (0, -44, 0), (-90, 0, 0), seg=20, bevel=2), cyl(6, 22, "darksteel", (0, 54, 0), (-90, 0, 0), seg=14, bevel=1.5), cyl(1.2, 34, "steel", (0, 78, 0), (-90, 0, 0), seg=8), cyl(8, 26, "grip", (0, -62, 0), (-90, 0, 0), seg=16, bevel=3, bseg=2)])
    return o


def run(name, look):
    W.reset()
    parts = dict(attach=attach, gear=gear)[name]()
    obs = [to_object(g.at(scale=0.001), k) for k, g in parts.items()]
    print(name, {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs}, flush=True)
    if look:
        x = 0.0
        for o in obs:
            if not o.name.endswith("_lens"):
                x += o.dimensions[0] / 2 + 0.03
            o.location.x = x
            if not o.name + "_lens" in parts:
                x += o.dimensions[0] / 2
        bl.look(obs, f"{os.environ.get('PREVIEW_DIR', '/tmp')}/look_{name}.jpg", cam=(x * 0.5 - 0.25, -x * 0.95, x * 0.55), look=(x / 2, 0, 0), fov=52, res=(1500, 560), samples=10)
        return
    lenses = [o for o in obs if o.name.endswith("_lens")]
    solid = [o for o in obs if o not in lenses]
    bl.unwrap(solid, margin=0.0022)
    out = os.path.join(W.OUT, name)
    bl.bake_set(solid, out, 2048 if name == "attach" else 1024, 512)
    W.finish(out, obs, {}, name)
    print(name, "done", bl.stretch_report(solid[0]), flush=True)


if __name__ == "__main__":
    for n in [a for a in sys.argv[1:] if not a.startswith("--")] or ["attach", "gear"]:
        run(n, "--look" in sys.argv)
