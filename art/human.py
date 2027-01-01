"""Human base for every character: MakeHuman hm08 mesh, morph targets and game rig (all CC0), plus cloth-simulated garments,
gear wrapping and skinning. Blender space: metres, Z up, facing -Y, left hand at +X."""
import gzip
import json
import math
import os
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from modlib import *

MPFB = os.environ.get("MPFB_DATA", "/opt/mpfb2/src/mpfb/data")


class Human:
    def __init__(s, targets):
        """targets: {path under targets/ without extension: weight}"""
        co, faces, group = [], [], "body"
        for line in open(f"{MPFB}/3dobjs/base.obj"):
            if line.startswith("v "):
                co.append([float(x) for x in line.split()[1:4]])
            elif line.startswith("g "):
                group = line.split()[1]
            elif line.startswith("f ") and group == "body":
                faces.append([int(p.split("/")[0]) - 1 for p in line.split()[1:]])
        s.raw = np.array(co, np.float64)
        for name, w in targets.items():
            for line in gzip.open(f"{MPFB}/targets/{name}.target.gz", "rt"):
                p = line.split()
                if len(p) == 4 and p[0].isdigit():
                    s.raw[int(p[0])] += w * np.array([float(x) for x in p[1:]])
        allco = np.stack([s.raw[:, 0], -s.raw[:, 2], s.raw[:, 1]], 1) * 0.1
        groups = json.load(open(f"{MPFB}/mesh_metadata/basemesh_vertex_groups.json"))
        cube = lambda n: allco[np.concatenate([np.arange(a, b + 1) for a, b in groups[n]])].mean(0)
        ground = cube("joint-ground")[2]
        allco[:, 2] -= ground
        rig = json.load(open(f"{MPFB}/rigs/standard/rig.game_engine.json"))
        pos = lambda e: cube(e["cube_name"]) if e["strategy"] == "CUBE" else allco[e["vertex_indices"]].mean(0)
        s.all = allco
        s.bones = {k: dict(head=pos(b["head"]), tail=pos(b["tail"]), roll=b["roll"], parent=b["parent"]) for k, b in rig.items()}
        s.bones["Root"].update(head=np.zeros(3), tail=np.array([0, 0.1, 0.0]))
        s.names = [k for k in s.bones]
        used = sorted({i for f in faces for i in f})
        remap = {v: i for i, v in enumerate(used)}
        s.co = allco[used]
        s.faces = [[remap[i] for i in f] for f in faces]
        wt = json.load(open(f"{MPFB}/rigs/standard/weights.game_engine.json"))["weights"]
        s.W = np.zeros((len(used), len(s.names)))
        for b, lst in wt.items():
            for i, w in lst:
                if i in remap:
                    s.W[remap[i], s.names.index(b)] = w
        s.W /= np.maximum(s.W.sum(1, keepdims=True), 1e-9)
        tri = [(f[0], f[i], f[i + 1]) for f in s.faces for i in range(1, len(f) - 1)]
        s.tri = np.array(tri)
        s.nrm = vnormals(s.co, s.tri)
        s.bvh = BVHTree.FromPolygons(s.co.tolist(), s.faces)

    def w(s, *bones):
        """Total weight of the given bones (prefix match) per vertex."""
        idx = [i for i, n in enumerate(s.names) if any(n == b or (b.endswith("*") and n.startswith(b[:-1])) for b in bones)]
        return s.W[:, idx].sum(1)

    def j(s, bone, end="head"):
        return s.bones[bone][end].copy()

    def resize(s, height):
        """Scale the whole person to a standing height."""
        k = height / s.co[:, 2].max()
        s.co, s.all = s.co * k, s.all * k
        for b in s.bones.values():
            b["head"], b["tail"] = b["head"] * k, b["tail"] * k
        s.bones["Root"]["tail"] = np.array([0, 0.1, 0.0])
        s.bvh = BVHTree.FromPolygons(s.co.tolist(), s.faces)

    def part(s, group, mat):
        """Extra geometry of the base mesh that is not skin: "l-eye", "upper-teeth", "tongue" ..."""
        faces, on = [], False
        for line in open(f"{MPFB}/3dobjs/base.obj"):
            if line.startswith("g "):
                on = line.split()[1] == "helper-" + group
            elif on and line.startswith("f "):
                faces.append([int(p.split("/")[0]) - 1 for p in line.split()[1:]])
        used = sorted({i for f in faces for i in f})
        m = {v: i for i, v in enumerate(used)}
        return from_faces(s.all[used], [[m[i] for i in f] for f in faces], mat)

    def region(s, mask, mat, offset=0.0, smooth=0):
        """Body faces whose vertices all satisfy mask, pushed out along smoothed normals."""
        keep = [f for f in s.faces if all(mask[i] for i in f)]
        used = sorted({i for f in keep for i in f})
        m = {v: i for i, v in enumerate(used)}
        co = s.co[used] + s.nrm[used] * (offset if np.isscalar(offset) else offset[used][:, None])
        faces = [[m[i] for i in f] for f in keep]
        if smooth:
            co = relax(co, faces, smooth)
        return from_faces(co, faces, mat), np.array(used)


