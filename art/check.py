"""Measured half of the asset inspection: geometry, normals, UVs, materials and cost of every exported model. The other half is looking at pictures.
Run: python3 art/check.py [folder ...] -> a Markdown table of the models, or "levels" for the parts of the baked levels. Exits with 1 when something breaks a rule.
/opt/bpy/bin/python art/check.py holes [map ...] looks around in the baked levels for surfaces that are seen from behind, where the game draws nothing.
"""
import glob
import json
import os
import struct
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "game", "assets")
KIND = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
SIZE = 512
BUDGET = {"weapons": 15000, "characters": 24000, "objects": 24000}  # triangles of a whole file at full detail


def read(path):
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    g, blob = json.loads(b[20:20 + n]), b[28 + n:]

    def acc(i):
        a = g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        t, w = KIND[a["componentType"]], WIDTH[a["type"]]
        o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        step = v.get("byteStride", 0) or t().itemsize * w
        raw = np.lib.stride_tricks.as_strided(np.frombuffer(blob, np.uint8, offset=o, count=step * (a["count"] - 1) + t().itemsize * w), (a["count"], t().itemsize * w), (step, 1))
        return np.ascontiguousarray(raw).view(t).reshape(-1, w).astype(np.float64 if t is np.float32 else np.int64)

    for m in g["meshes"]:
        for p in m["primitives"]:
            at = p["attributes"]
            yield m["name"], g["materials"][p["material"]]["name"] if "material" in p else "", acc(at["POSITION"]), acc(at["NORMAL"]), acc(at["TEXCOORD_0"]) if "TEXCOORD_0" in at else None, acc(p["indices"]).reshape(-1, 3)


def cover(tri):
    """How many faces claim each texel. Texel centres only, so touching edges do not count."""
    n = np.zeros((SIZE, SIZE), np.int32)
    for t in tri * SIZE:
        x0, y0 = np.maximum(np.floor(t.min(0)).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(t.max(0)).astype(int), SIZE)
        if x1 <= x0 or y1 <= y0:
            continue
        X, Y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        s = [(t[(k + 1) % 3, 0] - t[k, 0]) * (Y - t[k, 1]) - (t[(k + 1) % 3, 1] - t[k, 1]) * (X - t[k, 0]) for k in range(3)]
        n[y0:y1, x0:x1] += (np.minimum.reduce(s) > 1e-3) | (np.maximum.reduce(s) < -1e-3)
    return n


def inside_out(P):
    """Closed shells among triangles (n, 3, 3) whose faces point inwards: triangle -> shell, and per shell its area, or 0 when it is fine."""
    key, t = np.unique(np.round(P.reshape(-1, 3) * 2e4).astype(np.int64), axis=0, return_inverse=True)
    t, n = t.reshape(-1, 3), len(key)
    lab = np.arange(n)
    while True:  # every corner takes the smallest number in its triangle until nothing changes
        new = lab.copy()
        np.minimum.at(new, t.ravel(), np.repeat(lab[t].min(1), 3))
        new = new[new]
        if (new == lab).all():
            break
        lab = new
    _, f = np.unique(lab[t[:, 0]], return_inverse=True)
    mid = np.stack([np.bincount(f, P.mean(1)[:, k]) / np.bincount(f) for k in range(3)], 1)[f]
    a, b, c = (P[:, k] - mid for k in range(3))
    volume = np.bincount(f, np.einsum("ij,ij->i", a, np.cross(b, c)))
    area = np.bincount(f, np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2)
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    there, back = np.unique(e[:, 0] * n + e[:, 1]), e[:, 1] * n + e[:, 0]
    loose = there[np.minimum(np.searchsorted(there, back), len(there) - 1)] != back
    closed = np.bincount(np.tile(f, 3), loose) <= 0.002 * np.bincount(np.tile(f, 3))  # ground and cloth are open and have no inside
    return f, np.where(closed & (volume < -1e-4 * area ** 1.5), area, 0)


def levels():
    """The same test for everything that was put into the levels, from the files the light bake wrote."""
    bad = 0
    for path in sorted(glob.glob(f"{HERE}/out/*/map.json")):
        doc, b = json.load(open(path)), np.fromfile(path.replace("map.json", "mesh.bin"), np.uint8)
        shells, wrong = 0, []
        for r in doc["meshes"]:
            col = lambda k, t, w: b[r[k][0]:r[k][0] + r[k][1]].view(t).reshape(-1, w)
            P = col("pos", np.float32, 3)[col("idx", np.uint32, 3)[:, ::-1]].astype(np.float64)  # the engine's front faces run clockwise
            f, area = inside_out(P)
            shells += len(area)
            for k in np.argsort(-area)[:(area > 0).sum()]:
                q = P[f == k].reshape(-1, 3)[:, [0, 2, 1]] * (1, -1, 1)
                wrong.append((area[k], r["name"], q.min(0).round(2).tolist(), q.max(0).round(2).tolist()))
        print(f"{doc['name']}: {shells:,} parts, {len(wrong)} inside out")
        for w in sorted(wrong, reverse=True)[:12]:
            print("  %.2f m2 in %s from %s to %s" % w)
        bad += bool(wrong)
    return 1 if bad else 0


