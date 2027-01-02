"""Level construction: geometry, collision, lamps and gameplay markers go in; baked light and a file Godot can read come out.

A level script creates Map(name), calls floor / wall / put / lamp / ..., then finish(). Output in game/maps/<name>/:
  light.webp, dir.webp    baked light (square root of irradiance / pi over the range) and its direction; alpha of dir = open to the sky
  radar.webp              top view for the minimap
and in art/out/<name>/ (not kept in git): mesh.bin + map.json with render chunks, glass, decals, collision, occluders, lamps, markers and light
probes, which game/tools/build_map.gd turns into the playable scene.
Large surfaces use a lightmap atlas; props store baked light per vertex.
"""
import json
import math
import os
import sys
import time

import bpy  # must come before bmesh
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from PIL import Image

from modlib import *
from modlib import MATS, Geo, _emit
from pack import LAYERS

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.join(HERE, "..", "game", "assets")
# mean base colour of each surface, linear, for light bouncing between walls
MEAN = {}
COLORS = dict(sodium=(1.0, 0.50, 0.16), warm=(1.0, 0.72, 0.42), led=(0.78, 0.89, 1.0), fluor=(0.82, 1.0, 0.90), red=(1.0, 0.08, 0.04), blue=(0.18, 0.45, 1.0), green=(0.25, 1.0, 0.45), violet=(0.55, 0.25, 1.0), teal=(0.2, 0.9, 0.85))


def lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def hexc(h):
    """#rrggbb -> linear tint."""
    h = h.lstrip("#")
    return tuple(float(x) for x in lin([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]))


class Prop:
    """Geometry with its own collision boxes [(size, loc, rotz)], so that it can be placed many times."""

    def __init__(s, geo, solids=(), surf="metal", lit="vx"):
        s.geo, s.solids, s.surf, s.lit = merge(geo) if isinstance(geo, (list, tuple)) else geo, list(solids), surf, lit


