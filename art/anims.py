"""Retarget CC0 Mesh2Motion clips onto a character rig. Works in glTF space on global rotations, so bone-axis conventions do not matter.
Run: /opt/bpy/bin/python art/anims.py soldier|zombie|bloater|brute|zero  ->  game/assets/characters/<set>_anims.json (read by tools/build_assets.gd)"""
import base64
import json
import os
import struct
import sys
import numpy as np

HERE = os.path.dirname(__file__)
M2M = os.environ.get("M2M_ANIMS", "/opt/mesh2motion/static/assets/human/animations")
OUT = os.path.join(HERE, "..", "game", "assets", "characters")
FPS = 30

# game name: (clip, loop, speed, start s, end s)   None = whole clip
SETS = {
    "soldier": ("vesper", {
        "idle": ("rifle-idle", 1), "walk_f": ("rifle-walk", 1), "run_f": ("rifle-run", 1), "sprint": ("sprint", 1), "walk_b": ("walk-backwards", 1), "strafe_l": ("strafe-left", 1), "strafe_r": ("strafe-right", 1),
        "crouch": ("crouch-idle", 1), "crouch_walk": ("crouch-walk", 1), "crawl": ("crawl", 1), "jump": ("jump-start", 0), "fall": ("jump-air", 1), "land": ("jump-land", 0), "slide": ("slide", 1), "roll": ("roll", 0, 1.0, 0.42, 1.33),
        "fire": ("rifle-fire", 0), "reload": ("rifle-reload", 0), "aim_pistol": ("pistol-idle-aim", 1), "reload_pistol": ("pistol-reload", 0), "throw": ("grenade-throw", 0), "melee": ("melee-hook", 0),
        "hit": ("hit-chest", 0), "death_a": ("death-a", 0), "death_b": ("death-b", 0), "death_c": ("death-c", 0), "death_d": ("death-d", 0), "use": ("fixing-kneeling", 1), "downed": ("crawl", 1), "victory": ("victory-fist-pump", 0), "menu": ("idle-foldarms", 1)}),
    "zombie": ("infected", {
        "idle": ("zombie-idle", 1), "idle2": ("zombie-idle-2", 1), "walk": ("zombie-walk", 1), "walk2": ("zombie-walk-2", 1), "walk3": ("zombie-walk-3", 1), "run": ("zombie-run", 1), "attack": ("zombie-scratch", 0), "attack2": ("two-handed-overhead-slam", 0),
        "rise": ("zombie-rise", 0), "yell": ("zombie-yell", 0), "crawl": ("crawl", 1), "hit": ("hit-chest", 0), "stagger": ("idle-shield-break", 0), "death_a": ("death-a", 0), "death_b": ("death-b", 0), "death_c": ("death-c", 0), "slam": ("attack-ground-pound", 0), "charge": ("run-anime", 1), "climb": ("climbup-1m-rm", 0)}),
}
for big in ("bloater", "brute", "zero"):  # same clips, other proportions
    SETS[big] = (big, SETS["zombie"][1])
FINGERS = ("index", "middle", "ring", "pinky", "thumb")  # posed in the game, not by clips


def load(path):
    b = open(path, "rb").read()
    n = struct.unpack_from("<I", b, 12)[0]
    g = json.loads(b[20:20 + n])
    blob = b[28 + n:]
    if "EXT_meshopt_compression" not in g.get("extensionsUsed", []):
        return g, blob
    import meshoptimizer as mo
    flat = bytearray()
    for v in g["bufferViews"]:
        c = v["extensions"]["EXT_meshopt_compression"]
        x = mo.decode_vertex_buffer(c["count"], c["byteStride"], blob[c["byteOffset"]:c["byteOffset"] + c["byteLength"]])
        f = {"NONE": None, "QUATERNION": mo.decode_filter_quat, "EXPONENTIAL": mo.decode_filter_exp, "OCTAHEDRAL": mo.decode_filter_oct}[c.get("filter", "NONE")]
        if f:
            x = f(np.ascontiguousarray(x), c["count"], c["byteStride"])
        v["byteOffset"] = len(flat)
        flat += x.tobytes()
    return g, bytes(flat)