def vnormals(co, tri):
    n = np.zeros_like(co)
    fn = np.cross(co[tri[:, 1]] - co[tri[:, 0]], co[tri[:, 2]] - co[tri[:, 0]])
    for k in range(3):
        np.add.at(n, tri[:, k], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def neighbours(faces, n):
    a = np.concatenate([[f[i], f[(i + 1) % len(f)]] for f in faces for i in range(len(f))]).reshape(-1, 2)
    e = np.unique(np.sort(a, 1), axis=0)
    return e


def relax(co, faces, it, k=0.5, hold=None):
    """Laplacian smoothing; open borders stay put unless hold says otherwise."""
    e = neighbours(faces, len(co))
    cnt = {}
    for f in faces:
        for i in range(len(f)):
            key = tuple(sorted((f[i], f[(i + 1) % len(f)])))
            cnt[key] = cnt.get(key, 0) + 1
    border = np.zeros(len(co), bool)
    for (a, b), c in cnt.items():
        if c == 1:
            border[[a, b]] = True
    border = border if hold is None else hold
    deg = np.bincount(e.ravel(), minlength=len(co))[:, None]
    co = co.copy()
    for _ in range(it):
        s = np.zeros_like(co)
        np.add.at(s, e[:, 0], co[e[:, 1]])
        np.add.at(s, e[:, 1], co[e[:, 0]])
        new = co + (s / np.maximum(deg, 1) - co) * k
        new[border] = co[border]
        co = new
    return co


def from_faces(co, faces, mat):
    li = np.concatenate([np.array(f) for f in faces]).astype(np.int32)
    L = len(li)
    return Geo(np.asarray(co, np.float32), li, np.array([len(f) for f in faces], np.int32), np.zeros((L, 2), np.float32), np.full(len(faces), mat_id(mat), np.int32), np.ones((L, 3), np.float32))


def faces_of(g):
    st = np.concatenate([[0], np.cumsum(g.fs)])
    return [g.li[a:b].tolist() for a, b in zip(st[:-1], st[1:])]


def mesh_geo(ob):
    from gunparts import from_object
    return from_object(ob)


def garment(h, mask, mat, loose=0.016, grow=0.07, frames=36, pin=None, smooth=12, bend=3.0, levels=1, colliders=None):
    """Cloth-simulate a garment around the body. Returns the high-poly result (Geo). pin: per-body-vertex 0..1 hold strength."""
    hold = pin if pin is not None else np.zeros(len(h.co))
    g, used = h.region(mask, mat, (loose if np.isscalar(loose) else loose) * (1 - 0.75 * hold) * np.ones(len(h.co)), smooth)
    ob = to_object(g, "cloth", weighted=False)
    vg = ob.vertex_groups.new(name="pin")
    for i, v in enumerate(hold[used]):
        if v > 0:
            vg.add([i], float(v), "ADD")
    sub = ob.modifiers.new("s", "SUBSURF")
    sub.levels = sub.render_levels = levels
    cl = ob.modifiers.new("c", "CLOTH")
    st, cs = cl.settings, cl.collision_settings
    st.quality, st.mass = 5, 0.25
    st.tension_stiffness = st.compression_stiffness = 18
    st.shear_stiffness, st.bending_stiffness = 6, bend
    st.tension_damping = st.compression_damping = st.shear_damping = 12
    st.air_damping = 3
    st.shrink_min = -grow
    st.vertex_group_mass = "pin"
    st.pin_stiffness = 1.0
    cs.distance_min, cs.collision_quality, cs.use_self_collision = 0.004, 2, False
    body = to_object(colliders or from_faces(h.co, h.faces, mat), "collider", weighted=False)
    c = body.modifiers.new("c", "COLLISION")
    body.collision.thickness_outer, body.collision.cloth_friction = 0.004, 12
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, frames
    cl.point_cache.frame_end = frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
    apply_mods(ob)
    out = mesh_geo(ob)
    for o in (ob, body):
        bpy.data.objects.remove(o)
    return out


def decimate(geo, tris):
    ob = to_object(geo, "d", weighted=False)
    m = ob.modifiers.new("d", "DECIMATE")
    m.ratio = min(1.0, tris / geo.tris)
    m.use_collapse_triangulate = True
    apply_mods(ob)
    g = mesh_geo(ob)
    bpy.data.objects.remove(ob)
    return g


class Wrap:
    """Maps flat gear (x = distance around, y = outward, z = height) onto a body surface around an axis.
    The surface is sampled by rays from outside, then smoothed, so pouches sit on the silhouette instead of following every fold."""

    def __init__(s, geos, a, b, rmax=0.5, nt=72, nz=40, blur=2, front=(0, -1, 0)):
        g = merge(geos)
        bvh = BVHTree.FromPolygons(g.co.tolist(), faces_of(g))
        a, b = Vector(a), Vector(b)
        s.a, s.axis, s.len = a, (b - a).normalized(), (b - a).length
        f = Vector(front)
        s.f = (f - s.axis * f.dot(s.axis)).normalized()
        s.r = s.axis.cross(s.f) * -1  # wearer's left is +X when facing -Y
        s.nt, s.nz = nt, nz
        R = np.full((nz, nt), np.nan)
        for i in range(nz):
            p = a + s.axis * (s.len * i / (nz - 1))
            for k in range(nt):
                t = 2 * math.pi * k / nt
                d = s.f * math.cos(t) + s.r * math.sin(t)
                hit = bvh.ray_cast(p + d * rmax, -d, rmax)
                if hit[0] is not None:
                    R[i, k] = (hit[0] - p).length
        for i in range(nz):  # fill misses from neighbours
            row = R[i]
            ok = ~np.isnan(row)
            if ok.any():
                row[~ok] = np.interp(np.flatnonzero(~ok), np.flatnonzero(ok), row[ok], period=nt)
        bad = np.isnan(R).any(1)
        good = np.flatnonzero(~bad)
        for i in np.flatnonzero(bad):
            R[i] = R[good[np.argmin(abs(good - i))]]
        for _ in range(blur):
            R = (R + np.roll(R, 1, 1) + np.roll(R, -1, 1) + np.pad(R, ((1, 0), (0, 0)), "edge")[:-1] + np.pad(R, ((0, 1), (0, 0)), "edge")[1:]) / 5
        s.R = R

    def radius(s, t, z):
        k = (np.asarray(t) / (2 * math.pi) * s.nt) % s.nt
        i = np.clip(np.asarray(z) / s.len * (s.nz - 1), 0, s.nz - 1.001)
        k0, i0 = np.floor(k).astype(int) % s.nt, np.floor(i).astype(int)
        fk, fi = k - np.floor(k), i - i0
        k1 = (k0 + 1) % s.nt
        return (s.R[i0, k0] * (1 - fk) + s.R[i0, k1] * fk) * (1 - fi) + (s.R[i0 + 1, k0] * (1 - fk) + s.R[i0 + 1, k1] * fk) * fi

    def __call__(s, geo, ang=0.0, z=0.0, stiff=False, lift=0.0):
        """Place geo at an angle (degrees, 0 = front, + = wearer's left) and height. stiff keeps it flat (plates, boxes)."""
        g = geo.copy()
        c = g.co
        t0 = math.radians(ang)
        A, F, R = np.array(s.axis), np.array(s.f), np.array(s.r)
        if stiff:
            zc = float(c[:, 2].mean())
            r0 = float(s.radius(t0, z + zc))
            d = F * math.cos(t0) + R * math.sin(t0)
            side = -F * math.sin(t0) + R * math.cos(t0)
            g.co = (np.array(s.a) + np.outer(c[:, 0], side) + np.outer(r0 + lift + c[:, 1], d) + np.outer(z + c[:, 2], A)).astype(np.float32)
        else:
            rm = float(s.radius(t0, z))
            t = t0 + c[:, 0] / max(rm, 0.03)
            r = s.radius(t, z + c[:, 2]) + lift + c[:, 1]
            g.co = (np.array(s.a) + F * (np.cos(t) * r)[:, None] + R * (np.sin(t) * r)[:, None] + A * (z + c[:, 2])[:, None]).astype(np.float32)
        g.flip() if np.dot(np.cross(R, F), A) < 0 else None
        return g


def gear(w, h, d, mat, bevel=0.006, seg=2, r=None):
    """Pouch / plate blank for Wrap: width, height, depth outward; back face sits on the body."""
    return box((w, d, h), mat, (0, d / 2, 0), bevel=bevel if r is None else r, seg=seg)


def densify(geo, size):
    """Split long edges so a flat strap can bend around the body."""
    import bmesh
    ob = to_object(geo, "x", weighted=False)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for _ in range(6):
        ed = [e for e in bm.edges if abs(e.verts[0].co.x - e.verts[1].co.x) > size or abs(e.verts[0].co.z - e.verts[1].co.z) > size]
        if not ed:
            break
        bmesh.ops.subdivide_edges(bm, edges=ed, cuts=1, use_grid_fill=True)
    bm.to_mesh(ob.data)
    bm.free()
    g = mesh_geo(ob)
    bpy.data.objects.remove(ob)
    return g


# ---------------------------------------------------------------- skinning and export

class Skinner:
    """Collects parts with their skin weights, then builds one armature-bound mesh."""

    def __init__(s, h):
        from scipy.spatial import cKDTree
        s.h, s.parts, s.tree = h, [], cKDTree(h.co)

    def near(s, co, k=6, only=None):
        d, i = s.tree.query(co, k=k)
        w = 1 / (d + 1e-4) ** 2
        W = (s.h.W[i] * w[..., None]).sum(1)
        if only is not None:
            mask = np.array([any(n == b or (b.endswith("*") and n.startswith(b[:-1])) for b in only) for n in s.h.names])
            M = W * mask
            W = np.where(M.sum(1, keepdims=True) > 1e-6, M, W)  # out of reach of the wanted bones: take what is there
        return W / np.maximum(W.sum(1, keepdims=True), 1e-9)

    def add(s, geo, name, hi=None, bones=None, rigid=False, only=None):
        """bones: {bone: weight} for solid gear. rigid: one averaged weight for the whole piece. Otherwise smooth from the body."""
        n = len(geo.co)
        if bones:
            W = np.zeros((n, len(s.h.names)))
            for b, v in bones.items():
                W[:, s.h.names.index(b)] = v
        else:
            W = s.near(geo.co, only=only)
            if rigid:
                W = np.repeat(W.mean(0, keepdims=True), n, 0)
        top = np.argsort(-W, 1)[:, 4:]
        np.put_along_axis(W, top, 0, 1)
        W /= W.sum(1, keepdims=True)
        s.parts.append((name, geo, W, hi))

    def objects(s):
        out = []
        for name, geo, W, hi in s.parts:
            o = to_object(geo, name, weighted=hi is None, sharp=55)
            out.append((o, W, to_object(hi, name + "_hi", weighted=False, sharp=180) if hi is not None else None))
        return out

    def armature(s):
        arm = bpy.data.armatures.new("rig")
        ob = bpy.data.objects.new("rig", arm)
        bpy.context.scene.collection.objects.link(ob)
        select(ob)
        bpy.ops.object.mode_set(mode="EDIT")
        for n, b in s.h.bones.items():
            e = arm.edit_bones.new(n)
            e.head, e.tail, e.roll = b["head"], b["tail"], b["roll"]
        for n, b in s.h.bones.items():
            if b["parent"]:
                arm.edit_bones[n].parent = arm.edit_bones[b["parent"]]
        bpy.ops.object.mode_set(mode="OBJECT")
        return ob

    def bind(s, obs, arm, name):
        """Join the low-poly parts into one skinned mesh. obs: [(object, weights)]"""
        for o, W in obs:
            for b, n in enumerate(s.h.names):
                idx = np.flatnonzero(W[:, b] > 0.003)
                if len(idx):
                    vg = o.vertex_groups.new(name=n)
                    for i in idx:
                        vg.add([int(i)], float(W[i, b]), "REPLACE")
        select(*[o for o, _ in obs])
        bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active
        o.name = name
        o.data.name = name
        o.parent = arm
        o.modifiers.new("arm", "ARMATURE").object = arm
        return o