class Map:
    def __init__(s, name, title, **k):
        s.name, s.title = name, title
        s.parts = []  # (geo, lit, zone, dens)
        s.soup = {}  # surface -> [triangles]
        s.occ = []
        s.lamps, s.marks, s.sheets, s.decals = [], {}, [], []
        s.zone = "main"
        s.footprints = []  # for the radar picture
        s.geos = {}  # object name -> (geometry, texel density per face)
        s.opt = dict(sky=None, sky_power=1.0, range=8.0, gain=1.0, cell=14.0, res=2048, pages=2, moon=None, wet=0.0, snow=0.0) | k

    # ------------------------------------------------ building blocks

    def add(s, geo, lit="lm", dens=1.0, col=None, surf="concrete", zone=None):
        geo = merge(geo) if isinstance(geo, (list, tuple)) else geo
        s.parts.append((geo, lit, zone or s.zone, dens))
        if col == "mesh":
            s.soup.setdefault(surf, []).append(tris_of(geo))
        elif col:
            for c in col:
                s.solid(*c, surf=surf)
        return geo

    def solid(s, size, loc, rot=0, surf="concrete", occ=False, show=True):
        """Collision box: size, centre, rotation about Z in degrees (or XYZ tuple)."""
        r = rot if isinstance(rot, (tuple, list)) else (0, 0, rot)
        g = box(size, "concrete", loc, r, bevel=0)
        s.soup.setdefault(surf, []).append(tris_of(g))
        if occ:
            s.occ.append(tris_of(box([max(x - 0.1, 0.02) for x in size], "concrete", loc, r, bevel=0)))
        if show and size[2] > 0.5 and loc[2] - size[2] / 2 < 1.3 < loc[2] + size[2] / 2:
            q = box(size, "concrete", loc, r, bevel=0).co
            s.footprints.append((q[np.argsort(q[:, 2])[:4], :2].tolist(), loc[2] + size[2] / 2))

    def put(s, prop, loc=(0, 0, 0), rot=0, scale=1.0, lit=None, zone=None, tint=None, solid=True, dens=1.0):
        r = rot if isinstance(rot, (tuple, list)) else (0, 0, rot)
        loc = tuple(loc) if len(loc) == 3 else (*loc, 0)
        s.parts.append((prop.geo.at(loc, r, scale, tint), lit or prop.lit, zone or s.zone, dens))
        if solid:
            a = math.radians(r[2])
            for size, c, rz in prop.solids:
                p = (loc[0] + (c[0] * math.cos(a) - c[1] * math.sin(a)) * scale, loc[1] + (c[0] * math.sin(a) + c[1] * math.cos(a)) * scale, loc[2] + c[2] * scale)
                rr = (rz[0], rz[1], rz[2] + r[2]) if isinstance(rz, (tuple, list)) else rz + r[2]
                s.solid([x * scale for x in size], p, rr, surf=prop.surf, occ=min(sorted(size)[1:]) * scale > 1.9)

    def wall(s, p0, p1, z0, z1, t, mats, holes=(), surf="concrete", tint=1.0, dens=1.0, occ=True, **k):
        """Wall with openings. Collision and occlusion follow the solid cells."""
        g = wall(p0, p1, z0, z1, t, mats, holes, tint=tint, **k)
        s.add(g, dens=dens)
        d = np.subtract(p1, p0).astype(float)
        L = float(np.hypot(*d))
        u = d / L
        ang = math.degrees(math.atan2(d[1], d[0]))
        S = sorted({0.0, L, *(float(x) for h in holes for x in h[:2] if 0 < x < L)})
        for a, b in zip(S, S[1:]):
            # merge vertically around the holes that cover this strip
            cuts = sorted([(h[2], h[3]) for h in holes if h[0] - 1e-6 < (a + b) / 2 < h[1] + 1e-6])
            z = z0
            for c0, c1 in cuts + [(z1, z1)]:
                if c0 - z > 0.02:
                    c = np.asarray(p0) + u * (a + b) / 2
                    s.solid((b - a, t, c0 - z), (c[0], c[1], (z + c0) / 2), ang, surf=surf, occ=occ and b - a > 0.8 and c0 - z > 1.2)
                z = max(z, c1)

    def floor(s, x0, x1, y0, y1, z, mat, holes=(), t=0.0, under=None, tint=1.0, surf="concrete", dens=1.0, col=True, cell=8.0, lit="lm", under_tint=None):
        """Horizontal surface with rectangular holes (x0, x1, y0, y1). t > 0 gives it thickness with an underside."""
        X = sorted({x0, x1, *(h for q in holes for h in q[:2] if x0 < h < x1)})
        Y = sorted({y0, y1, *(h for q in holes for h in q[2:] if y0 < h < y1)})
        fine = lambda A: sorted({*A, *(a + (b - a) * i / n for a, b in zip(A, A[1:]) for n in [max(1, math.ceil((b - a) / cell))] for i in range(n))})
        X, Y = fine(X), fine(Y)
        on = lambda x, y: not any(h[0] < x < h[1] and h[2] < y < h[3] for h in holes)
        out = []
        for top, m, ti in ((True, mat, tint), (False, under, under_tint if under_tint is not None else tint)):
            if m is None:
                continue
            bm = bmesh.new()
            vs = {}
            zz = z if top else z - t
            V = lambda i, j: vs[(i, j)] if (i, j) in vs else vs.setdefault((i, j), bm.verts.new((X[i], Y[j], zz)))
            for i in range(len(X) - 1):
                for j in range(len(Y) - 1):
                    if on((X[i] + X[i + 1]) / 2, (Y[j] + Y[j + 1]) / 2):
                        q = (V(i, j), V(i + 1, j), V(i + 1, j + 1), V(i, j + 1))
                        bm.faces.new(q if top else q[::-1])
            out.append(_emit(bm, m, tint=ti, jitter=False))
        g = merge(out)
        s.add(g, dens=dens, lit=lit)
        if col:
            s.soup.setdefault(surf, []).append(tris_of(g))
        if t and holes:  # edges around the holes
            for h in holes:
                for a, b in (((h[0], h[2]), (h[1], h[2])), ((h[1], h[2]), (h[1], h[3])), ((h[1], h[3]), (h[0], h[3])), ((h[0], h[3]), (h[0], h[2]))):
                    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                    if x0 < mid[0] < x1 and y0 < mid[1] < y1:
                        s.add(strip((a[0], a[1], z - t), (b[0], b[1], z - t), t, under or mat, tint), lit="vx", col="mesh", surf=surf)
        return g

    def lamp(s, pos, color="led", power=60, kind="point", aim=(0, 0, -1), angle=120, size=0.15, glow=0.6, cone=0.0, flicker=0.0, zone=None, shape=None):
        """A baked light source. power is in watts as Blender understands them. glow: size of the halo in metres. cone: length of a visible shaft."""
        c = COLORS[color] if isinstance(color, str) else color
        s.lamps.append(dict(pos=tuple(map(float, pos)), color=c, power=power, kind=kind, aim=aim, angle=angle, size=size, glow=glow, cone=cone, flicker=flicker, shape=shape))

    def pane(s, a, b, z0, z1, kind="glass", tint=(0.5, 0.6, 0.62), dirt=0.5, solid=False):
        """Upright see-through sheet between two 2D points: glass or chain link."""
        s.sheets.append(((*a, z0), (*b, z0), (*b, z1), (*a, z1), kind, tint, dirt))
        if solid:
            c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (z0 + z1) / 2)
            s.solid((math.dist(a, b), 0.04, z1 - z0), c, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), surf="glass" if kind == "glass" else "metal", show=False)

    def grating(s, x0, x1, y0, y1, z, tint=(0.30, 0.32, 0.33)):
        """Open steel floor: you can see and shine light through it, but not fall through."""
        s.sheets.append(((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), "grate", tint, 0.5))
        s.solid((x1 - x0, y1 - y0, 0.06), ((x0 + x1) / 2, (y0 + y1) / 2, z - 0.03), surf="grate", show=False)
        from props import beam, merge
        g = [beam((x0, y, z - 0.03), (x1, y, z - 0.03), 0.03, 0.06, "steel", "#565d60") for y in (y0, y1)] + [beam((x, y0, z - 0.03), (x, y1, z - 0.03), 0.03, 0.06, "steel", "#565d60") for x in np.arange(x0, x1 + 0.01, max(0.5, (x1 - x0) / max(1, round((x1 - x0) / 1.2))))]
        s.add(merge(g), lit="vx")

    def stairs(s, x, y, z, rot, n, rise, run, w, mat="concrete", c=None, closed=True, rails=(), rail_c="#a5832c"):
        """Flight climbing along +Y before rotation; walking happens on a smooth ramp. rails: -1 left, 1 right."""
        import props
        g = [props.steps(n, rise, run, w, mat, c, closed)]
        L, H = n * run, n * rise
        for side in rails:
            g.append(props.railing([(side * (w / 2 - 0.05), 0, 0), (side * (w / 2 - 0.05), L, H)], c=rail_c, kick=False))
        s.add(merge(g).at((x, y, z), (0, 0, rot)), lit="vx")
        o = run * 0.5
        ramp = [prism([(-o, 0), (L - o, H), (L, H), (L, H - 0.25 if not closed else 0), (0 if closed else 0.3, 0)], w, "concrete")]
        for side in rails:
            ramp.append(box((0.05, math.hypot(L, H), 1.0), "concrete", (side * (w / 2 - 0.02), L / 2, H / 2 + 0.55), (math.degrees(math.atan2(H, L)), 0, 0), bevel=0))
        s.soup.setdefault("metal" if not closed else "concrete", []).append(tris_of(merge(ramp).at((x, y, z), (0, 0, rot))))

    def rail(s, path, c="#a5832c", solid=True, kick=True):
        import props
        s.add(props.railing(path, c=c, kick=kick), lit="vx")
        if solid:
            for a, b in zip(path, path[1:]):
                s.solid((math.dist(a[:2], b[:2]), 0.06, 1.05), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 + 0.52), math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), surf="metal", show=False)

    def fence(s, a, b, z=0.0, h=2.5, barb=True, solid=True):
        import props
        s.add(props.fence_posts((*a, z), (*b, z), h, barb=barb), lit="vx")
        s.pane(a, b, z + 0.06, z + h, "chain", (0.42, 0.44, 0.45), 0.5, solid=solid)

    def door(s, x, y, z, rot, w=1.1, h=2.15, t=0.2, leaf=None, c="#55666a", window=False, both=False):
        """Frame for an opening, with an optional leaf standing open at `leaf` degrees."""
        import props
        g = [props.door_frame(w, h, t)]
        if leaf is not None:
            k = w / 2 - 0.04 if both else w - 0.08
            d = props.door_leaf(k, h - 0.05, c, window)
            g.append(d.at((-w / 2 + 0.04, 0, 0), (0, 0, leaf)))
            if both:
                g.append(d.at((0, 0, 0), (0, 0, 0), (-1, 1, 1)).at((w / 2 - 0.04, 0, 0), (0, 0, -leaf)))
        s.add(merge(g).at((x, y, z), (0, 0, rot)), lit="vx")
        if leaf is not None:
            a = math.radians(rot)
            for sx, lf in ((-1, leaf), (1, 180 - leaf)) if both else ((-1, leaf),):
                px, py = sx * (w / 2 - 0.04) + math.cos(math.radians(lf)) * k / 2, math.sin(math.radians(lf)) * k / 2
                s.solid((k, 0.05, h - 0.05), (x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a), z + h / 2), rot + lf, surf="metal", show=False)

    def window(s, x, y, z, rot, w, h, t=0.2, nx=2, nz=1, glass=True, dirt=0.5, way=True):
        """Window in an opening; (x, y, z) is the bottom centre. way: soldiers can break it and jump through. False where nothing lies behind."""
        import props
        s.add(props.window_frame(w, h, t, nx, nz).at((x, y, z), (0, 0, rot)), lit="vx")
        if glass:
            a = math.radians(rot)
            d = np.array([math.cos(a), math.sin(a)]) * (w / 2 - 0.05)
            s.pane((x - d[0], y - d[1]), (x + d[0], y + d[1]), z + 0.06, z + h - 0.06, dirt=dirt, solid=True)
        if way:
            s.mark("windows", [float(v) for v in (x, y, z, rot, w, h, t)] + [bool(glass)])

    def decal(s, name, pos, size, rot=0.0, n=(0, 0, 1), tint=(1, 1, 1), alpha=1.0, glow=0.0):
        """Flat marking from the decal atlas, facing n. rot turns it in its own plane."""
        s.decals.append((name, tuple(map(float, pos)), (size, size) if np.isscalar(size) else size, rot, n, tint, alpha, glow))

    def _spin(s, x, y, rot, lx, ly):
        a = math.radians(rot)
        return x + lx * math.cos(a) - ly * math.sin(a), y + lx * math.sin(a) + ly * math.cos(a)

    def post(s, x, y, rot, power=900, h=6.2, arm=1.5, color="sodium", z=0.0, **k):
        """Street lamp leaning along its local -Y."""
        import props
        s.put(props.post_lamp(h, arm, "#ffb057" if color == "sodium" else "#dfeaff" if color == "led" else "#ffe6c2"), (x, y, z), rot)
        px, py = s._spin(x, y, rot, 0, -arm)
        s.lamp((px, py, z + h - 0.02), color, power, "spot", angle=155, size=0.16, glow=1.5, cone=h - 0.3, **k)

    def bulk(s, x, y, z, rot, power=60, color="warm", **k):
        """Caged lamp on a wall; rot 0 faces -Y."""
        import props
        s.put(props.bulkhead({"warm": "#ffd9a0", "sodium": "#ffb057", "red": "#ff3a20", "led": "#e4f0ff", "green": "#7dffb0"}.get(color, "#ffd9a0")), (x, y, z), rot)
        px, py = s._spin(x, y, rot, 0, -0.24)
        s.lamp((px, py, z), color, power, "point", size=0.07, glow=0.55, **k)

    def batten(s, x, y, z, rot=0, power=34, color="fluor", L=1.25, on=True, **k):
        """Fluorescent fitting under a ceiling."""
        import props
        s.put(props.tube(L, {"fluor": "#e4fff2", "led": "#e4f0ff", "warm": "#ffe2b8", "blue": "#7fb4ff", "red": "#ff4a30", "teal": "#8ff5ea"}.get(color, "#e4fff2"), 15 if on else 0), (x, y, z), rot)
        if on:
            s.lamp((x, y, z - 0.10), color, power, "area", shape=(L, 0.14) if rot % 180 == 0 else (0.14, L), glow=0.9, **k)

    def bay(s, x, y, z, power=700, color="warm", drop=0.8, **k):
        """Bell lamp hanging from a roof."""
        import props
        s.put(props.highbay(drop=drop), (x, y, z))
        s.lamp((x, y, z - drop - 0.46), color, power, "spot", angle=140, size=0.2, glow=1.3, cone=min(6.0, z - drop - 1.0), **k)

    def beam_lamp(s, x, y, z, rot, aim, power=900, color="led", angle=80, **k):
        """Floodlight; rot turns the fitting, aim is the direction of the light."""
        import props
        s.put(props.flood(), (x, y, z), rot)
        px, py = s._spin(x, y, rot, 0, -0.34)
        s.lamp((px, py, z - 0.12), color, power, "spot", aim=aim, angle=angle, size=0.14, glow=1.6, cone=k.pop("cone", 5.0), **k)

    def mark(s, key, *v):
        s.marks.setdefault(key, []).extend(v)

    # ------------------------------------------------ output

    def finish(s, draft="--draft" in sys.argv, look=None):
        t0 = time.time()
        out = os.path.join(HERE, "..", "game", "maps", s.name)
        raw = os.path.join(HERE, "out", s.name)
        os.makedirs(out, exist_ok=True)
        os.makedirs(raw, exist_ok=True)
        if "--marks" in sys.argv:  # only spawns, uses or windows changed: keep everything that was baked
            with open(f"{raw}/map.json") as f:
                doc = json.load(f)
            doc["marks"] = s.marks
            with open(f"{raw}/map.json", "w") as f:
                json.dump(doc, f, separators=(",", ":"), default=lambda o: o.tolist() if hasattr(o, "tolist") else float(o))
            print(f"{s.name}: marks rewritten, {len(s.marks.get('windows', []))} windows", flush=True)
            return
        for o in list(bpy.data.objects):  # Blender starts with a cube, a lamp and a camera of its own: they would be baked into the level
            bpy.data.objects.remove(o)
        load_means()
        chunks = {}
        for geo, lit, zone, dens in s.parts:
            if lit == "vx" and zone != "far":
                geo = fine(geo)
            c = (geo.co.min(0) + geo.co.max(0)) / 2
            cell = s.opt["cell"]
            k = (zone, int(c[0] // cell), int(c[1] // cell), lit)
            chunks.setdefault(k, []).append((geo, dens))
        obs = []
        for k, v in sorted(chunks.items(), key=lambda kv: str(kv[0])):
            g = merge([x[0] for x in v])
            ob = to_object(g, "%s_%d_%d_%s" % k, sharp=40)
            ob["lit"], ob["page"] = k[3], 0
            dens = np.concatenate([np.full(len(x[0].fs), x[1], np.float32) for x in v])
            add_attributes(ob, g, dens)
            s.geos[ob.name] = (g, dens)
            obs.append(ob)
        load = [0.0] * s.opt["pages"]  # spread the large surfaces evenly over the atlas pages
        for a, ob in sorted(((sum(p.area for p in o.data.polygons), o) for o in obs if o["lit"] == "lm"), key=lambda q: -q[0]):
            ob["page"] = load.index(min(load))
            load[ob["page"]] += a
        tr = sum(len(p.vertices) - 2 for o in obs for p in o.data.polygons)
        print(f"{s.name}: {len(obs)} chunks, {tr} triangles, {time.time() - t0:.0f}s", flush=True)
        decal = s.decal_object()
        glass, mesh = s.sheet_object(['glass'], 'glass'), s.sheet_object(['chain', 'grate'], 'mesh')
        lights = s.blender_lights()
        world(s.opt["sky"], s.opt.get("sky_bake", s.opt["sky_power"]))  # sky_bake: brighter than it looks, for light that bounces off moonlit snow
        if look:
            return obs, decal, glass, mesh
        res = 512 if draft else s.opt["res"]
        spp = (20, 10, 8, 24) if draft else (40, 24, 10, 40)
        bk = Bake(s, obs, [o for o in (decal, glass, mesh) if o], res, spp, s.opt["pages"])
        bk.atlas()
        again = "--props" in sys.argv  # only small parts changed: walls and floors keep the light they have
        light, direc = (None, None) if again else bk.pages()
        bk.vertices()
        soup = np.concatenate([t for k in s.soup.values() for t in k])
        bvh = BVHTree.FromPolygons(soup.reshape(-1, 3).tolist(), np.arange(len(soup) * 3).reshape(-1, 3).tolist(), all_triangles=True)
        probes = bk.probe_grid(bvh)
        s.survey(bvh)
        if not again:
            save_img(f"{out}/light.webp", np.sqrt(np.clip(np.concatenate(light, 1) / s.opt["range"], 0, 1)))
            save_img(f"{out}/dir.webp", np.concatenate(direc, 1), lossless=False)
        write(raw, s, obs, dict(decals=decal, glass=glass, mesh=mesh), probes)
        s.radar(f"{out}/radar.webp")
        print(f"{s.name}: done in {time.time() - t0:.0f}s", flush=True)

    def survey(s, bvh):
        """Where soldiers can take cover, and how high the first roof is above each point (keeps rain outside)."""
        x0, x1, y0, y1 = s.opt["bounds"]
        ray = lambda p, d, l: bvh.ray_cast(Vector(p), Vector(d), l)
        down = Vector((0, 0, -1))
        hx, hy = int((x1 - x0) * 2), int((y1 - y0) * 2)
        roof = np.full((hy, hx), -50.0, np.float32)
        for j in range(hy):
            for i in range(hx):
                h = bvh.ray_cast(Vector((x0 + (i + 0.5) / 2, y1 - (j + 0.5) / 2, 60)), down, 90)
                if h[0]:
                    roof[j, i] = h[0].z
        spots = []
        for fl in s.opt.get("floors", [0.0]):
            for x in np.arange(x0 + 0.6, x1, 0.8):
                for y in np.arange(y0 + 0.6, y1, 0.8):
                    h = ray((x, y, fl + 1.0), down, 1.3)
                    if h[0] is None or h[1].z < 0.9:
                        continue
                    z = h[0].z
                    if ray((x, y, z + 0.3), (0, 0, 1), 1.6)[0] is not None:
                        continue
                    best = None
                    for k in range(8):
                        a = k * math.pi / 4
                        d = (math.cos(a), math.sin(a), 0)
                        lo = ray((x, y, z + 0.55), d, 0.85)
                        if lo[0] is None:
                            if best is None and ray((x, y, z + 0.55), d, 0.36)[0] is not None:
                                best = False
                            continue
                        if lo[3] < 0.30:
                            best = False
                            break
                        # useful when one can shoot over it, or step out beside it
                        over = ray((x, y, z + 1.45), d, 4.0)[0] is None
                        side = any(ray((x + math.cos(a + t) * 0.9, y + math.sin(a + t) * 0.9, z + 1.2), d, 5.0)[0] is None and ray((x, y, z + 1.0), (math.cos(a + t), math.sin(a + t), 0), 0.9)[0] is None for t in (math.pi / 2, -math.pi / 2))
                        if over or side:
                            best = (d, over) if not best else best
                    if best:
                        spots.append((x, y, z, *best[0][:2], best[1]))
        keep = []
        for p in sorted(spots, key=lambda p: -p[5]):
            if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 + (p[2] - q[2]) ** 2 > 2.2 for q in keep):
                keep.append(p)
        print(f"  {len(keep)} cover spots", flush=True)
        s.cover, s.roof = keep, roof

    def blender_lights(s):
        for i, l in enumerate(s.lamps):
            kind = {"point": "POINT", "spot": "SPOT", "area": "AREA"}[l["kind"]]
            d = bpy.data.lights.new(f"lamp{i}", kind)
            d.energy, d.color = l["power"], l["color"]
            if kind == "AREA":
                d.shape = "RECTANGLE"
                d.size, d.size_y = l["shape"] or (l["size"], l["size"])
            else:
                d.shadow_soft_size = l["size"]
            if kind == "SPOT":
                d.spot_size, d.spot_blend = math.radians(l["angle"]), 0.55
            o = bpy.data.objects.new(f"lamp{i}", d)
            o.location = l["pos"]
            o.rotation_euler = Vector(l["aim"]).to_track_quat("-Z", "Y").to_euler()
            bpy.context.scene.collection.objects.link(o)
        if s.opt["moon"] and s.opt["moon"].get("bake"):
            m = s.opt["moon"]
            d = bpy.data.lights.new("moon", "SUN")
            d.energy, d.color, d.angle = m["power"] * math.pi, m["color"], 0.03
            o = bpy.data.objects.new("moon", d)
            o.rotation_euler = Vector(m["aim"]).to_track_quat("-Z", "Y").to_euler()
            bpy.context.scene.collection.objects.link(o)

    def decal_object(s):
        if not s.decals:
            return None
        from decals import RECT
        parts, tints = [], []
        for name, pos, size, rot, n, tint, alpha, glow in s.decals:
            u0, v0, u1, v1 = RECT[name]
            n = Vector(n).normalized()
            up = Vector((0, 0, 1)) if abs(n.z) < 0.9 else Vector((0, 1, 0))
            x = up.cross(n).normalized()
            y = n.cross(x)
            c, sn = math.cos(math.radians(rot)), math.sin(math.radians(rot))
            x, y = x * c + y * sn, y * c - x * sn
            nx, ny = max(1, round(size[0] / 0.7)), max(1, round(size[1] / 0.7))
            co = [np.array(Vector(pos) + n * 0.004 + x * (i / nx - 0.5) * size[0] + y * (j / ny - 0.5) * size[1]) for j in range(ny + 1) for i in range(nx + 1)]
            li, uv = [], []
            for j in range(ny):
                for i in range(nx):
                    for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                        li.append(b * (nx + 1) + a)
                        uv.append((u0 + (u1 - u0) * a / nx, v1 + (v0 - v1) * b / ny))
            f = nx * ny
            parts.append(Geo(np.array(co, np.float32), np.array(li, np.int32), np.full(f, 4, np.int32), np.array(uv, np.float32), np.full(f, mat_id("smooth"), np.int32), np.tile(np.asarray(tint, np.float32), (f * 4, 1))))
            tints += [(alpha, glow)] * (f * 4)
        ob = to_object(merge(parts), "decals", weighted=False)
        add_attributes(ob, merge(parts), np.ones(len(ob.data.polygons), np.float32))
        s.geos[ob.name] = (merge(parts), np.ones(len(ob.data.polygons), np.float32))
        ob["lit"] = "vx"
        ob["page"] = 0
        a = np.array(tints, np.float32)
        ob["_alpha"] = a.ravel().tolist()
        ob.hide_render = False
        ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
        return ob

    def sheet_object(s, kinds, name):
        """See-through surfaces, cut into pieces of about 1.2 m so that they catch the baked light."""
        parts, extra = [], []
        for a, b, c, d, kind, tint, dirt in s.sheets:
            if kind not in kinds:
                continue
            A, B, C, D = (np.array(p, float) for p in (a, b, c, d))
            L, H = np.linalg.norm(B - A), np.linalg.norm(D - A)
            nx, nz = max(1, round(L / 1.2)), max(1, round(H / 1.2))
            co, li, uv = [], [], []
            for j in range(nz + 1):
                for i in range(nx + 1):
                    u, v = i / nx, j / nz
                    co.append((A * (1 - u) + B * u) * (1 - v) + (D * (1 - u) + C * u) * v)
            for j in range(nz):
                for i in range(nx):
                    for p, q in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                        li.append(q * (nx + 1) + p)
                        uv.append((p / nx * L, 1 - q / nz * H))
            f = nx * nz
            parts.append(Geo(np.array(co, np.float32), np.array(li, np.int32), np.full(f, 4, np.int32), np.array(uv, np.float32), np.full(f, mat_id("smooth"), np.int32), np.tile(np.asarray(tint, np.float32), (f * 4, 1))))
            extra += [(dirt, kinds.index(kind))] * (f * 4)
        if not parts:
            return None
        g = merge(parts)
        ob = to_object(g, name, weighted=False)
        add_attributes(ob, g, np.ones(len(ob.data.polygons), np.float32))
        s.geos[ob.name] = (g, np.ones(len(ob.data.polygons), np.float32))
        ob["lit"], ob["page"] = "vx", 0
        ob["_alpha"] = np.array(extra, np.float32).ravel().tolist()
        ob["_kind"] = 1
        ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
        return ob

    def radar(s, path):
        """Top view for the minimap: floor in slate, walls and blocks by height. North is up; covers opt bounds."""
        from PIL import ImageDraw
        x0, x1, y0, y1 = s.opt["bounds"]
        k = 1024 / max(x1 - x0, y1 - y0)
        im = Image.new("RGBA", (int((x1 - x0) * k), int((y1 - y0) * k)), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        P = lambda p: ((p[0] - x0) * k, (y1 - p[1]) * k)
        for r in s.opt.get("areas", []):
            d.rectangle((*P((r[0], r[3])), *P((r[1], r[2]))), fill=(r[4] if len(r) > 4 else (42, 50, 56)) + (215,))
        for q, top in sorted(s.footprints, key=lambda f: f[1]):
            c = np.mean(q, 0)
            q = sorted(q, key=lambda p: math.atan2(p[1] - c[1], p[0] - c[0]))
            v = (150, 160, 166) if top > 2.2 else (96, 106, 114)
            d.polygon([P(p) for p in q], fill=(*v, 255))
        im.resize((im.width // 2, im.height // 2), Image.LANCZOS).save(path, lossless=True)


def strip(a, b, h, mat, tint=1.0):
    """Vertical quad from a to b (bottom corners), facing left of the direction a -> b reversed."""
    bm = bmesh.new()
    q = [bm.verts.new(p) for p in (a, b, (b[0], b[1], b[2] + h), (a[0], a[1], a[2] + h))]
    bm.faces.new(q)
    return _emit(bm, mat, tint=tint)


def fine(g, size=2.0):
    """Cuts long four-sided faces into pieces: light that is stored in corners can only change where there is a corner."""
    st = np.concatenate([[0], np.cumsum(g.fs)[:-1]])
    nxt = np.arange(1, len(g.li) + 1)
    nxt[st + g.fs - 1] = st
    _, ei = np.unique(np.sort(np.stack([g.li, g.li[nxt]], 1), 1), axis=0, return_inverse=True)  # the edge that starts at each loop
    ei = ei.ravel()
    n = np.ones(ei.max() + 1, int)
    n[ei] = np.ceil((np.linalg.norm(g.co[g.li] - g.co[g.li[nxt]], axis=1) - 0.05) / size).clip(1)
    q = st[g.fs == 4]
    while True:  # opposite sides of a face get the same number of pieces, all the way round
        was = n.copy()
        for a, b in ((q, q + 2), (q + 1, q + 3)):
            m = np.maximum(n[ei[a]], n[ei[b]])
            np.maximum.at(n, ei[a], m)
            np.maximum.at(n, ei[b], m)
        if (n == was).all():
            break
    todo = np.maximum.reduceat(n[ei], st) > 1
    if not todo.any():
        return g
    co, at = list(g.co), {}

    def point(l, k):
        """Vertex k / n along the edge that starts at loop l, shared with the face on the other side."""
        a, b, m = int(g.li[l]), int(g.li[nxt[l]]), int(n[ei[l]])
        if k in (0, m):
            return b if k else a
        key = (a, b, k) if a < b else (b, a, m - k)
        if key not in at:
            at[key] = len(co)
            co.append(g.co[key[0]] + (g.co[key[1]] - g.co[key[0]]) * (key[2] / m))
        return at[key]

    keep = ~np.repeat(todo, g.fs)
    li, uv, lc, fs, fm = [g.li[keep]], [g.uv[keep]], [g.lc[keep]], [g.fs[~todo]], [g.fm[~todo]]
    for f in np.flatnonzero(todo):
        a, c = int(st[f]), int(g.fs[f])
        if c != 4:  # only gets the extra corners of its neighbours
            L = [(l, k) for l in range(a, a + c) for k in range(n[ei[l]])]
            t = np.array([k / n[ei[l]] for l, k in L])[:, None]
            l = np.array([l for l, _ in L])
            li.append([point(*x) for x in L])
            uv.append(g.uv[l] * (1 - t) + g.uv[nxt[l]] * t)
            lc.append(g.lc[l] * (1 - t) + g.lc[nxt[l]] * t)
            fs.append([len(L)])
            fm.append([g.fm[f]])
            continue
        nu, nv = int(n[ei[a]]), int(n[ei[a + 1]])
        id_ = np.empty((nu + 1, nv + 1), int)
        u, v = np.meshgrid(np.arange(nu + 1) / nu, np.arange(nv + 1) / nv, indexing="ij")
        w = np.stack([(1 - u) * (1 - v), u * (1 - v), u * v, (1 - u) * v], 2)
        P = w @ g.co[g.li[a:a + 4]]
        for i in range(nu + 1):
            for j in range(nv + 1):
                if j in (0, nv):
                    id_[i, j] = point(a, i) if j == 0 else point(a + 2, nu - i)
                elif i in (0, nu):
                    id_[i, j] = point(a + 3, nv - j) if i == 0 else point(a + 1, j)
                else:
                    id_[i, j] = len(co)
                    co.append(P[i, j])
        cell = lambda x: np.stack([x[:-1, :-1], x[1:, :-1], x[1:, 1:], x[:-1, 1:]], 2).reshape(nu * nv * 4, *x.shape[2:])
        li.append(cell(id_))
        uv.append(cell(w @ g.uv[a:a + 4]))
        lc.append(cell(w @ g.lc[a:a + 4]))
        fs.append([4] * (nu * nv))
        fm.append([g.fm[f]] * (nu * nv))
    join = lambda x, like: np.concatenate(x).astype(like.dtype)
    return Geo(np.array(co, np.float32), join(li, g.li), join(fs, g.fs), join(uv, g.uv), join(fm, g.fm), join(lc, g.lc))


def tris_of(g):
    """Geo -> (n, 3, 3) triangle soup (fan triangulation; faces are convex)."""
    out = []
    starts = np.concatenate([[0], np.cumsum(g.fs)[:-1]])
    for n in np.unique(g.fs):
        st = starts[g.fs == n]
        v = g.co[g.li[st[:, None] + np.arange(n)]]
        for i in range(1, n - 1):
            out.append(v[:, [0, i, i + 1]])
    return np.concatenate(out).astype(np.float32)


def load_means():
    if MEAN:
        return
    for n in LAYERS:
        if n == "smooth":
            MEAN[n] = np.array([0.61] * 3)
        else:
            a = np.asarray(Image.open(os.path.join(HERE, "textures", f"{n}_albedo.webp")).convert("RGB").resize((64, 64)), float) / 255
            MEAN[n] = lin(a).mean((0, 1))


def add_attributes(ob, g, dens):
    """Per-corner bounce colour and emission, per-face texel density, surface layer and roughness offset."""
    me = ob.data
    names = [MATS[i] for i in g.fm]
    base = np.array([MEAN[n.split(":")[0]] for n in names], np.float32)
    opts = [dict(x.split("=") for x in n.split(":")[1:] if "=" in x) for n in names]
    emi = np.array([float(o.get("glow", 0)) for o in opts], np.float32)
    layer = np.array([LAYERS.index(n.split(":")[0]) for n in names], np.int32)
    rep = np.repeat(np.arange(len(g.fs)), g.fs)
    col = np.clip(base[rep] * g.lc, 0, 0.95)
    a = me.attributes.new("alb", "FLOAT_COLOR", "CORNER")
    a.data.foreach_set("color", np.concatenate([col, emi[rep][:, None]], 1).astype(np.float32).ravel())
    me.attributes.new("dens", "FLOAT", "FACE").data.foreach_set("value", dens.astype(np.float32))
    me.attributes.new("layer", "INT", "FACE").data.foreach_set("value", layer)
    me.attributes.new("glow", "FLOAT", "FACE").data.foreach_set("value", emi)
    me.attributes.new("bare", "FLOAT", "FACE").data.foreach_set("value", np.array([1.0 if n.startswith("snow") else float(o.get("bare", 0)) for n, o in zip(names, opts)], np.float32))
    t = me.attributes.new("tint", "FLOAT_COLOR", "CORNER")
    t.data.foreach_set("color", np.concatenate([g.lc, np.ones((len(g.lc), 1), np.float32)], 1).astype(np.float32).ravel())


def world(sky, power):
    w = bpy.data.worlds.new("sky")
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    if sky:
        e = nt.nodes.new("ShaderNodeTexEnvironment")
        e.image = bpy.data.images.load(sky)
        e.image.colorspace_settings.name = "sRGB"
        tc, mp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Rotation"].default_value = (0, 0, math.pi / 2)  # middle of the picture = north
        nt.links.new(tc.outputs["Generated"], mp.inputs[0])
        nt.links.new(mp.outputs[0], e.inputs[0])
        nt.links.new(e.outputs[0], bg.inputs[0])
        bg.inputs[1].default_value = power
    else:
        bg.inputs[0].default_value = (0, 0, 0, 1)
        bg.inputs[1].default_value = 0
    bpy.context.scene.world = w


def save_img(path, a, lossless=False):
    a = (np.clip(a[::-1], 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(a, "RGBA" if a.shape[2] == 4 else "RGB").save(path, quality=96, method=4, lossless=lossless, exact=True)


# ------------------------------------------------------------------------------------------------ baking

TILT = 0.85


def basis(n):
    """Deterministic tangent frame for a normal; the same formula is used in the bake material."""
    ref = np.where(np.abs(n[..., 2:3]) < 0.9, np.array([0.0, 0.0, 1.0]), np.array([1.0, 0.0, 0.0]))
    t = np.cross(ref, n)
    t /= np.linalg.norm(t, axis=-1, keepdims=True) + 1e-9
    return t, np.cross(n, t)


class Bake:
    """Chunks are joined for baking (Blender rebuilds the whole scene for every object it bakes) and the results are dealt out again."""

    def __init__(s, m, obs, thin, res, spp, pages):
        s.m, s.res, s.spp = m, res, spp
        s.pages_ = [g for g in (s.join([o for o in obs if o["lit"] == "lm" and o["page"] == p], f"page{p}") for p in range(pages)) if g]
        s.props = [g for g in (s.join([o for o in obs if o["lit"] == "vx"], "props"), s.join(thin, "thin")) if g]
        if len(s.props) > 1 or thin:
            t = s.props[-1][0]
            t.visible_shadow = t.visible_diffuse = t.visible_glossy = False
        sc = s.sc = bpy.context.scene
        sc.render.engine = "CYCLES"
        c = sc.cycles
        c.device, c.use_adaptive_sampling = "CPU", False
        c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 4, 4, 0, 0
        c.sample_clamp_indirect, c.sample_clamp_direct = 6.0, 60.0
        c.caustics_reflective = c.caustics_refractive = False
        c.use_light_tree = True
        sc.render.threads_mode = "AUTO"
        b = sc.render.bake
        b.use_pass_color, b.use_pass_direct, b.use_pass_indirect, b.margin = False, True, True, 6
        b.margin_type = "EXTEND"
        s.mat = s.material()
        for o, _ in s.pages_ + s.props:
            o.data.materials.clear()
            o.data.materials.append(s.mat)
            o.data.polygons.foreach_set("material_index", np.zeros(len(o.data.polygons), np.int32))

    def join(s, obs, name):
        """One object made of many, and where each one's corners are in it."""
        if not obs:
            return None
        g = merge([s.m.geos[o.name][0] for o in obs])
        ob = to_object(g, "bake_" + name, sharp=40, weighted=obs[0].name not in ("decals", "glass", "mesh"))
        add_attributes(ob, g, np.concatenate([s.m.geos[o.name][1] for o in obs]))
        parts, at = [], 0
        for o in obs:
            n = len(o.data.loops)
            parts.append((o, at, at + n))
            at += n
            o.hide_render = True
        assert at == len(ob.data.loops), "joined mesh differs from its parts"
        return ob, parts

    def material(s):
        """Diffuse white-box material: bounce colour from attributes, and a normal that can be tilted or forced upwards."""
        m = bpy.data.materials.new("bake")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        N = nt.nodes.new
        L = nt.links.new
        at = N("ShaderNodeAttribute")
        at.attribute_name = "alb"
        geo = N("ShaderNodeNewGeometry")
        sep = N("ShaderNodeSeparateXYZ")
        L(geo.outputs["Normal"], sep.inputs[0])
        ab = N("ShaderNodeMath"); ab.operation = "ABSOLUTE"; L(sep.outputs[2], ab.inputs[0])
        lt = N("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = 0.9; L(ab.outputs[0], lt.inputs[0])
        ref = N("ShaderNodeMix"); ref.data_type = "VECTOR"
        L(lt.outputs[0], ref.inputs["Factor"])
        ref.inputs[4].default_value, ref.inputs[5].default_value = (1, 0, 0), (0, 0, 1)
        vec = lambda op, a=None, b=None, sc=None: s._vec(nt, op, a, b, sc)
        t = vec("NORMALIZE", vec("CROSS_PRODUCT", ref.outputs[1], geo.outputs["Normal"]))
        b = vec("CROSS_PRODUCT", geo.outputs["Normal"], t)
        s.ct, s.cb, s.cn, s.cu = (N("ShaderNodeValue") for _ in range(4))
        up = N("ShaderNodeCombineXYZ"); up.inputs[2].default_value = 1
        mix = vec("ADD", vec("ADD", vec("SCALE", t, sc=s.ct.outputs[0]), vec("SCALE", b, sc=s.cb.outputs[0])), vec("ADD", vec("SCALE", geo.outputs["Normal"], sc=s.cn.outputs[0]), vec("SCALE", up.outputs[0], sc=s.cu.outputs[0])))
        nrm = vec("NORMALIZE", mix)
        d = N("ShaderNodeBsdfDiffuse")
        L(at.outputs["Color"], d.inputs["Color"])
        L(nrm, d.inputs["Normal"])
        # no emission here: Cycles would treat every triangle of the map as a lamp. Glowing parts have real lamps next to them
        out = N("ShaderNodeOutputMaterial")
        L(d.outputs[0], out.inputs[0])
        s.img_node = N("ShaderNodeTexImage")
        nt.nodes.active = s.img_node
        s.normal(0)
        # emission of the world normal, to read back each texel's orientation
        s.nt, s.surface, s.out = nt, d, out
        ne = N("ShaderNodeEmission")
        L(vec("ADD", geo.outputs["Normal"], s._const(nt, (1, 1, 1))), ne.inputs["Color"])
        s.n_out = ne
        return m

    def _const(s, nt, v):
        c = nt.nodes.new("ShaderNodeCombineXYZ")
        for i in range(3):
            c.inputs[i].default_value = v[i]
        return c.outputs[0]

    def _vec(s, nt, op, a=None, b=None, sc=None):
        n = nt.nodes.new("ShaderNodeVectorMath")
        n.operation = op
        if a is not None:
            nt.links.new(a, n.inputs[0])
        if b is not None:
            nt.links.new(b, n.inputs[1])
        if sc is not None:
            nt.links.new(sc, n.inputs["Scale"])
        return n.outputs[0]

    def normal(s, k):
        """0: as modelled. 1..3: tilted. 4: straight up, for rain exposure."""
        a = (k - 1) * 2 * math.pi / 3
        s.ct.outputs[0].default_value = TILT * math.cos(a) if 0 < k < 4 else 0
        s.cb.outputs[0].default_value = TILT * math.sin(a) if 0 < k < 4 else 0
        s.cn.outputs[0].default_value = 0 if k == 4 else 1
        s.cu.outputs[0].default_value = 1 if k == 4 else 0

    def tilted(s, n):
        t, b = basis(n)
        out = [n]
        for k in range(3):
            a = k * 2 * math.pi / 3
            v = n + TILT * (math.cos(a) * t + math.sin(a) * b)
            out.append(v / np.linalg.norm(v, axis=-1, keepdims=True))
        return np.stack(out, -2)

    def atlas(s):
        """Second UV set: every island at its own texel density, packed per page."""
        for page, (o, parts) in enumerate(s.pages_):
            t0 = time.time()
            o.data.uv_layers.active = o.data.uv_layers.new(name="lm")
            select(o)
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, scale_to_bounds=False, margin_method="ADD", rotate_method="AXIS_ALIGNED")
            bpy.ops.object.mode_set(mode="OBJECT")
            rescale_islands(o.data)
            bpy.ops.object.mode_set(mode="EDIT")
            bpy.ops.uv.select_all(action="SELECT")
            bpy.ops.uv.pack_islands(rotate=True, rotate_method="AXIS_ALIGNED", scale=True, margin_method="ADD", margin=1.6 / s.res, shape_method="AABB")
            bpy.ops.object.mode_set(mode="OBJECT")
            uv = np.empty(len(o.data.loops) * 2, np.float32)
            o.data.uv_layers["lm"].data.foreach_get("uv", uv)
            uv = uv.reshape(-1, 2)
            for c, a, b in parts:
                c.data.uv_layers.new(name="lm").data.foreach_set("uv", uv[a:b].ravel())
            tot, area = uv_area(o.data, uv).sum(), sum(p.area for p in o.data.polygons)
            print(f"  page {page}: {len(parts)} chunks, {area:.0f} m2, fill {tot:.2f}, {math.sqrt(tot / area) * s.res:.1f} texels/m, {time.time() - t0:.0f}s", flush=True)

    def image(s, o, k, spp, res, emit=None):
        img = bpy.data.images.new("bake", res, res, alpha=True, float_buffer=True)
        img.colorspace_settings.name = "Non-Color"
        s.img_node.image = img
        s.sc.cycles.samples = spp
        s.normal(k)
        o.data.uv_layers.active = o.data.uv_layers["lm"]
        o.data.uv_layers["lm"].active_render = True
        select(o)
        s.sc.render.bake.target = "IMAGE_TEXTURES"
        s.sc.render.bake.margin = max(4, res // 256)
        if emit:
            s.nt.links.new(emit.outputs[0], s.out.inputs[0])
            bpy.ops.object.bake(type="EMIT")
            s.nt.links.new(s.surface.outputs[0], s.out.inputs[0])
        else:
            bpy.ops.object.bake(type="DIFFUSE")
        a = np.empty(res * res * 4, np.float32)
        img.pixels.foreach_get(a)
        bpy.data.images.remove(img)
        return a.reshape(res, res, 4)

    def rain(s, on):
        """Swaps all lighting for a wide light straight above, which measures how open to the sky each point is."""
        if on:
            s.hidden = [o for o in s.sc.objects if o.type == "LIGHT"]
            for o in s.hidden:
                o.hide_render = True
            d = bpy.data.lights.new("rain", "SUN")
            d.energy, d.angle = math.pi, math.radians(24)
            s.sun = bpy.data.objects.new("rain", d)
            s.sc.collection.objects.link(s.sun)
            s.keep = s.sc.world.node_tree.nodes["Background"].inputs[1].default_value
            s.sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0
            s.sc.render.bake.use_pass_indirect = False
        else:
            for o in s.hidden:
                o.hide_render = False
            bpy.data.objects.remove(s.sun)
            s.sc.world.node_tree.nodes["Background"].inputs[1].default_value = s.keep
            s.sc.render.bake.use_pass_indirect = True

    def pages(s):
        L, D = [], []
        for page, (obs, _) in enumerate(s.pages_):
            t0 = time.time()
            nrm = s.image(obs, 0, 1, s.res, emit=s.n_out)
            mask = nrm[..., 3] > 0.5
            n = np.where(mask[..., None], nrm[..., :3] - 1, [0, 0, 1]).astype(np.float32)
            n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
            base = denoise(s.image(obs, 0, s.spp[0], s.res)[..., :3], mask)
            half = s.res // 2
            til = [upscale(denoise(s.image(obs, k, s.spp[1], half)[..., :3], None), s.res) for k in (1, 2, 3)]
            lum = [x @ np.array([0.3, 0.59, 0.11], np.float32) for x in [upscale(shrink(base), s.res)] + til]
            dirs = s.tilted(n)
            # exact fit of a + b.n through the four measurements
            M = np.concatenate([np.ones((*dirs.shape[:-1], 1)), dirs], -1)
            M = M.reshape(-1, 4, 4) + np.eye(4) * 1e-4
            x = np.linalg.solve(M, np.stack(lum, -1).reshape(-1, 4, 1))[..., 0]
            a = np.maximum(x[:, :1], 1e-4)
            r = x[:, 1:] / a
            ln = np.linalg.norm(r, axis=1, keepdims=True)
            r = (r * np.minimum(1, 1.6 / np.maximum(ln, 1e-6))).reshape(s.res, s.res, 3)
            r = to_godot(r)
            s.rain(True)
            ex = s.image(obs, 4, s.spp[2], s.res)[..., :1]
            s.rain(False)
            L.append(base)
            D.append(np.concatenate([r / 4 + 0.5, np.clip(ex, 0, 1)], -1))
            print(f"  page {page} lit in {time.time() - t0:.0f}s: light 50/95/99.9% {[round(float(v), 3) for v in np.percentile(base[mask].max(-1), [50, 95, 99.9])]}", flush=True)
        return L, D

    def vertex_pass(s, o, k, spp):
        a = o.data.color_attributes.get("vl") or o.data.color_attributes.new("vl", "FLOAT_COLOR", "CORNER")
        o.data.color_attributes.active_color = a
        o.data.color_attributes.render_color_index = list(o.data.color_attributes).index(a)
        s.sc.render.bake.target = "VERTEX_COLORS"
        s.sc.cycles.samples = spp
        s.normal(k)
        select(o)
        bpy.ops.object.bake(type="DIFFUSE")
        v = np.empty(len(o.data.loops) * 4, np.float32)
        o.data.color_attributes["vl"].data.foreach_get("color", v)
        return v.reshape(-1, 4)[:, :3].copy()

    def vertices(s):
        s.m.vlight = {}
        for o, parts in s.props:
            t0 = time.time()
            raw = [s.vertex_pass(o, k, s.spp[3]) for k in range(4)]
            s.rain(True)
            wet = s.vertex_pass(o, 4, 64)
            s.rain(False)
            n = corner_normals(o.data)
            vi = np.empty(len(o.data.loops), np.int32)
            o.data.loops.foreach_get("vertex_index", vi)
            E = np.stack(raw, 1)  # corners, 4, rgb
            # corners of one vertex that face the same way share their light: removes noise without blurring hard edges
            key = np.concatenate([vi[:, None], np.round(n * 4).astype(np.int32)], 1)
            _, inv = np.unique(key, axis=0, return_inverse=True)
            inv = inv.ravel()
            cnt = np.bincount(inv)[:, None, None]
            acc = np.zeros((len(cnt), 4, 3), np.float64)
            np.add.at(acc, inv, E)
            E = (acc / cnt)[inv]
            lum = E @ np.array([0.3, 0.59, 0.11])
            dirs = s.tilted(n)
            M = np.concatenate([np.ones((*dirs.shape[:-1], 1)), dirs], -1) + np.eye(4) * 1e-4
            x = np.linalg.solve(M, lum[..., None])[..., 0]
            r = x[:, 1:] / np.maximum(x[:, :1], 1e-4)
            ln = np.linalg.norm(r, axis=1, keepdims=True)
            r = to_godot(r * np.minimum(1, 1.6 / np.maximum(ln, 1e-6))).astype(np.float32)
            for c, a, b in parts:
                open_ = np.ones(b - a, np.float32) if c.name.startswith("far") else np.clip(wet[a:b, 0], 0, 1)
                s.m.vlight[c.name] = (E[a:b, 0].astype(np.float32), r[a:b], open_)
            print(f"  {len(parts)} prop chunks, {len(E)} corners lit in {time.time() - t0:.0f}s", flush=True)

    def probe_grid(s, bvh):
        """Light at walkable places, 1.9 m apart on two levels above each floor, as first-order harmonics."""
        t0 = time.time()
        x0, x1, y0, y1 = s.m.opt["bounds"]
        step, dz = 1.9, 1.5
        nx, ny = int((x1 - x0) / step) + 1, int((y1 - y0) / step) + 1
        nz = s.m.opt.get("levels", 5)
        z0 = s.m.opt.get("floor", 0.0) + 0.55
        pts, idx = [], []
        for k in range(nz):
            for j in range(ny):
                for i in range(nx):
                    p = Vector((x0 + i * step, y0 + j * step, z0 + k * dz))
                    # skip points buried in walls: some direction must be free, and a floor must be near
                    near = min((bvh.ray_cast(p, Vector(d), 0.25)[3] or 1.0) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1)))
                    down = bvh.ray_cast(p, Vector((0, 0, -1)), 4.0)
                    if near > 0.2 and down[0] is not None and down[1].z > 0.3:
                        pts.append(p)
                        idx.append(k * nx * ny + j * nx + i)
        ico = bmesh.new()
        bmesh.ops.create_icosphere(ico, subdivisions=1, radius=0.03)
        v = np.array([x.co for x in ico.verts], np.float32)
        f = np.array([[x.index for x in t.verts] for t in ico.faces], np.int32)
        ico.free()
        P = np.array(pts, np.float32)
        me = bpy.data.meshes.new("probes")
        me.from_pydata((P[:, None] + v[None]).reshape(-1, 3).tolist(), [], (f[None] + (np.arange(len(P)) * len(v))[:, None, None]).reshape(-1, 3).tolist())
        me.shade_smooth()
        ob = bpy.data.objects.new("probes", me)
        ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False
        s.sc.collection.objects.link(ob)
        a = me.attributes.new("alb", "FLOAT_COLOR", "CORNER")
        a.data.foreach_set("color", np.tile(np.array([0.5, 0.5, 0.5, 0], np.float32), len(me.loops)))
        me.materials.append(s.mat)
        E = s.vertex_pass(ob, 0, 64)
        vi = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", vi)
        acc = np.zeros((len(P) * len(v), 3))
        np.add.at(acc, vi, E)
        acc /= np.bincount(vi, minlength=len(acc))[:, None]
        acc = acc.reshape(len(P), len(v), 3)
        dirs = v / np.linalg.norm(v, axis=1, keepdims=True)
        A = np.concatenate([to_godot(dirs), np.ones((len(v), 1))], 1)
        sol = np.einsum("ij,pjc->pci", np.linalg.pinv(A), acc)  # probes, rgb, (x y z w)
        bpy.data.objects.remove(ob)
        grid = np.full(nx * ny * nz, -1, np.int32)
        grid[np.array(idx)] = np.arange(len(P))
        print(f"  {len(P)} probes in {time.time() - t0:.0f}s", flush=True)
        # Godot: x right, y up, z towards -north
        return dict(origin=[x0, z0, -y0], step=[step, dz, -step], size=[nx, nz, ny], grid=grid, sh=sol.astype(np.float32))


def to_godot(v):
    return np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1)


def corner_normals(me):
    a = np.empty(len(me.loops) * 3, np.float32)
    me.corner_normals.foreach_get("vector", a)
    return a.reshape(-1, 3)


def uv_area(me, uv):
    st = np.empty(len(me.polygons), np.int32)
    n = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("loop_start", st)
    me.polygons.foreach_get("loop_total", n)
    out = np.zeros(len(st))
    for k in np.unique(n):
        q = uv[st[n == k][:, None] + np.arange(k)]
        x, y = q[..., 0], q[..., 1]
        out[n == k] = np.abs((x * np.roll(y, -1, 1) - np.roll(x, -1, 1) * y).sum(1)) / 2
    return out


def rescale_islands(me):
    """Scale every UV island so that its size matches its real area times the square of its wanted density."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    L = len(me.loops)
    uv = np.empty(L * 2, np.float32)
    lay = me.uv_layers["lm"].data
    lay.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    st = np.empty(len(me.polygons), np.int32)
    n = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("loop_start", st)
    me.polygons.foreach_get("loop_total", n)
    ar = np.empty(len(st), np.float32)
    me.polygons.foreach_get("area", ar)
    dens = np.empty(len(st), np.float32)
    me.attributes["dens"].data.foreach_get("value", dens)
    vi = np.empty(L, np.int32)
    me.loops.foreach_get("vertex_index", vi)
    face = np.repeat(np.arange(len(st)), n)
    key = np.stack([vi.astype(np.int64), np.round(uv[:, 0] * 20000).astype(np.int64), np.round(uv[:, 1] * 20000).astype(np.int64)], 1)
    _, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.ravel()
    F, K = len(st), inv.max() + 1
    g = coo_matrix((np.ones(L), (face, inv)), shape=(F, K)).tocsr()
    _, isl = connected_components(g @ g.T, directed=False)
    k = isl.max() + 1
    a3 = np.bincount(isl, ar, k)
    a2 = np.bincount(isl, uv_area(me, uv), k)
    dn = np.bincount(isl, ar * dens, k) / np.maximum(a3, 1e-9)
    sc = np.sqrt(a3 / np.maximum(a2, 1e-12)) * dn * 0.01
    li = isl[face]
    cen = np.stack([np.bincount(li, uv[:, i], k) / np.bincount(li, minlength=k) for i in (0, 1)], 1)
    uv = (uv - cen[li]) * sc[li][:, None] + cen[li]
    lay.foreach_set("uv", uv.astype(np.float32).ravel())


def shrink(a):
    return (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) / 4


def upscale(a, res):
    from scipy import ndimage as ndi
    k = res // a.shape[0]
    return a if k == 1 else ndi.zoom(a, (k, k, 1), order=1, grid_mode=True, mode="nearest")


def denoise(a, mask):
    """Blender's own denoiser, run on the finished bake."""
    res = a.shape[0]
    sc = bpy.data.scenes.new("dn")
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 1
    cam = bpy.data.objects.new("dn", bpy.data.cameras.new("dn"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    img = bpy.data.images.new("dn", res, res, float_buffer=True, alpha=True)
    img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(np.concatenate([a, np.ones((res, res, 1), np.float32)], -1).astype(np.float32).ravel())
    img.update()
    tmp = os.path.join(bpy.app.tempdir, "dn")
    sc.use_nodes = True
    nt = sc.node_tree
    nt.nodes.clear()
    i, d, o = nt.nodes.new("CompositorNodeImage"), nt.nodes.new("CompositorNodeDenoise"), nt.nodes.new("CompositorNodeComposite")
    i.image = img
    d.prefilter, d.use_hdr = "NONE", True
    nt.links.new(i.outputs[0], d.inputs[0])
    nt.links.new(d.outputs[0], o.inputs[0])
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.image_settings.color_depth = "32"
    sc.view_settings.view_transform = "Raw"
    sc.render.filepath = tmp + ".exr"
    bpy.ops.render.render(write_still=True, scene=sc.name)
    r = bpy.data.images.load(tmp + ".exr", check_existing=False)
    r.colorspace_settings.name = "Non-Color"
    b = np.empty(res * res * 4, np.float32)
    r.pixels.foreach_get(b)
    for x in (r, img):
        bpy.data.images.remove(x)
    bpy.data.scenes.remove(sc)
    return np.maximum(b.reshape(res, res, 4)[..., :3], 0)


# ------------------------------------------------------------------------------------------------ file

class Blob:
    """Arrays appended to one binary file; the JSON refers to them by byte offset and length."""

    def __init__(s):
        s.data = bytearray()

    def add(s, a):
        b = a.tobytes()
        at = len(s.data)
        s.data += b + b"\0" * (-len(b) % 4)
        return [at, len(b)]


def write(out, m, obs, thin, probes):
    B = Blob()
    meshes = [mesh_record(B, o, m) for o in obs]
    doc = dict(name=m.name, title=m.title, pages=m.opt["pages"], range=m.opt["range"], gain=m.opt["gain"], wet=m.opt["wet"], snow=m.opt["snow"], bounds=m.opt["bounds"], floor=m.opt.get("floor", 0.0),
               meshes=meshes, **{k: mesh_record(B, o, m) if o else None for k, o in thin.items()},
               collision={k: B.add(to_godot(np.concatenate(v)).astype(np.float32)) for k, v in m.soup.items()},
               occluders=B.add(to_godot(np.concatenate(m.occ)).astype(np.float32)) if m.occ else None,
               lamps=[dict(l, pos=g3(l["pos"]), aim=g3(l["aim"])) for l in m.lamps],
               probes=dict(origin=probes["origin"], step=probes["step"], size=probes["size"], grid=B.add(probes["grid"]), sh=B.add(probes["sh"])),
               marks=m.marks, cover=m.cover, roof=dict(size=[m.roof.shape[1], m.roof.shape[0]], data=B.add(m.roof)), env=m.opt.get("env", {}), moon=dict(m.opt["moon"], aim=g3(m.opt["moon"]["aim"])) if m.opt["moon"] else None, reflect=m.opt.get("reflect", []))
    open(f"{out}/mesh.bin", "wb").write(B.data)
    json.dump(doc, open(f"{out}/map.json", "w"), separators=(",", ":"), default=lambda o: o.tolist() if hasattr(o, "tolist") else float(o))
    print(f"  wrote {len(B.data) / 1e6:.1f} MB", flush=True)
    mend(out)


def mend(folder):
    """Corners hidden inside other parts catch no light and would paint whole faces black. Each takes over from lit corners nearby that face its way."""
    from scipy.spatial import cKDTree
    doc = json.load(open(f"{folder}/map.json"))
    b = np.fromfile(f"{folder}/mesh.bin", np.uint8)
    vx = [r for r in doc["meshes"] if r["lit"] == "vx"]
    get = lambda r, k, w: b[r[k][0]:r[k][0] + r[k][1]].view(np.float32).reshape(-1, w)
    col = lambda k, w=3: np.concatenate([get(r, k, w) for r in vx])
    at = np.concatenate([col("pos"), col("nrm")], 1)
    val = np.concatenate([col("light"), col("ratio"), col("col", 4)[:, 3:]], 1)
    lum = val[:, :3] @ np.array([0.3, 0.59, 0.11], np.float32)
    # one fairly bright corner speaks for its surroundings: 35 cm, facing the same way
    side = np.argmax(np.abs(at[:, 3:]), 1)
    cell = np.concatenate([np.floor(at[:, :3] / 0.35), (side * 2 + (at[np.arange(len(at)), 3 + side] > 0))[:, None]], 1).astype(np.int64)
    _, cell = np.unique(cell, axis=0, return_inverse=True)
    order = np.lexsort((lum, cell.ravel()))
    n = np.bincount(cell.ravel())
    rep = order[np.cumsum(n) - 1 - n // 4]
    d, i = cKDTree(at[rep]).query(at, k=24, distance_upper_bound=2.5, workers=-1)
    near = np.append(lum[rep], 0)[i]
    good = np.quantile(near, 0.7, axis=1)
    bad = np.flatnonzero((lum < 0.06 * good) & (good > 0.002))
    w = np.where(near[bad] > 0.3 * good[bad, None], 1 / (np.where(np.isfinite(d[bad]), d[bad], 9) + 0.05) ** 2, 0)
    val[bad] = np.einsum("nk,nkc->nc", w / w.sum(1, keepdims=True), np.append(val[rep], np.zeros((1, 7), val.dtype), 0)[i[bad]])
    o = 0
    for r in vx:
        get(r, "light", 3)[:], get(r, "ratio", 3)[:], get(r, "col", 4)[:, 3] = val[o:o + r["n"], :3], val[o:o + r["n"], 3:6], val[o:o + r["n"], 6]
        o += r["n"]
    b.tofile(f"{folder}/mesh.bin")
    print(f"  {len(bad)} of {len(lum)} prop corners were buried and took over light from their surroundings", flush=True)


def g3(p):
    return [float(p[0]), float(p[2]), -float(p[1])]


def mesh_record(B, ob, m):
    me = ob.data
    if "lm" in me.uv_layers:
        me.uv_layers.active = me.uv_layers["UVMap"]
    me.calc_loop_triangles()
    T = len(me.loop_triangles)
    tl = np.empty(T * 3, np.int32)
    me.loop_triangles.foreach_get("loops", tl)
    tp = np.empty(T, np.int32)
    me.loop_triangles.foreach_get("polygon_index", tp)
    L = len(me.loops)
    vi = np.empty(L, np.int32)
    me.loops.foreach_get("vertex_index", vi)
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)[vi]
    nr = corner_normals(me)
    uv = np.empty(L * 2, np.float32)
    me.uv_layers["UVMap"].data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2)
    tg = tangents(co, nr, uv, tl)
    face = np.empty(L, np.int32)
    st = np.empty(len(me.polygons), np.int32)
    n = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("loop_start", st)
    me.polygons.foreach_get("loop_total", n)
    face[:] = np.repeat(np.arange(len(st)), n)
    attr = lambda name, w, dom=L: (lambda a: (me.attributes[name].data.foreach_get("color" if w == 4 else "value", a), a.reshape(-1, w) if w > 1 else a)[1])(np.empty(dom * w, np.float32 if name != "layer" else np.int32))
    layer = attr("layer", 1, len(st))[face]
    glow = attr("glow", 1, len(st))[face]
    tint = attr("tint", 4)[:, :3]
    srgb = lambda c: np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)
    lm = ob.get("lit") == "lm"
    if "_alpha" not in ob:  # small numbers survive 16-bit storage; whole steps do not change a tiling texture
        for k in np.unique(layer):
            uv[layer == k] -= np.floor(np.median(uv[layer == k], 0))
    uv = uv * [1, -1]  # Blender's v points up
    if "_alpha" in ob:
        uv = uv * [1, -1]
    verts = [to_godot(co), to_godot(nr), np.concatenate([to_godot(tg[:, :3]), -tg[:, 3:]], 1), uv]
    light = m.vlight.get(ob.name)
    expo = light[2] if light else np.ones(L, np.float32)
    col = np.concatenate([np.clip(tint, 0, 1), expo[:, None]], 1)
    c0 = np.stack([layer, np.clip(np.sqrt(np.maximum(glow, 0) / 40.0) * 255, 0, 255), attr("bare", 1, len(st))[face] * 255, np.full(L, ob["page"] if lm else 0)], 1)
    if "_alpha" in ob:
        al = np.array(ob["_alpha"], np.float32).reshape(-1, 2)
        c0[:, 2] = al[:, 0] * 255
        if "_kind" in ob:
            c0[:, 0] = al[:, 1]
        else:
            c0[:, 1] = np.clip(np.sqrt(al[:, 1] / 40.0) * 255, 0, 255)
    if lm:
        u2 = np.empty(L * 2, np.float32)
        me.uv_layers["lm"].data.foreach_get("uv", u2)
        u2 = u2.reshape(-1, 2) * [1, -1] + [0, 1]
        verts.append(u2)
    else:
        verts += [light[0] if light else np.zeros((L, 3), np.float32), light[1] if light else np.zeros((L, 3), np.float32)]
    # weld identical corners
    full = np.concatenate([v.reshape(L, -1) for v in verts] + [col, c0], 1).astype(np.float32)
    _, first, inv = np.unique(np.round(full, 4), axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    idx = inv[tl].reshape(-1, 3)[:, ::-1]  # Godot's front faces are clockwise
    idx = idx[(idx[:, 0] != idx[:, 1]) & (idx[:, 1] != idx[:, 2]) & (idx[:, 0] != idx[:, 2])]
    rec = dict(name=ob.name, lit="lm" if lm else "vx", n=len(first), tris=len(idx))
    for k, v in zip(["pos", "nrm", "tan", "uv"] + (["uv2"] if lm else ["light", "ratio"]), verts):
        rec[k] = B.add(v[first].astype(np.float32))
    rec["col"] = B.add(col[first].astype(np.float32))
    rec["c0"] = B.add(np.clip(c0[first] + 0.5, 0, 255).astype(np.uint8))
    rec["idx"] = B.add(idx.astype(np.int32))
    return rec


def tangents(co, nr, uv, tl):
    """Per-corner tangents from each triangle's UV gradient; mirrored UVs get a flipped sign."""
    t = tl.reshape(-1, 3)
    e1, e2 = co[t[:, 1]] - co[t[:, 0]], co[t[:, 2]] - co[t[:, 0]]
    d1, d2 = uv[t[:, 1]] - uv[t[:, 0]], uv[t[:, 2]] - uv[t[:, 0]]
    det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
    r = np.where(np.abs(det) > 1e-12, 1 / np.where(det == 0, 1, det), 0)[:, None]
    T = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) * r
    Bn = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) * r
    at, ab = np.zeros((len(co), 3)), np.zeros((len(co), 3))
    for k in range(3):
        np.add.at(at, t[:, k], T)
        np.add.at(ab, t[:, k], Bn)
    at -= nr * (at * nr).sum(1, keepdims=True)
    ln = np.linalg.norm(at, axis=1, keepdims=True)
    alt = np.cross(nr, [0.31, 0.77, 0.55])
    at = np.where(ln > 1e-8, at / np.maximum(ln, 1e-12), alt / (np.linalg.norm(alt, axis=1, keepdims=True) + 1e-9))
    sign = np.where((np.cross(nr, at) * ab).sum(1) < 0, -1.0, 1.0)
    return np.concatenate([at, sign[:, None]], 1)