def acc(g, blob, i):
    a = g["accessors"][i]
    v = g["bufferViews"][a["bufferView"]]
    n = {"SCALAR": 1, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
    dt = {5126: np.float32, 5123: np.uint16, 5121: np.uint8, 5122: np.int16, 5120: np.int8}[a["componentType"]]
    off = v.get("byteOffset", 0) + a.get("byteOffset", 0)
    x = np.frombuffer(blob, dt, a["count"] * n, off).reshape(-1, n).astype(np.float64)
    if a.get("normalized"):
        x = x / {np.int16: 32767, np.int8: 127, np.uint16: 65535, np.uint8: 255}[dt]
    return x


def qmul(a, b):
    x1, y1, z1, w1 = np.moveaxis(a, -1, 0)
    x2, y2, z2, w2 = np.moveaxis(b, -1, 0)
    return np.stack([w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2, w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2, w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2], -1)


qinv = lambda q: q * np.array([-1, -1, -1, 1.0])


def qrot(q, v):
    u = np.concatenate([v, np.zeros(v.shape[:-1] + (1,))], -1)
    return qmul(qmul(q, u), qinv(q))[..., :3]


def between(a, b):
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    q = np.append(np.cross(a, b), 1 + a.dot(b))
    return q / np.linalg.norm(q)


def skeleton(g):
    """name -> (parent, local rotation, local translation) following joints only, plus global rest."""
    par = {c: i for i, n in enumerate(g["nodes"]) for c in n.get("children", [])}
    nd = g["nodes"]
    glob = {}

    def world(i):
        if i not in glob:
            r, t, s = np.array(nd[i].get("rotation", [0, 0, 0, 1.0])), np.array(nd[i].get("translation", [0, 0, 0.0])), np.array(nd[i].get("scale", [1, 1, 1.0]))
            if i in par:
                pr, pt, ps = world(par[i])
                glob[i] = qmul(pr, r), pt + qrot(pr, t * ps), s * ps
            else:
                glob[i] = r, t, s
        return glob[i]
    return nd, par, world


def sample(times, vals, t, quat):
    k = np.clip(np.searchsorted(times, t, side="right") - 1, 0, max(len(times) - 2, 0))
    if len(times) < 2:
        return np.repeat(vals[:1], len(t), 0)
    f = np.clip((t - times[k]) / np.maximum(times[k + 1] - times[k], 1e-9), 0, 1)[:, None]
    a, b = vals[k], vals[k + 1]
    if quat:
        b = np.where((a * b).sum(1, keepdims=True) < 0, -b, b)
    v = a * (1 - f) + b * f
    return v / np.linalg.norm(v, axis=1, keepdims=True) if quat else v


def retarget(clip, tgt):
    """Returns times, {bone: local quats}, pelvis translation (metres, target scale)."""
    tg, tpar, tw = tgt
    g, blob = load(f"{M2M}/{clip}.glb")
    nd, par, world = skeleton(g)
    sn = {n.get("name"): i for i, n in enumerate(nd)}
    an = g["animations"][0]
    tracks, end = {}, 0
    for c in an["channels"]:
        smp = an["samplers"][c["sampler"]]
        ti = acc(g, blob, smp["input"])[:, 0]
        v = acc(g, blob, smp["output"])
        if smp.get("interpolation") == "CUBICSPLINE":
            v = v.reshape(len(ti), 3, -1)[:, 1]
        tracks[(c["target"]["node"], c["target"]["path"])] = ti, v
        end = max(end, ti[-1])
    t = np.arange(0, end + 1e-6, 1 / FPS)
    memo = {}

    def anim_world(i):
        if i not in memo:
            r = sample(*tracks[(i, "rotation")], t, True) if (i, "rotation") in tracks else np.repeat(np.array([nd[i].get("rotation", [0, 0, 0, 1.0])]), len(t), 0)
            p = sample(*tracks[(i, "translation")], t, False) if (i, "translation") in tracks else np.repeat(np.array([nd[i].get("translation", [0, 0, 0.0])]), len(t), 0)
            s = np.array(nd[i].get("scale", [1, 1, 1.0]))
            if i in par:
                pr, pt, ps = anim_world(par[i])
                memo[i] = qmul(pr, r), pt + qrot(pr, p * ps), s * ps
            else:
                memo[i] = r, p, s
        return memo[i]
    tn = {n.get("name"): i for i, n in enumerate(tg)}
    child = dict(pelvis="spine_01", spine_01="spine_02", spine_02="spine_03", spine_03="neck_01", neck_01="head")
    for s in "lr":
        child |= {f"clavicle_{s}": f"upperarm_{s}", f"upperarm_{s}": f"lowerarm_{s}", f"lowerarm_{s}": f"hand_{s}", f"hand_{s}": f"middle_01_{s}", f"thigh_{s}": f"calf_{s}", f"calf_{s}": f"foot_{s}", f"foot_{s}": f"ball_{s}"}
        for f in ("index", "middle", "ring", "pinky", "thumb"):
            child |= {f"{f}_01_{s}": f"{f}_02_{s}", f"{f}_02_{s}": f"{f}_03_{s}"}
    glob = {}
    order = []

    def visit(i):
        order.append(i)
        for c in tg[i].get("children", []):
            visit(c)
    root = tn["Root"]
    visit(root)
    for i in order:
        n = tg[i]["name"]
        if n in sn and n != "Root":
            rs, ps, _ = world(sn[n])
            rt, pt, _ = tw(i)
            A = np.array([0, 0, 0, 1.0])
            if n in child:
                ds = world(sn[child[n]])[1] - ps
                dt = tw(tn[child[n]])[1] - pt
                A = between(dt, ds)
            elif tpar.get(i) in glob and n.endswith(("_03_l", "_03_r")):
                A = glob[tpar[i]][1]
            glob[i] = qmul(qmul(anim_world(sn[n])[0], qinv(rs)), np.broadcast_to(qmul(A, rt), (len(t), 4))), A
        else:
            glob[i] = np.broadcast_to(tw(i)[0], (len(t), 4)), np.array([0, 0, 0, 1.0])
    out = {}
    for i in order:
        p = tpar.get(i)
        pg = glob[p][0] if p in glob else np.broadcast_to(tw(p)[0] if p is not None else np.array([0, 0, 0, 1.0]), (len(t), 4))
        q = qmul(qinv(pg), glob[i][0])
        for k in range(1, len(q)):
            if q[k].dot(q[k - 1]) < 0:
                q[k] = -q[k]
        out[tg[i]["name"]] = q
    sp, tp = sn["pelvis"], tn["pelvis"]
    k = tw(tp)[1][1] / world(sp)[1][1]
    move = (anim_world(sp)[1] - world(sp)[1]) * k + tw(tp)[1]
    return t, out, move


def lowest(tgt, rot, move):
    """Lowest point of knees, feet, hands and hips over the clip, allowing for the thickness of each, so clips can be set on the ground."""
    tg, par, tw = tgt
    n = len(move)
    memo = {}

    def fk(i):
        if i not in memo:
            name = tg[i].get("name")
            r = rot[name] if name in rot else np.broadcast_to(np.array(tg[i].get("rotation", [0, 0, 0, 1.0])), (n, 4))
            t = move if name == "pelvis" else np.broadcast_to(np.array(tg[i].get("translation", [0, 0, 0.0])), (n, 3))
            if name == "pelvis":  # given in world space
                memo[i] = fk(par[i])[0], t
                memo[i] = qmul(memo[i][0], r), t
            elif i in par:
                pr, pt = fk(par[i])
                memo[i] = qmul(pr, r), pt + qrot(pr, t)
            else:
                memo[i] = r, t
        return memo[i]
    ids = {x.get("name"): i for i, x in enumerate(tg)}
    return min(float((fk(ids[b])[1][:, 1] - d).min()) for b, d in (("ball_l", 0.02), ("ball_r", 0.02), ("foot_l", 0.08), ("foot_r", 0.08), ("calf_l", 0.05), ("calf_r", 0.05), ("hand_l", 0.03), ("hand_r", 0.03), ("pelvis", 0.10), ("spine_03", 0.10)))


GROUNDED = {"idle", "walk_f", "run_f", "walk_b", "strafe_l", "strafe_r", "crouch", "crouch_walk", "crawl", "downed", "use", "slide", "menu", "victory", "idle2", "walk", "walk2", "walk3", "attack", "attack2", "yell", "slam"}


if __name__ == "__main__":
    for name in sys.argv[1:] or SETS:
        body, clips = SETS[name]
        g, _ = load(f"{OUT}/{body}.glb")
        tgt = skeleton(g)
        bones = [n for n in (x.get("name") for x in g["nodes"]) if n and n not in ("rig", "body") and not n.startswith(FINGERS)]
        res = dict(fps=FPS, bones=None, clips={})
        for k, (clip, loop) in clips.items():
            t, rot, move = retarget(clip, tgt)
            names = [b for b in bones if b in rot and b != "Root"]
            low = lowest(tgt, rot, move)
            if k in GROUNDED:
                move = move - [0, low, 0]
            if abs(low) > 0.03:
                print(f"    {k}: lowest point {low:+.2f} m" + (" -> set on the ground" if k in GROUNDED else ""))
            res["bones"] = names
            q = np.stack([rot[b] for b in names], 1).astype(np.float32)
            if loop and np.linalg.norm(move[-1, [0, 2]] - move[0, [0, 2]]) > 0.25:  # strip baked travel from loops
                lin = np.linspace(0, 1, len(t))[:, None] * (move[-1] - move[0])
                lin[:, 1] = 0
                move = move - lin
            rq, rp, _ = tgt[2]([i for i, x in enumerate(tgt[0]) if x.get("name") == "Root"][0])
            move = qrot(np.broadcast_to(qinv(rq), (len(t), 4)), move - rp)  # into the root bone's own axes
            res["clips"][k] = dict(loop=loop, n=len(t), q=base64.b64encode((np.clip(q, -1, 1) * 32767).astype("<i2").tobytes()).decode(), p=base64.b64encode(move.astype("<f4").tobytes()).decode())
        json.dump(res, open(f"{OUT}/{name}_anims.json", "w"))
        print(name, len(clips), "clips", os.path.getsize(f"{OUT}/{name}_anims.json") // 1024, "KB", {k: v["n"] for k, v in res["clips"].items()})
