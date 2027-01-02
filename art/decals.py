"""Decal atlas: signage, stencils, stains, cracks, posters and screens. All names, brands and symbols are invented for this game.
Run: /opt/bpy/bin/python art/decals.py      -> game/assets/textures/decals.webp (base colour + opacity)
RECT maps each name to its place in the atlas as (u0, v0, u1, v1), top left to bottom right.
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.join(HERE, "..", "game", "assets")
SIZE, PAD = 2048, 6  # the layout is counted in these units
U = 2  # pixels per unit: small print on papers, boards and calendars can be read
FONTS = os.environ.get("PAPER_FONTS", "/opt/fonts")  # handwriting and typewriter, the same as in papers.py
BONE, INK, AMBER, RED, TEAL = (222, 218, 206), (16, 19, 22), (224, 158, 38), (196, 44, 34), (92, 208, 196)

ITEMS = {  # name: (width, height)
    "helipad": (420, 420), "site_a": (300, 300), "site_b": (300, 300), "site_c": (200, 200), "star": (200, 200), "halcyon": (200, 200),
    "oil1": (300, 300), "oil2": (240, 240), "splat": (256, 256), "splat2": (200, 200), "scorch": (256, 256), "puddle": (200, 200),
    "leak1": (128, 300), "leak2": (96, 300), "leak3": (200, 200), "crack1": (300, 300), "crack2": (300, 200), "tyre": (100, 400), "grime": (400, 100), "papers": (300, 300), "moss": (256, 160),
    "map": (300, 210), "screen_radar": (200, 150), "screen_term": (200, 150), "screen_map": (200, 150), "screen_graph": (200, 150), "screen_cctv": (200, 150), "screen_alert": (200, 150), "screen_bio": (200, 150),
    "board": (300, 200), "notes": (200, 150), "poster1": (140, 200), "poster2": (140, 200), "poster3": (140, 200), "poster4": (140, 200), "calendar": (100, 140),
    "panel": (120, 160), "keypad": (60, 90), "socket": (48, 48), "vent": (160, 100), "louvre": (160, 160), "gauges": (160, 64), "hatch": (200, 200), "drain": (120, 120), "extinguisher": (80, 80), "firstaid": (80, 80), "volt": (100, 90), "radiation": (100, 90), "bio": (100, 90), "warn": (100, 90), "flam": (90, 90), "noentry": (90, 90),
    "stripes": (512, 64), "line": (256, 24), "line_y": (256, 24), "arrow": (100, 180), "arrow_y": (100, 180), "cross": (100, 100), "bay": (200, 200),
    "t_hangar": (480, 110), "t_ops": (400, 76), "t_server": (300, 56), "t_brief": (300, 56), "t_exit": (160, 70), "t_keep": (300, 90), "t_auth": (300, 90), "t_pier": (240, 100), "t_cold": (512, 110), "t_mess": (200, 56), "t_store": (200, 56), "t_armory": (200, 56),
    "t_nine": (480, 130), "t_contain": (400, 76), "t_power": (240, 56), "t_lab": (240, 56), "t_cryo": (240, 56), "t_quar": (360, 90), "t_control": (240, 56), "t_lift": (160, 56), "t_reactor": (240, 56), "t_ward": (200, 56),
    "t_frost": (512, 110), "t_radar": (240, 56), "t_garage": (240, 56), "t_gen": (240, 56), "t_bunk": (200, 56), "t_comms": (200, 56),
    "c_north": (420, 120), "c_hesper": (420, 120), "c_orrin": (420, 120), "c_code1": (220, 60), "c_code2": (220, 60), "c_code3": (220, 60), "plate": (120, 60),
    "air1": (200, 60), "air2": (120, 60), "nostep": (120, 40), "intake": (200, 50), "perk_armor": (150, 150), "perk_reload": (150, 150), "perk_regen": (150, 150), "perk_speed": (150, 150), "perk_wind": (150, 150),
    **{f"n{i}": (64, 90) for i in range(10)},
}


def _pack():
    """Skyline packing: each picture goes to the lowest place it fits."""
    top, out = [0] * (SIZE // 4), {}
    for name, (w, h) in sorted(ITEMS.items(), key=lambda k: (-k[1][1], -k[1][0], k[0])):
        n = -(-(w + PAD * 2) // 4)
        y, x = min((max(top[i:i + n]), i) for i in range(len(top) - n + 1))
        out[name] = (x * 4 + PAD, y + PAD, w, h)
        top[x:x + n] = [y + h + PAD * 2] * n
    assert max(top) <= SIZE, f"decal atlas is full: {max(top)}"
    return out


PLACE = _pack()
RECT = {k: ((x + 0.5) / SIZE, (y + 0.5) / SIZE, (x + w - 0.5) / SIZE, (y + h - 0.5) / SIZE) for k, (x, y, w, h) in PLACE.items()}


LOOSE = [("INVENTORY", "crates in: 9", "crates out: 8", "", "DO NOT RECOUNT"), ("MEMO", "re: the hum", "It is the pipes.", "Don't record it.", "Don't hum back."),
         ("SHIFT LOG", "0200 quiet", "0300 quiet", "0400 TOO quiet", "0500 see report"), ("LOST", "1 glove, left", "1 cat, orange", "glove may be", "inside the cat"),
         ("MENU", "Mon soup", "Tue soup", "Wed OTHER soup", "Thu closed"), ("DRILL", "1 stay calm", "2 close door", "3 not THAT door"),
         ("NOTICE", "Crate 9 is not", "a coffee table.", "", "- Facilities"), ("RECEIPT", "padlock   4.50", "padlock   4.50", "padlock   4.50", "x 9"), ("TO DO", "seal door 4", "check seal", "who knocks??")]
PINNED = [("DUTY ROSTER", "Mon  Hollis", "Tue  Quill", "Wed  Hollis", "Thu  Garrick"), ("MISSING", "BOLTS the cat", "orange, rude", "answers to NO"), ("POKER", "Thursday 2100", "Garrick owes", "everybody"), ("FRIDGE", "Keep it shut.", "It is not the", "fridge humming."),
          ("FOUND", "one tooth", "not ours", "ask the doctor"), ("LAUNDRY", "Who washed the", "radio? It works", "better now."), ("FIRE DRILL", "Friday 0900", "Not a drill if", "after 0905"), ("FOR SALE", "1 telescope", "seen too much", "- Dish crew")]


def font(size, face="BarlowCondensed-Bold"):
    if face[0].islower():
        return ImageFont.truetype(f"{FONTS}/{face}/files/{face}-latin-{700 if face == 'caveat' else 400}-normal.woff2", int(size))
    return ImageFont.truetype(f"{GAME}/fonts/{face}.ttf", int(size))


def main():
    from fx import noise
    N1, N2, N3 = noise(1024, 1.4, 31), noise(1024, 0.9, 32), noise(1024, 2.0, 33)
    rng = np.random.default_rng(3)
    K = 3  # supersampling
    atlas = Image.new("RGBA", (SIZE * U, SIZE * U), (128, 128, 128, 0))
    up = lambda q, w, h: np.asarray(Image.fromarray(np.asarray(q, np.float32)).resize((w * U, h * U), Image.BICUBIC))
    crop = lambda n, w, h: np.roll(n, tuple(rng.integers(0, 1024, 2)), (0, 1))[:h, :w]

    def new(name, bg=(0, 0, 0, 0)):
        w, h = ITEMS[name]
        im = Image.new("RGBA", (w * K, h * K), bg)
        return im, ImageDraw.Draw(im), w * K, h * K

    def put(name, im, wear=0.45, edge=0.0):
        """wear: how much paint has flaked off."""
        w, h = ITEMS[name]
        a = np.asarray(im.resize((w * U, h * U), Image.LANCZOS), np.float32) / 255
        a = a.copy()
        if wear:
            n = up(crop(N1, w, h) * 0.6 + crop(N2, w, h) * 0.4, w, h)
            a[..., 3] *= np.clip((n - wear * 0.55) * 9 + 0.5, 0, 1) * 0.35 + 0.65 * np.clip((n - wear * 0.45) * 14 + 0.5, 0, 1)
            a[..., :3] *= (0.82 + 0.3 * up(crop(N3, w, h), w, h))[..., None]
        solid = a[..., 3:] > 0.02
        mean = (a[..., :3] * solid).sum((0, 1)) / max(solid.sum(), 1)
        a[..., :3] = np.where(solid, a[..., :3], mean)  # no dark fringe when filtered
        x, y = PLACE[name][:2]
        atlas.paste(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), "RGBA"), (x * U, y * U))

    def raw(name, rgb, alpha, soft=0):
        x, y, w, h = PLACE[name]
        if soft:
            yy, xx = np.mgrid[0:h, 0:w]
            alpha = alpha * np.clip(np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy)) / soft, 0, 1)
        rgb = np.broadcast_to(np.asarray(rgb, np.float32), (h, w, 3)) / (255 if np.max(rgb) > 1.01 else 1)
        a = np.stack([up(rgb[..., i], w, h) for i in range(3)] + [up(np.clip(alpha, 0, 1), w, h)], -1)
        atlas.paste(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), "RGBA"), (x * U, y * U))

    def text(d, box, s, color, face="BarlowCondensed-Bold", align="l", size=None, spacing=0):
        x0, y0, x1, y1 = box
        size = size or (y1 - y0) * 1.0
        while True:
            f = font(size, face)
            l, t, r, b = d.textbbox((0, 0), s, font=f)
            if r - l <= x1 - x0 or size < 8:
                break
            size *= 0.96
        x = x0 if align == "l" else (x0 + x1 - (r - l)) / 2 if align == "c" else x1 - (r - l)
        d.text((x - l, (y0 + y1 - (b - t)) / 2 - t), s, font=f, fill=color)

    def slip(d, box, note, face):
        """A small sheet with a heading and a few real lines."""
        x0, y0, x1, y1 = box
        w, h = x1 - x0, y1 - y0
        head, *lines = note
        text(d, (x0 + w * 0.09, y0 + h * 0.09, x1 - w * 0.09, y0 + h * 0.25), head, (40, 38, 36))
        d.line((x0 + w * 0.09, y0 + h * 0.28, x1 - w * 0.09, y0 + h * 0.28), fill=(90, 88, 84), width=K)
        size = h * (0.135 if face == "caveat" else 0.105)
        for k, s in enumerate(lines):
            y = y0 + h * (0.33 + k * 0.145)
            text(d, (x0 + w * 0.09, y, x1 - w * 0.05, y + h * 0.12), s, (38, 48, 96) if face == "caveat" else (58, 56, 54), face, size=size)

    def stencil(name, s, color=BONE, sub=None, box=None, wear=0.45, num=None):
        im, d, w, h = new(name)
        if box:
            d.rounded_rectangle((0, 0, w - 1, h - 1), 10 * K, fill=box)
        m = h * 0.14
        x = m * (1 if box else 0.2)
        if num:
            d.rectangle((x, m, x + h * 0.62, h - m), fill=color)
            text(d, (x + h * 0.06, m * 1.3, x + h * 0.56, h - m * 1.3), num, box or INK, align="c")
            x += h * 0.8
        text(d, (x, m * 0.6, w - m, h * (0.66 if sub else 0.94) - m * 0.1), s, color)
        if sub:
            text(d, (x, h * 0.68, w - m, h - m * 0.6), sub, color, "BarlowCondensed-Medium")
        put(name, im, wear)

    # ---- floor markings
    im, d, w, h = new("helipad")
    d.ellipse((4, 4, w - 5, h - 5), outline=BONE, width=w // 22)
    for x in (0.31, 0.60):
        d.rectangle((w * x, h * 0.25, w * (x + 0.09), h * 0.75), fill=BONE)
    d.rectangle((w * 0.31, h * 0.455, w * 0.69, h * 0.545), fill=BONE)
    put("helipad", im, 0.62)
    for c in "abc":
        im, d, w, h = new(f"site_{c}")
        d.ellipse((6, 6, w - 7, h - 7), outline=BONE, width=w // 24)
        d.ellipse((w * 0.07, w * 0.07, w * 0.93, w * 0.93), outline=BONE, width=w // 90)
        text(d, (w * 0.2, h * 0.16, w * 0.8, h * 0.84), c.upper(), BONE, align="c")
        for k in range(4):  # stencil bridges
            a = k * math.pi / 2 + math.pi / 4
            d.line((w / 2 + math.cos(a) * w * 0.40, h / 2 + math.sin(a) * h * 0.40, w / 2 + math.cos(a) * w * 0.52, h / 2 + math.sin(a) * h * 0.52), fill=(0, 0, 0, 0), width=w // 30)
        put(f"site_{c}", im, 0.55)
    im, d, w, h = new("star")  # the unit's evening star over a horizon
    c, R, r = w / 2, w * 0.48, w * 0.10
    d.polygon([(c + math.cos(math.pi / 4 * i - math.pi / 2) * (R if i % 2 == 0 else r), c + math.sin(math.pi / 4 * i - math.pi / 2) * (R if i % 2 == 0 else r)) for i in range(8)], fill=BONE)
    d.rectangle((0, c + w * 0.055, w, c + w * 0.085), fill=(0, 0, 0, 0))
    put("star", im, 0.3)
    im, d, w, h = new("halcyon")  # Halcyon Directorate: three ascending wings in a hexagon
    hx = [(w / 2 + math.cos(math.pi / 3 * i + math.pi / 6) * w * 0.48, h / 2 + math.sin(math.pi / 3 * i + math.pi / 6) * h * 0.48) for i in range(6)]
    d.line(hx + hx[:2], fill=BONE, width=w // 22, joint="curve")
    for i in range(3):
        y = h * (0.66 - 0.14 * i)
        d.polygon([(w * 0.24, y), (w * 0.5, y - h * 0.15), (w * 0.76, y), (w * 0.76, y + h * 0.055), (w * 0.5, y - h * 0.08), (w * 0.24, y + h * 0.055)], fill=BONE)
    put("halcyon", im, 0.25)
    im, d, w, h = new("stripes")
    d.rectangle((0, 0, w, h), fill=(*INK, 255))
    for i in range(-2, 18):
        x = i * w / 8
        d.polygon([(x, h), (x + h, 0), (x + h + w / 16, 0), (x + w / 16, h)], fill=AMBER)
    put("stripes", im, 0.38)
    for n, c in (("line", BONE), ("line_y", AMBER)):
        im, d, w, h = new(n)
        d.rectangle((0, h * 0.1, w, h * 0.9), fill=c)
        put(n, im, 0.55)
    for n, c in (("arrow", BONE), ("arrow_y", AMBER)):
        im, d, w, h = new(n)
        d.polygon([(w * 0.5, 0), (w, h * 0.42), (w * 0.66, h * 0.42), (w * 0.66, h), (w * 0.34, h), (w * 0.34, h * 0.42), (0, h * 0.42)], fill=c)
        put(n, im, 0.5)
    im, d, w, h = new("cross")
    d.line((0, 0, w, h), fill=AMBER, width=w // 7)
    d.line((0, h, w, 0), fill=AMBER, width=w // 7)
    put("cross", im, 0.5)
    im, d, w, h = new("bay")
    d.rectangle((w * 0.02, h * 0.02, w * 0.98, h * 0.98), outline=AMBER, width=w // 26)
    put("bay", im, 0.55)
    for i in range(10):
        im, d, w, h = new(f"n{i}")
        text(d, (0, 0, w, h), str(i), BONE, align="c")
        put(f"n{i}", im, 0.4)

    # ---- signs
    dk, gr, am = (24, 29, 33, 255), (38, 72, 62, 255), (*AMBER, 255)
    stencil("t_hangar", "HANGAR 2", sub="ROTARY WING MAINTENANCE", wear=0.5)
    stencil("t_ops", "OPERATIONS", box=dk, num="1", wear=0.2)
    stencil("t_server", "SERVER ROOM", box=dk, num="B", wear=0.15)
    stencil("t_brief", "BRIEFING", box=dk, num="2", wear=0.15)
    stencil("t_mess", "MESS", box=dk, num="3", wear=0.15)
    stencil("t_store", "STORES", box=dk, num="4", wear=0.2)
    stencil("t_armory", "ARMORY", box=dk, num="5", wear=0.2)
    stencil("t_exit", "EXIT", (214, 255, 226), box=(20, 92, 58, 255), wear=0)
    stencil("t_keep", "KEEP CLEAR", INK, sub="AIRCRAFT MOVEMENTS AT ALL HOURS", box=am, wear=0.3)
    stencil("t_auth", "AUTHORIZED ACCESS", BONE, sub="IDENTIFICATION REQUIRED BEYOND THIS POINT", box=(132, 32, 26, 255), wear=0.3)
    stencil("t_pier", "PIER 4", wear=0.5)
    stencil("t_cold", "COLDHARBOR", sub="JOINT LOGISTICS TERMINAL", wear=0.45)
    stencil("t_nine", "SUBLEVEL 9", sub="NO UNESCORTED PERSONNEL", color=AMBER, wear=0.5)
    stencil("t_contain", "CONTAINMENT", INK, box=am, wear=0.4)
    stencil("t_quar", "QUARANTINE", sub="DOORS SEAL WITHOUT WARNING", box=(132, 32, 26, 255), wear=0.45)
    for n, s, k in (("t_power", "POWER", "P"), ("t_lab", "LABORATORY", "L"), ("t_cryo", "CRYO STORE", "C"), ("t_control", "CONTROL", "1"), ("t_lift", "LIFT", "0"), ("t_reactor", "REACTOR", "R"), ("t_ward", "WARD", "W"),
                    ("t_radar", "RADAR", "R"), ("t_garage", "VEHICLES", "V"), ("t_gen", "GENERATORS", "G"), ("t_bunk", "QUARTERS", "Q"), ("t_comms", "COMMS", "C")):
        stencil(n, s, box=dk, num=k, wear=0.25)
    stencil("t_frost", "FROSTLINE", sub="EARLY WARNING STATION 31", wear=0.45)
    for n, s, sub, icon in (("c_north", "NORTHVALE", "INTERMODAL", 0), ("c_hesper", "HESPER LINE", None, 1), ("c_orrin", "ORRIN FREIGHT", "COLD CHAIN", 2)):
        im, d, w, h = new(n)
        q = h * 0.8
        o = h * 0.1
        if icon == 0:
            d.polygon([(o, o + q), (o + q / 2, o), (o + q, o + q), (o + q * 0.5, o + q * 0.7)], fill=BONE)
        elif icon == 1:
            d.ellipse((o, o, o + q, o + q), outline=BONE, width=int(q * 0.12))
            d.rectangle((o, o + q * 0.44, o + q, o + q * 0.56), fill=BONE)
        else:
            for k in range(3):
                d.rectangle((o + k * q * 0.36, o + q * 0.16 * k, o + k * q * 0.36 + q * 0.24, o + q), fill=BONE)
        text(d, (h * 1.15, h * 0.06, w, h * (0.68 if sub else 0.92)), s, BONE)
        if sub:
            text(d, (h * 1.17, h * 0.68, w, h * 0.94), sub, BONE, "BarlowCondensed-Medium")
        put(n, im, 0.42)
    for n, s in (("c_code1", "NVLU 204817 3"), ("c_code2", "HSPU 771203 6"), ("c_code3", "ORFU 090554 1")):
        im, d, w, h = new(n)
        text(d, (0, 0, w, h * 0.62), s, BONE)
        text(d, (0, h * 0.62, w, h), "MAX 30480 KG   TARE 2230 KG", BONE, "BarlowCondensed-Medium")
        put(n, im, 0.35)
    stencil("plate", "V-318 K", INK, box=(200, 198, 188, 255), wear=0.15)
    stencil("air1", "VSP 07", wear=0.15)
    stencil("air2", "731", wear=0.15)
    stencil("nostep", "NO STEP", AMBER, wear=0.2)
    stencil("intake", "INTAKE  DANGER", RED, wear=0.1)
    for n, c, shape in (("volt", AMBER, "bolt"), ("radiation", AMBER, "rad"), ("bio", AMBER, "bio"), ("warn", AMBER, "!")):
        im, d, w, h = new(n)
        d.polygon([(w / 2, h * 0.02), (w * 0.99, h * 0.97), (w * 0.01, h * 0.97)], fill=c)
        d.line([(w / 2, h * 0.11), (w * 0.91, h * 0.92), (w * 0.09, h * 0.92), (w / 2, h * 0.11)], fill=INK, width=w // 28, joint="curve")
        cx, cy = w / 2, h * 0.66
        if shape == "bolt":
            d.polygon([(w * 0.54, h * 0.34), (w * 0.40, h * 0.66), (w * 0.50, h * 0.66), (w * 0.44, h * 0.88), (w * 0.62, h * 0.57), (w * 0.52, h * 0.57)], fill=INK)
        elif shape == "!":
            text(d, (w * 0.35, h * 0.34, w * 0.65, h * 0.88), "!", INK, align="c")
        elif shape == "rad":
            for k in range(3):
                d.pieslice((cx - w * 0.19, cy - w * 0.19, cx + w * 0.19, cy + w * 0.19), k * 120 + 60, k * 120 + 120, fill=INK)
            d.ellipse((cx - w * 0.05, cy - w * 0.05, cx + w * 0.05, cy + w * 0.05), fill=INK, outline=c, width=w // 60)
        else:
            for k in range(3):
                a = math.radians(k * 120 - 90)
                x, y = cx + math.cos(a) * w * 0.10, cy + math.sin(a) * w * 0.10
                d.ellipse((x - w * 0.10, y - w * 0.10, x + w * 0.10, y + w * 0.10), outline=INK, width=w // 32)
        put(n, im, 0.15)
    for n, c, t_ in (("flam", RED, "FLAMMABLE"), ("noentry", RED, "")):
        im, d, w, h = new(n)
        if t_:
            d.polygon([(w / 2, 0), (w, h / 2), (w / 2, h), (0, h / 2)], fill=c)
            d.polygon([(w * 0.5, h * 0.2), (w * 0.64, h * 0.42), (w * 0.58, h * 0.56), (w * 0.42, h * 0.56), (w * 0.36, h * 0.42)], fill=BONE)
            text(d, (w * 0.2, h * 0.60, w * 0.8, h * 0.74), t_, BONE, align="c")
        else:
            d.ellipse((0, 0, w - 1, h - 1), fill=c)
            d.rectangle((w * 0.18, h * 0.42, w * 0.82, h * 0.58), fill=BONE)
        put(n, im, 0.15)
    for n, c in (("extinguisher", RED), ("firstaid", (34, 120, 76))):
        im, d, w, h = new(n, (*c, 255))
        if n == "firstaid":
            d.rectangle((w * 0.42, h * 0.2, w * 0.58, h * 0.8), fill=BONE)
            d.rectangle((w * 0.2, h * 0.42, w * 0.8, h * 0.58), fill=BONE)
        else:
            d.rounded_rectangle((w * 0.40, h * 0.34, w * 0.62, h * 0.86), w // 12, fill=BONE)
            d.line([(w * 0.5, h * 0.34), (w * 0.5, h * 0.2), (w * 0.3, h * 0.28), (w * 0.28, h * 0.6)], fill=BONE, width=w // 20)
        put(n, im, 0.1)

    # ---- dirt and damage
    def radial(w, h, seed, rough=0.5, p=1.0):
        y, x = np.mgrid[0:h, 0:w]
        r = np.hypot((x - w / 2) / (w / 2), (y - h / 2) / (h / 2))
        return r + (crop(N3, w, h) - 0.5) * rough * 1.4 + (crop(N1, w, h) - 0.5) * rough * 0.5
    for n, c, a in (("oil1", (10, 9, 8), 0.86), ("oil2", (14, 11, 9), 0.8), ("puddle", (20, 22, 24), 0.5), ("splat", (52, 6, 5), 0.95), ("splat2", (60, 8, 6), 0.95)):
        w, h = ITEMS[n]
        r = radial(w, h, 0, 0.95 if "splat" in n else 0.8)
        al = np.clip((0.62 - r) * (11 if "splat" in n else 7), 0, 1)
        if "splat" in n:
            y, x = np.mgrid[0:h, 0:w]
            for _ in range(46):
                t, q = rng.random() * 6.28, 0.34 + rng.random() * 0.6
                px, py, s = w / 2 * (1 + math.cos(t) * q), h / 2 * (1 + math.sin(t) * q), rng.random() ** 2 * 8 + 1.5
                al = np.maximum(al, np.clip(s - np.hypot(x - px, y - py), 0, 1))
        else:
            al = np.maximum(al, np.clip((0.95 - r) * 2, 0, 1) * 0.35)
        raw(n, c, al * a * (0.8 + 0.2 * crop(N1, w, h)), 24)
    w, h = ITEMS["scorch"]
    raw("scorch", (9, 8, 8), np.clip(1.05 - radial(w, h, 0, 0.7), 0, 1) ** 1.3 * 1.1, 40)
    for n, c in (("leak1", (54, 32, 18)), ("leak2", (22, 22, 20)), ("leak3", (60, 40, 22))):
        w, h = ITEMS[n]
        col = np.zeros(w)
        for _ in range(int(w / 7)):
            x0, s, L = rng.random() * w, rng.random() * w * 0.05 + 1.5, rng.random()
            col = np.maximum(col, np.exp(-((np.arange(w) - x0) / s) ** 2) * L)
        y = np.linspace(0, 1, h)[:, None]
        al = np.clip(col[None] * 1.5 - y * 1.05, 0, 1) * (0.6 + 0.6 * crop(N1, w, h)) * np.clip(np.minimum(np.arange(w), w - 1 - np.arange(w)) / 10, 0, 1)[None] * np.clip(y * 40, 0, 1)
        raw(n, c, al * 0.85)
    for n in ("crack1", "crack2"):
        im, d, w, h = new(n)
        for b in range(5):
            t = b * 1.26 + rng.random()
            x, y, wd = w / 2, h / 2, w / 70
            for s in range(26):
                t += (rng.random() - 0.5) * 0.9
                x1, y1 = x + math.cos(t) * w * 0.022, y + math.sin(t) * h * 0.022
                d.line((x, y, x1, y1), fill=(14, 13, 12, 235), width=max(2, int(wd)))
                if rng.random() < 0.14:
                    tt, xx, yy = t + rng.choice([-1, 1]) * 0.9, x1, y1
                    for _ in range(8):
                        tt += (rng.random() - 0.5) * 0.9
                        a, bb = xx + math.cos(tt) * w * 0.02, yy + math.sin(tt) * h * 0.02
                        d.line((xx, yy, a, bb), fill=(14, 13, 12, 190), width=max(2, int(wd * 0.5)))
                        xx, yy = a, bb
                x, y, wd = x1, y1, wd * 0.95
        put(n, im, 0)
    w, h = ITEMS["tyre"]
    y, x = np.mgrid[0:h, 0:w]
    tread = ((y + np.abs(x - w / 2) * 0.7) % 15 < 9) * (np.abs(x - w / 2) < w * 0.36) * (np.abs(x % 23 - 11) > 1.5)
    raw("tyre", (16, 15, 14), np.asarray(Image.fromarray((tread * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1)), float) / 255 * np.clip(crop(N1, w, h) * 1.6 - 0.35, 0, 1) * np.clip(np.minimum(y, h - y) / 60, 0, 1) * 0.75)
    w, h = ITEMS["grime"]
    y, x = np.mgrid[0:h, 0:w]
    raw("grime", (20, 18, 15), np.clip(y / h * 1.5 - crop(N1, w, h) * 0.9 - 0.1, 0, 1) * np.clip(np.minimum(x, w - x) / 40, 0, 1) * 0.9)
    w, h = ITEMS["moss"]
    raw("moss", (34, 44, 20), np.clip((0.9 - radial(w, h, 0, 1.0)) * 5, 0, 1) * np.clip(crop(N2, w, h) * 2.2 - 0.5, 0, 1) * 0.9, 30)
    im, d, w, h = new("papers")
    for i, note in enumerate(LOOSE):
        k = 0.78 + rng.random() * 0.22
        p = Image.new("RGBA", (int(w * 0.23), int(w * 0.31)), (*[int(c * k) for c in (214, 208, 192)], 255))
        slip(ImageDraw.Draw(p), (0, 0, p.width, p.height), note, "special-elite" if i % 3 else "caveat")
        p = p.rotate(rng.random() * 360, expand=True, resample=Image.BICUBIC)
        cell = ((i * 4) % 9 % 3, (i * 4) % 9 // 3)  # one for each ninth of the floor, so that most can be read
        im.alpha_composite(p, tuple(int((cell[q] + 0.5 + rng.uniform(-0.3, 0.3)) / 3 * (w - (p.width, p.height)[q])) for q in (0, 1)))
    put("papers", im, 0.1)

    # ---- screens, boards and controls
    def crt(name, color, draw):
        im, d, w, h = new(name, (*[int(c * 0.10) for c in color], 255))
        draw(d, w, h)
        a = im.filter(ImageFilter.GaussianBlur(K * 1.2))
        im = Image.blend(im, a, 0.35)
        put(name, im, 0)
    G, A, B_, R = (110, 255, 170), (255, 186, 80), (120, 200, 255), (255, 84, 60)

    def rows(d, w, h, c, n=11, x=0.07, head=""):
        text(d, (w * x, h * 0.06, w * 0.95, h * 0.17), head, c)
        for k in range(n):
            yy = h * (0.24 + k * 0.066)
            xx = w * x
            for _ in range(rng.integers(2, 6)):
                L = w * rng.uniform(0.04, 0.2)
                if xx + L > w * 0.93:
                    break
                d.rectangle((xx, yy, xx + L, yy + h * 0.028), fill=tuple(int(v * rng.uniform(0.35, 1)) for v in c))
                xx += L + w * 0.025

    def radar(d, w, h):
        c = (w * 0.5, h * 0.5)
        for k in (0.15, 0.30, 0.45):
            d.ellipse((c[0] - h * k, c[1] - h * k, c[0] + h * k, c[1] + h * k), outline=tuple(int(v * 0.5) for v in G), width=K)
        d.pieslice((c[0] - h * 0.45, c[1] - h * 0.45, c[0] + h * 0.45, c[1] + h * 0.45), 300, 345, fill=tuple(int(v * 0.45) for v in G))
        d.line((c[0], c[1], c[0] + h * 0.45 * math.cos(math.radians(345)), c[1] + h * 0.45 * math.sin(math.radians(345))), fill=G, width=K * 2)
        for p in ((0.62, 0.34), (0.40, 0.62), (0.55, 0.72), (0.36, 0.36)):
            d.ellipse((w * p[0] - 9, h * p[1] - 9, w * p[0] + 9, h * p[1] + 9), fill=G)
    crt("screen_radar", G, radar)
    crt("screen_term", G, lambda d, w, h: rows(d, w, h, G, head="NODE 04  /  TRAFFIC"))

    def smap(d, w, h):
        for k in range(7):
            pts = [(w * (i / 20), h * (0.16 + k * 0.12) + math.sin(i * 0.6 + k) * h * 0.05 + math.sin(i * 1.7 + k * 2) * h * 0.02) for i in range(21)]
            d.line(pts, fill=tuple(int(v * 0.45) for v in B_), width=K)
        for p in ((0.3, 0.4), (0.62, 0.55), (0.75, 0.3)):
            d.rectangle((w * p[0] - 12, h * p[1] - 12, w * p[0] + 12, h * p[1] + 12), outline=A, width=K * 2)
        d.line((w * 0.3, h * 0.4, w * 0.62, h * 0.55, w * 0.75, h * 0.3), fill=A, width=K)
    crt("screen_map", B_, smap)

    def graph(d, w, h):
        text(d, (w * 0.06, h * 0.05, w * 0.9, h * 0.16), "GRID LOAD", A)
        for j in range(3):
            pts = [(w * (0.06 + i * 0.022), h * (0.42 + j * 0.2) - h * 0.11 * (0.5 + 0.5 * math.sin(i * (0.5 + j * 0.2)) * rng.random())) for i in range(41)]
            d.line(pts, fill=(A, B_, G)[j], width=K * 2)
    crt("screen_graph", A, graph)

    def cctv(d, w, h):
        d.rectangle((0, 0, w, h), fill=(26, 32, 34, 255))
        d.polygon([(0, h), (w * 0.34, h * 0.45), (w * 0.66, h * 0.45), (w, h)], fill=(58, 66, 68, 255))
        d.rectangle((w * 0.40, h * 0.25, w * 0.60, h * 0.45), fill=(84, 92, 92, 255))
        text(d, (w * 0.05, h * 0.05, w * 0.6, h * 0.15), "CAM 07", (210, 220, 220))
    crt("screen_cctv", (200, 220, 220), cctv)

    def alert(d, w, h):
        d.rectangle((w * 0.06, h * 0.1, w * 0.94, h * 0.9), outline=R, width=K * 4)
        text(d, (w * 0.12, h * 0.2, w * 0.88, h * 0.56), "BREACH", R, align="c")
        text(d, (w * 0.12, h * 0.6, w * 0.88, h * 0.78), "SECTOR 9 SEALED", R, "BarlowCondensed-Medium", "c")
    crt("screen_alert", R, alert)

    def bio(d, w, h):
        text(d, (w * 0.06, h * 0.05, w * 0.9, h * 0.16), "SUBJECT 31", TEAL)
        for j in range(4):
            y = h * (0.3 + j * 0.17)
            pts = []
            for i in range(60):
                k = i % 15
                pts.append((w * (0.05 + i * 0.0152), y - h * (0.10 if k == 6 else -0.05 if k == 7 else 0.015 * math.sin(i)) * (1 if j < 2 else 0.2)))
            d.line(pts, fill=TEAL if j < 2 else R, width=K * 2)
    crt("screen_bio", TEAL, bio)

    im, d, w, h = new("map", (*[196, 190, 170], 255))
    for k in range(18):
        cx, cy = (0.35, 0.45) if k < 10 else (0.75, 0.6)
        r = (k % 10 + 1) * 0.045
        pts = [(w * (cx + math.cos(a) * r * (1 + 0.25 * math.sin(a * 3 + k * 0.1))), h * (cy + math.sin(a) * r * 1.3 * (1 + 0.2 * math.cos(a * 2)))) for a in np.linspace(0, 6.283, 50)]
        d.line(pts, fill=(140, 120, 88), width=K)
    d.line([(0, h * 0.7), (w * 0.3, h * 0.62), (w * 0.55, h * 0.8), (w, h * 0.72)], fill=(70, 100, 120), width=K * 5)
    for p in ((0.42, 0.5), (0.7, 0.42), (0.24, 0.34)):
        d.ellipse((w * p[0] - 22, h * p[1] - 22, w * p[0] + 22, h * p[1] + 22), outline=RED, width=K * 2)
    d.line((w * 0.42, h * 0.5, w * 0.7, h * 0.42), fill=RED, width=K * 2)
    for x, y, s in ((0.45, 0.52, "we are here"), (0.66, 0.29, "IT was here"), (0.06, 0.24, "DON'T"), (0.06, 0.82, "river (do not fish)")):
        text(d, (w * x, h * y, w * 0.99, h * (y + 0.085)), s, RED if y < 0.8 else (50, 76, 96), "caveat")
    put("map", im, 0)
    for n, bg in (("board", (122, 92, 60)), ("notes", (214, 214, 206))):
        im, d, w, h = new(n, (*bg, 255))
        for i, note in enumerate(PINNED if n == "board" else ()):
            pw, ph = w * rng.uniform(0.20, 0.225), h * rng.uniform(0.38, 0.44)
            p = Image.new("RGBA", (int(pw), int(ph)), ([(226, 222, 208), (206, 202, 190), (196, 202, 186), (226, 196, 120)][i % 4] + (255,)))
            slip(ImageDraw.Draw(p), (0, 0, p.width, p.height), note, "caveat" if i % 2 else "special-elite")
            p = p.rotate(rng.uniform(-4, 4), expand=True, resample=Image.BICUBIC)
            x, y = int(w * (0.025 + 0.243 * (i % 4))), int(h * (0.05 + 0.48 * (i // 4)) + rng.uniform(-3, 3) * K)
            im.alpha_composite(p, (x, y))
            d.ellipse((x + p.width / 2 - 8, y + 2, x + p.width / 2 + 8, y + 18), fill=RED)
        if n == "notes":
            pen = (34, 52, 104)
            for k, (s, c) in enumerate((("9 CRATES", pen), ("8 SIGNED FOR", pen), ("1 HUMS", RED))):
                text(d, (w * 0.06, h * (0.07 + k * 0.21), w * 0.66, h * (0.25 + k * 0.21)), s, c, "permanent-marker")
            d.ellipse((w * 0.03, h * 0.47, w * 0.50, h * 0.71), outline=RED, width=K * 2)
            d.line((w * 0.50, h * 0.59, w * 0.64, h * 0.59), fill=RED, width=K * 2)
            text(d, (w * 0.66, h * 0.48, w * 0.97, h * 0.70), "WHY?", RED, "permanent-marker")
            text(d, (w * 0.06, h * 0.76, w * 0.95, h * 0.85), "it stopped when we stopped counting", pen, "caveat")
            text(d, (w * 0.06, h * 0.87, w * 0.95, h * 0.95), "DO NOT ERASE. I MEAN IT. - Quill", pen, "caveat")
        put(n, im, 0.05)
    posters = (("poster1", (30, 44, 54), "STAY SHARP", "REPORT WHAT YOU SEE", AMBER), ("poster2", (140, 46, 34), "SEAL IT", "EVERY DOOR  EVERY TIME", BONE),
               ("poster3", (196, 186, 160), "QUIET HANDS", "LOUD MISTAKES", (40, 50, 56)), ("poster4", (38, 64, 54), "CHECK YOUR MASK", "THEN CHECK THEIRS", (226, 206, 150)))
    for i, (n, bg, a, b, c) in enumerate(posters):
        im, d, w, h = new(n, (*bg, 255))
        d.rectangle((w * 0.05, h * 0.035, w * 0.95, h * 0.965), outline=c, width=K * 2)
        if i == 0:
            d.ellipse((w * 0.2, h * 0.2, w * 0.8, h * 0.5), outline=c, width=K * 5)
            d.ellipse((w * 0.4, h * 0.265, w * 0.6, h * 0.435), fill=c)
        elif i == 1:
            d.ellipse((w * 0.22, h * 0.14, w * 0.78, h * 0.56), outline=c, width=K * 8)
            for k in range(3):
                t = math.radians(k * 60)
                d.line((w * 0.5 - math.cos(t) * w * 0.26, h * 0.35 - math.sin(t) * w * 0.26, w * 0.5 + math.cos(t) * w * 0.26, h * 0.35 + math.sin(t) * w * 0.26), fill=c, width=K * 5)
        elif i == 2:
            for k in range(4):
                d.rounded_rectangle((w * (0.25 + k * 0.13), h * (0.2 + 0.03 * abs(k - 1.5)), w * (0.35 + k * 0.13), h * 0.5), 12, fill=c)
            d.rectangle((w * 0.25, h * 0.42, w * 0.74, h * 0.56), fill=c)
        else:
            d.ellipse((w * 0.26, h * 0.14, w * 0.74, h * 0.52), fill=c)
            d.ellipse((w * 0.32, h * 0.24, w * 0.47, h * 0.34), fill=bg)
            d.ellipse((w * 0.53, h * 0.24, w * 0.68, h * 0.34), fill=bg)
            d.ellipse((w * 0.41, h * 0.40, w * 0.59, h * 0.50), fill=bg)
        text(d, (w * 0.1, h * 0.62, w * 0.9, h * 0.78), a, c, align="c")
        text(d, (w * 0.1, h * 0.80, w * 0.9, h * 0.88), b, c, "BarlowCondensed-Medium", "c")
        put(n, im, 0.22)
    im, d, w, h = new("calendar", (224, 220, 210, 255))
    d.rectangle((0, 0, w, h * 0.3), fill=(*RED, 255))
    text(d, (w * 0.08, h * 0.05, w * 0.92, h * 0.2), "NOVEMBER", BONE, align="c")
    text(d, (w * 0.08, h * 0.2, w * 0.92, h * 0.27), "HALCYON WISHES YOU A SAFE MONTH", BONE, "BarlowCondensed-Medium", "c")
    for day in range(1, 31):
        r, c = divmod(day + 1, 7)
        x, y = w * (0.06 + c * 0.128), h * (0.345 + r * 0.125)
        text(d, (x, y, x + w * 0.11, y + h * 0.085), str(day), (70, 68, 64) if day != 17 else RED, align="c")
        if day < 17:
            d.line((x, y + h * 0.09, x + w * 0.11, y), fill=(60, 74, 120), width=K)
        elif day == 17:
            d.ellipse((x - w * 0.02, y - h * 0.015, x + w * 0.13, y + h * 0.10), outline=RED, width=K)
    put("calendar", im, 0.1)
    im, d, w, h = new("panel", (62, 70, 74, 255))
    d.rectangle((w * 0.06, h * 0.05, w * 0.94, h * 0.95), outline=(36, 40, 44), width=K * 2)
    for r in range(5):
        for c in range(4):
            x, y = w * (0.2 + c * 0.2), h * (0.45 + r * 0.1)
            col = [(210, 60, 44), (230, 170, 50), (90, 190, 110), (150, 156, 160)][(r * 3 + c * 5) % 4]
            d.ellipse((x - w * 0.055, y - w * 0.055, x + w * 0.055, y + w * 0.055), fill=col, outline=(24, 26, 28), width=K)
    d.rectangle((w * 0.14, h * 0.11, w * 0.86, h * 0.33), fill=(14, 30, 28))
    text(d, (w * 0.2, h * 0.14, w * 0.8, h * 0.3), "  61.8", (120, 240, 190))
    put("panel", im, 0.1)
    im, d, w, h = new("keypad", (40, 44, 48, 255))
    d.rectangle((w * 0.12, h * 0.07, w * 0.88, h * 0.26), fill=(150, 40, 30))
    for r in range(4):
        for c in range(3):
            x, y = w * (0.14 + c * 0.26), h * (0.34 + r * 0.155)
            d.rectangle((x, y, x + w * 0.2, y + h * 0.11), fill=(168, 170, 168) if r * 3 + c != 8 else (120, 118, 108))  # one key is worn
            text(d, (x, y, x + w * 0.2, y + h * 0.10), "123456789*0#"[r * 3 + c], (30, 32, 34), align="c")
    put("keypad", im, 0.05)
    im, d, w, h = new("socket", (210, 208, 200, 255))
    for x in (0.3, 0.7):
        d.ellipse((w * x - w * 0.14, h * 0.36, w * x + w * 0.14, h * 0.64), fill=(70, 70, 70))
    put("socket", im, 0.1)
    for n, k in (("vent", 9), ("louvre", 14)):
        im, d, w, h = new(n, (96, 100, 102, 255))
        d.rectangle((w * 0.03, h * 0.04, w * 0.97, h * 0.96), outline=(60, 64, 66), width=K * 2)
        for i in range(k):
            y = h * (0.10 + i * 0.8 / k)
            d.rectangle((w * 0.08, y, w * 0.92, y + h * 0.42 / k), fill=(18, 20, 22))
            d.rectangle((w * 0.08, y + h * 0.42 / k, w * 0.92, y + h * 0.52 / k), fill=(140, 144, 146))
        put(n, im, 0.15)
    im, d, w, h = new("gauges", (70, 76, 78, 255))
    for i in range(3):
        x = w * (0.18 + i * 0.32)
        d.ellipse((x - h * 0.38, h * 0.12, x + h * 0.38, h * 0.88), fill=(214, 210, 196), outline=(28, 30, 32), width=K * 3)
        a = math.radians([200, 290, 330][i])
        d.line((x, h / 2, x + math.cos(a) * h * 0.3, h / 2 + math.sin(a) * h * 0.3), fill=RED, width=K * 2)
    put("gauges", im, 0.1)
    im, d, w, h = new("hatch", (66, 72, 74, 255))
    d.rectangle((w * 0.02, h * 0.02, w * 0.98, h * 0.98), outline=(22, 24, 26), width=K * 3)
    d.rectangle((w * 0.07, h * 0.07, w * 0.93, h * 0.93), outline=(104, 110, 112), width=K * 2)
    for x in (0.14, 0.86):
        for y in (0.14, 0.86):
            d.ellipse((w * x - 12, h * y - 12, w * x + 12, h * y + 12), fill=(28, 30, 32))
    d.rounded_rectangle((w * 0.4, h * 0.78, w * 0.6, h * 0.86), 10, fill=(24, 26, 28))
    put("hatch", im, 0.2)
    im, d, w, h = new("drain", (112, 114, 112, 255))
    d.rectangle((w * 0.02, h * 0.02, w * 0.98, h * 0.98), outline=(58, 60, 60), width=K * 3)
    for i in range(7):
        d.rounded_rectangle((w * 0.1, h * (0.10 + i * 0.118), w * 0.9, h * (0.17 + i * 0.118)), 8, fill=(6, 7, 8))
    put("drain", im, 0.1)

    # ---- field upgrade dispensers (Zombies perks)
    def icon(name, color, draw):
        im, d, w, h = new(name, (18, 20, 24, 255))
        d.rounded_rectangle((w * 0.04, h * 0.04, w * 0.96, h * 0.96), w // 9, outline=color, width=K * 4)
        draw(d, w, h, color)
        put(name, im, 0)
    icon("perk_armor", (230, 120, 70), lambda d, w, h, c: d.polygon([(w * 0.5, h * 0.18), (w * 0.78, h * 0.28), (w * 0.74, h * 0.6), (w * 0.5, h * 0.84), (w * 0.26, h * 0.6), (w * 0.22, h * 0.28)], fill=c))
    icon("perk_reload", (110, 200, 120), lambda d, w, h, c: (d.arc((w * 0.22, h * 0.22, w * 0.78, h * 0.78), 30, 310, fill=c, width=K * 9), d.polygon([(w * 0.66, h * 0.08), (w * 0.88, h * 0.34), (w * 0.60, h * 0.42)], fill=c)))
    icon("perk_regen", (110, 190, 240), lambda d, w, h, c: (d.rectangle((w * 0.42, h * 0.2, w * 0.58, h * 0.8), fill=c), d.rectangle((w * 0.2, h * 0.42, w * 0.8, h * 0.58), fill=c)))
    icon("perk_speed", (240, 200, 80), lambda d, w, h, c: [d.polygon([(w * (0.18 + k * 0.22), h * 0.24), (w * (0.40 + k * 0.22), h * 0.5), (w * (0.18 + k * 0.22), h * 0.76), (w * (0.30 + k * 0.22), h * 0.76), (w * (0.52 + k * 0.22), h * 0.5), (w * (0.30 + k * 0.22), h * 0.24)], fill=c) for k in range(2)])
    icon("perk_wind", (200, 130, 240), lambda d, w, h, c: [d.arc((w * (0.2 + k * 0.1), h * (0.2 + k * 0.1), w * (0.8 - k * 0.1), h * (0.8 - k * 0.1)), 180 + k * 50, 480 + k * 50, fill=c, width=K * 5) for k in range(3)])
    atlas.save(f"{GAME}/textures/decals.webp", quality=92, method=4, exact=True)
    bg = Image.new("RGBA", atlas.size, (92, 100, 106, 255))
    bg.alpha_composite(atlas)
    bg.convert("RGB").save(os.environ.get("SHEET", "/dev/null"), "JPEG", quality=85) if "SHEET" in os.environ else None
    print("decals painted:", len(ITEMS))


if __name__ == "__main__":
    main()