def holes(maps):
    """Look in all directions from wherever soldiers stand. The game does not draw backs, so whoever meets one first looks through the thing."""
    bad = 0
    for path in sorted(glob.glob(f"{HERE}/out/*/map.json")):
        doc, b = json.load(open(path)), np.fromfile(path.replace("map.json", "mesh.bin"), np.uint8)
        if maps and doc["name"] not in maps:
            continue
        col = lambda r, k, t, w: b[r[k][0]:r[k][0] + r[k][1]].view(t).reshape(-1, w)
        P = np.concatenate([col(r, "pos", np.float32, 3)[col(r, "idx", np.uint32, 3)[:, ::-1]] for r in doc["meshes"]])[:, :, [0, 2, 1]] * (1, -1, 1)
        bad += look_round(doc, P)
    return 1 if bad else 0


def look_round(doc, P):
    """Prints where backs of the triangles P (n, 3, 3) are seen, and says whether that is too much."""
    import bpy  # noqa: F401  brings mathutils along
    from mathutils.bvhtree import BVHTree
    way = np.random.default_rng(3).normal(size=(500, 3))
    way = (way / np.linalg.norm(way, axis=1, keepdims=True)).tolist()
    tree = BVHTree.FromPolygons(P.reshape(-1, 3).tolist(), np.arange(len(P) * 3).reshape(-1, 3).tolist(), all_triangles=True)
    feet = [q[:3] for q in doc["cover"]] + [q[:3] for k in ("spawns", "zspawns", "posts") for q in doc["marks"].get(k, [])]
    seen, rays = {}, 0
    for x, y, z in feet:
        for h in (0.4, 1.6):
            back = 0
            for d in way[:60]:  # on top of a ceiling or inside a cupboard there are backs all around, and nobody gets there
                at, n, _, _ = tree.ray_cast((x, y, z + h), d)
                back += bool(at) and n.x * d[0] + n.y * d[1] + n.z * d[2] > 0
            if back > 15:
                continue
            for d in way:
                at, n, _, far = tree.ray_cast((x, y, z + h), d)
                rays += 1
                if at and n.x * d[0] + n.y * d[1] + n.z * d[2] > 0.02:
                    q = seen.setdefault((round(at.x / 2), round(at.y / 2), round(at.z / 2)), [0, at, n, (x, y, z + h)])
                    q[0] += 1
    n = sum(q[0] for q in seen.values())
    print(f"{doc['name']}: {n / rays:.3%} of {rays:,} looks meet a back, in {len(seen)} places")
    for k, at, n_, eye in sorted(seen.values(), key=lambda q: -q[0])[:25]:
        print("  %4d at (%.2f, %.2f, %.2f) facing (%.1f, %.1f, %.1f), seen from (%.1f, %.1f, %.1f)" % (k, *at, *n_, *eye))
    return n > rays * 0.0015  # thin lamp shades and doubled edges make up the rest, 0.1 % on a good level


def main():
    if "holes" in sys.argv:
        return holes(sys.argv[2:])
    if "levels" in sys.argv:
        return levels()
    bad = 0
    print("| Model | Triangles | Broken faces | Turned normals | Inside out | UV used | UV shared | Texels per metre | Colour range | Verdict |\n|---|---|---|---|---|---|---|---|---|---|")
    for kind in sys.argv[1:] or BUDGET:
        for path in sorted(glob.glob(f"{ASSETS}/{kind}/*.glb")):
            sets = {}
            for p in read(path):  # lamps, lenses and cloth have materials of their own; the shutter has its own texture set
                if not any(w in p[0] for w in ("glow", "lens", "cloth")):
                    sets.setdefault("door" if "shutter" in p[0] else os.path.basename(path)[:-4], []).append(p)
            for name, parts in sets.items():
                P, N, U = (np.concatenate([p[k][p[5]] for p in parts]) for k in (2, 3, 4))
                c = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
                area = np.linalg.norm(c, axis=1) / 2
                broken = (area < 1e-12).mean()  # smaller than a square micrometre: bevels that ran out of room
                fn = c / np.maximum(np.linalg.norm(c, axis=1, keepdims=True), 1e-20)
                turned = ((N.mean(1) * fn).sum(1) < -0.2)[area > 1e-9].mean()
                out = sum((inside_out(p[2][p[5]])[1] > 0).sum() for p in parts)
                e = U[:, 1:] - U[:, :1]
                uva = np.abs(e[:, 0, 0] * e[:, 1, 1] - e[:, 0, 1] * e[:, 1, 0]) / 2
                n = cover(U)
                shared = (n > 1).sum() / (n > 0).sum()  # wanted for the shutter: its back repeats the front
                tex = [f"{os.path.dirname(path)}/{name}_{k}.webp" for k in ("albedo", "normal", "orm")]
                have = all(map(os.path.exists, tex))
                dens, lo, hi = 0, 0, 0
                if have:
                    im = Image.open(tex[0])
                    dens = im.size[0] * np.sqrt(uva.sum() / area.sum())
                    lo, hi = np.percentile(np.asarray(im.convert("L").resize((SIZE, SIZE)))[n > 0], [1, 99])
                faults = [w for w, f in (("too many triangles", len(P) > BUDGET[kind]), ("broken faces", broken > 0.02), ("turned normals", turned > 0.005), ("parts inside out", out), ("shared UVs", shared > 0.01 and name != "door"), ("textures missing", not have), ("colour out of range", hi > 240)) if f]
                bad += bool(faults)
                print(f"| {name} | {len(P):,} | {broken:.1%} | {turned:.1%} | {out} | {(n > 0).mean():.0%} | {shared:.1%} | {dens:,.0f} | {lo:.0f}–{hi:.0f} | {', '.join(faults) or 'ok'} |", flush=True)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
