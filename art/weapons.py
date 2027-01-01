"""Weapon models. Run: /opt/bpy/bin/python art/weapons.py <id ...> [--look | --draft] [--preview]
Every weapon is its own design for this game; only small hardware (rails, pins, screws, sights) is shared.
--look renders the procedural materials without baking, for fast shape review."""
import os
import sys
import time
sys.path.insert(0, os.path.dirname(__file__))
from gunparts import *
import bakelib as bl

OUT = os.path.join(os.path.dirname(__file__), "..", "game", "assets", "weapons")
GUNS = {}


def gun(**meta):
    def deco(f):
        GUNS[f.__name__] = (f, meta)
        return f
    return deco


def iron_sight(y_rear, z):
    return (0, y_rear - 4, z + 33)


@gun(marks=[("r", -84, 50, 6.5, "VX-5 CORVID"), ("r", -84, 41, 3.4, "HALBERD WORKS   CAL 5.8"), ("l", -32, 52, 6.5, "CORVID"), ("l", 128, 50, 3.4, "SER HW-04117"), ("l", -40, 30, 3.2, "SAFE  SEMI  AUTO")], box=(-95, 140, -30, 100))
def corvid():
    """Assault rifle: monolithic octagonal upper, skeleton stock."""
    z = 74
    cutter, bolt_face, lid = ejection_port(-6, 58, 76, 21)
    upper = bar([(-18, 54), (18, 54), (21, 60), (21, 82), (12, 95), (-12, 95), (-21, 82), (-21, 60)], -96, 138, "gunmetal", bevel=1.6, seg=2)
    upper = cut(upper, cutter, slot_cutter(-46, 62, 7, 8, "void", (-21, 80), 0), box((8, 26, 9), "void", (21, 104, 74), bevel=2, axes="x"), box((8, 26, 9), "void", (-21, 104, 74), bevel=2, axes="x"))
    lower = slab2([(-96, 57), (132, 57), (132, 42), (118, 34), (112, 4), (40, 4), (34, 15), (-14, 15), (-32, 22), (-60, 26), (-96, 40)], 29, "gunmetal", bevel=2.2)
    well = slab2([(38, 52), (116, 52), (121, 30), (116, -26), (110, -32), (46, -32), (40, -26), (36, 10)], 37, "gunmetal", bevel=3.2, seg=3)
    well = cut(well, box((27, 64, 60), "void", (0, 78, -18), bevel=3, axes="z"))
    ribs = [box((39, 4, 34), "gunmetal", (0, 52 + i * 13, 6), (8, 0, 0), bevel=1.2) for i in range(5)]
    guard = handguard(140, 408, z, 46, 54, 13, slots=7)
    inner = [rod(9, 120, 470, "darksteel", z, bevel=0), rod(4, 130, 380, "steel", z + 17, bevel=0)]
    collar = merge([bar(octa(50, 58, 14), 134, 152, "gunmetal", z, bevel=1.5, seg=2)] + [screw(s * 25, 143, z + k) for s in (-1, 1) for k in (-9, 9)])
    gas = merge([bar(octa(25, 30, 7), 396, 424, "darksteel", z + 4, bevel=1.5, seg=2), pin(410, z + 12, 2, 24)])
    tube = merge([rod(15.5, -232, -94, "gunmetal", z, bevel=1)] + [rod(16.8, -108 - i * 9, -103 - i * 9, "darksteel", z, seg=20, bevel=0.5) for i in range(2)])
    so = slab2([(-132, 95), (-132, 52), (-168, 46), (-238, 8), (-262, -32), (-292, -36), (-300, -28), (-302, 90), (-294, 97)], 36, "polymer", bevel=5, seg=3)
    so = cut(so, slab2([(-176, 52), (-240, 16), (-262, -14), (-276, -14), (-276, 50)], 60, "polymer", bevel=0), rod(16, -260, -100, "void", z, bevel=0))
    stock = merge([so, slab2([(-140, 103), (-140, 90), (-270, 90), (-276, 103)], 30, "grip", bevel=4, seg=2),
                   slab2([(-300, 96), (-300, -34), (-314, -30), (-317, 30), (-314, 92)], 37, "rubber", bevel=4, seg=2)]
                  + [box((38.5, 4, 3), "void", (0, -314, -18 + i * 13), bevel=0.6) for i in range(8)]
                  + [pin(-150, 62, 3.4, 37), box((12, 30, 8), "darksteel", (0, -160, 42), (22, 0, 0), bevel=2, seg=2)])
    ctl = [pin(-78, 46, 3, 29), pin(124, 46, 3.4, 30), pin(-4, 24, 2.3, 29), pin(12, 30, 2.3, 29)]
    ctl += [cyl(7, 33, "darksteel", (0, -30, 38), (0, 90, 0), seg=18, bevel=0.8), box((3, 24, 6), "darksteel", (-17.5, -22, 40), (18, 0, 0), bevel=1.2), box((3, 24, 6), "darksteel", (17.5, -22, 40), (18, 0, 0), bevel=1.2)]
    ctl += [box((4, 13, 20), "darksteel", (-16.5, 30, 32), bevel=1.6, seg=2), box((5, 15, 9), "grip", (19, 28, 24), bevel=2, seg=2), box((3, 30, 12), "gunmetal", (15.5, -58, 44), bevel=1.2)]
    ctl += [box((5, 16, 10), "gunmetal", (22.5, -16, 76), (0, 0, 24), bevel=2.5, seg=2)]
    body = merge([upper, bolt_face, lid, lower, well, ribs, guard, inner, collar, gas, tube, stock, ctl, pistol_grip(-16, 20), trigger_group(26, 16),
                  rail(-90, 404, 99), muzzle_brake(470, z), sling_loop(-286, 20, -20, 90, 8), sling_loop(150, 48, 0, 0, 8)])
    bolt = merge([box((5, 10, 7), "darksteel", (-22, 52, 80), bevel=1), cyl(5.2, 20, "grip", (-34, 52, 80), (0, 90, 0), seg=14, bevel=1.4, bseg=2)])
    return dict(body=body, bolt=bolt, mag=curved_mag(78, 18, -128, 60, 25, 34, lean=0.02), irons=irons(-62, 384, 104)), dict(
        muzzle=(0, 526, z), eject=(24, 26, 76), optic=(0, 10, 104), sight=iron_sight(-62, 104), under=(0, 250, 46), grip_r=(0, -18, -22), grip_l=(0, 262, 44), mag=(0, 78, -50), bolt=(-36, 52, 80), side=(-24, 340, 74))


@gun(marks=[("l", -40, 80, 8, "TESSERA"), ("l", -40, 69, 3.4, "MOD B2   CAL 5.8   KESSLER-VANE"), ("r", -190, 84, 8, "TESSERA B2"), ("r", -190, 73, 3.4, "KV-22871")], box=(-340, 190, -20, 110))
def tessera():
    """Bullpup assault rifle: two-tone shell, bridged sight rail, magazine behind the grip."""
    z = 70
    shell_ = slab2([(-340, 98), (-340, 22), (-330, 8), (-240, 0), (-226, 14), (-120, 18), (-104, 32), (-30, 38), (60, 38), (128, 44), (170, 54), (188, 66), (188, 84), (168, 94), (20, 96), (-60, 102), (-300, 108)], 47, "grey", bevel=8, seg=3)
    port, bolt_face, lid = ejection_port(-176, -118, 74, 23.5, 20)
    shell_ = cut(shell_, port, slot_cutter(-60, 96, 9, 8, "void", (-23.5, 76), 0), slot_cutter(20, 150, 6, 9, "void", (23.5, 62), 0), slot_cutter(20, 150, 6, 9, "void", (-23.5, 58), 0),
                 *[box((60, 5, 20), "void", (0, 136 + i * 13, 78), (20, 0, 0), bevel=0) for i in range(3)])
    lower = slab2([(-334, 20), (-326, -2), (-238, -12), (-214, -26), (-142, -26), (-130, 4), (-108, 18), (-36, 24), (64, 24), (120, 34), (160, 46), (160, 56), (-334, 50)], 42, "polymer", bevel=5, seg=2)
    lower = cut(lower, box((27, 64, 70), "void", (0, -178, -20), bevel=3, axes="z"))
    cheek = slab2([(-318, 112), (-318, 100), (-150, 98), (-140, 108)], 34, "grip", bevel=4, seg=2)
    butt = slab2([(-338, 100), (-338, 4), (-354, 2), (-359, 50), (-354, 98)], 45, "rubber", bevel=5, seg=2)
    bridge = cut(slab2([(-120, 94), (-112, 112), (150, 112), (166, 92)], 24, "gunmetal", bevel=3, seg=2), *[slab2([(-84 + i * 62, 90), (-78 + i * 62, 105), (-38 + i * 62, 105), (-32 + i * 62, 90)], 40, "gunmetal", bevel=0) for i in range(4)])
    barrel = merge([rod(9.5, 180, 372, "darksteel", z, bevel=0.5), bar(octa(30, 34, 8), 184, 206, "gunmetal", z, bevel=2, seg=2), fluted(12.5, 206, 300, z, "gunmetal", 8, 2.0)])
    guard = sweep(rounded([(0, 62, 30), (0, 54, -26), (0, 30, -76), (0, -6, -84)], 22, 6), rect(22, 6, 2), "polymer", up=(1, 0, 0))
    ctl = [pin(-300, 30, 3.4, 43), pin(-96, 40, 3, 45), pin(44, 40, 3, 45), pin(150, 62, 3, 45), cyl(6.5, 50, "darksteel", (0, -46, 48), (0, 90, 0), seg=16, bevel=0.8), box((3, 22, 6), "accent", (-26, -38, 50), (12, 0, 0), bevel=1.2),
           box((24, 12, 7), "grip", (0, -132, 2), (-30, 0, 0), bevel=2, seg=2), grooves(-300, -250, 6, 62, 23.5, 36, 10)]
    body = merge([shell_, bolt_face, lid, lower, cheek, butt, bridge, barrel, guard, ctl, pistol_grip(-14, 32, 100, 14), trigger_group(28, 28, 9, 46, 30), rail(-112, 152, 117), muzzle_brake(372, z, 11.5, 50, 1, style="flute"), sling_loop(-322, 30, -22, 90, 8)])
    bolt = merge([box((6, 12, 9), "darksteel", (-25, 78, 76), bevel=1.5), box((18, 9, 14), "grip", (-35, 78, 77), (0, 0, -14), bevel=3, seg=2)])
    return dict(body=body, bolt=bolt, mag=curved_mag(-178, 0, -132, 60, 25, 26, "grey", ribs=4), irons=irons(-88, 134, 122)), dict(
        muzzle=(0, 424, z), eject=(26, -146, 74), optic=(0, 4, 122), sight=iron_sight(-88, 122), under=(0, 104, 34), grip_r=(0, -16, -12), grip_l=(0, 108, 36), mag=(0, -178, -60), bolt=(-36, 78, 76), side=(-26, 150, 70))


@gun(marks=[("l", 20, 60, 7, "SABLE 9"), ("l", 20, 50, 3.2, "9 MM   KESSLER-VANE"), ("r", -70, 46, 6, "SABLE 9")], box=(-110, 130, -30, 100))
def sable():
    """Submachine gun: slim milled receiver, straight magazine, vented shroud, folding wire stock."""
    z = 66
    port, bolt_face, lid = ejection_port(6, 50, 68, 17, 15)
    rec = bar([(-15, 30), (15, 30), (17, 34), (17, 78), (11, 86), (-11, 86), (-17, 78), (-17, 34)], -104, 126, "gunmetal", bevel=1.5, seg=2)
    rec = cut(rec, port, slot_cutter(-30, 88, 6, 8, "void", (-17, 74), 0))
    lower = slab2([(-96, 34), (118, 34), (118, 20), (98, 14), (94, -22), (52, -22), (48, 8), (-20, 8), (-40, 16), (-96, 22)], 26, "polymer", bevel=3, seg=2)
    lower = cut(lower, box((23, 36, 50), "void", (0, 73, -10), bevel=2, axes="z"))
    shroud = cut(rod(19, 126, 268, "gunmetal", z, seg=24, bevel=1.2), rod(15, 110, 290, "void", z, seg=24, bevel=0),
                 *[cyl(5.4, 60, "void", (0, y, z), (0, a, 0), seg=12) for k, y in enumerate(np.linspace(146, 250, 6)) for a in ((0, 90) if k % 2 == 0 else (45, 135))])
    barrel = [rod(8, 110, 292, "darksteel", z, bevel=0.6), turned([(0, 262), (19, 262), (20, 266), (20, 276), (15, 280), (9, 280)], "gunmetal", z)]
    wire = [pipe([(s * 20, -84, 52), (s * 20, -292, 56), (s * 20, -300, -40)], 3.6, "darksteel", seg=8, bend=14, up=(1, 0, 0)) for s in (-1, 1)]
    wire += [pipe([(-20, -299, -36), (20, -299, -36)], 3.6, "darksteel", seg=8), box((46, 11, 22), "rubber", (0, -301, -30), bevel=4, seg=2), box((46, 11, 22), "rubber", (0, -298, 44), bevel=4, seg=2), box((8, 120, 15), "polymer", (-21, -190, 55), bevel=3, seg=2), box((8, 120, 15), "polymer", (21, -190, 55), bevel=3, seg=2)]
    hinge = [box((46, 22, 26), "gunmetal", (0, -100, 54), bevel=3, seg=2), pin(-100, 54, 5, 47)]
    fore = merge([slab2([(122, 50), (122, 30), (136, 22), (214, 22), (232, 34), (232, 50)], 32, "polymer", bevel=5, seg=2), grooves(146, 208, 7, 36, 16, 20, 0)])
    ctl = [pin(-84, 27, 2.6, 27), pin(108, 27, 2.6, 27), cyl(5.5, 32, "darksteel", (0, -34, 24), (0, 90, 0), seg=14, bevel=0.6), box((3, 19, 5), "darksteel", (-16, -28, 25), (18, 0, 0), bevel=1), box((6, 10, 18), "darksteel", (0, 44, -14), (12, 0, 0), bevel=1.5)]
    body = merge([rec, bolt_face, lid, lower, shroud, barrel, wire, hinge, fore, ctl, pistol_grip(-16, 14, 98, 15, 29, 44), trigger_group(22, 10, 8, 42, 30), rail(-98, 120, 90), sling_loop(-92, 34, 24, 90, 7)])
    bolt = merge([box((5, 9, 6), "darksteel", (-18, 78, 74), bevel=1), cyl(5, 17, "darksteel", (-28, 78, 74), (0, 90, 0), seg=14, bevel=1.6, bseg=2)])
    return dict(body=body, bolt=bolt, mag=curved_mag(73, 2, -152, 34, 21, 10, "darksteel", ribs=4), irons=irons(-76, 104, 95)), dict(
        muzzle=(0, 292, z), eject=(20, 28, 68), optic=(0, 0, 95), sight=iron_sight(-76, 95), under=(0, 180, 20), grip_r=(0, -18, -26), grip_l=(0, 182, 26), mag=(0, 73, -70), bolt=(-30, 78, 74), side=(-20, 232, 66))


@gun(marks=[("l", -10, 74, 7, "PIKE-H"), ("l", -10, 64, 3.2, "HELICAL PDW   CAL 4.9"), ("r", -90, 56, 7, "PIKE-H")], box=(-120, 130, -30, 110))
def pike():
    """Personal defence weapon fed by a helical drum slung under the barrel."""
    z = 82
    port, bolt_face, lid = ejection_port(-30, 14, 80, 20, 16)
    rec = slab2([(-118, 98), (-118, 52), (-70, 40), (-20, 36), (70, 36), (96, 44), (134, 46), (150, 60), (150, 92), (138, 100)], 40, "polymer", bevel=6, seg=3)
    rec = cut(rec, port, slot_cutter(-20, 120, 7, 9, "void", (-20, 88), 0))
    helix = merge([rod(26, 60, 262, "darksteel", 24, seg=28, bevel=3)] + [rod(27.4, 78 + i * 21, 84 + i * 21, "gunmetal", 24, seg=28, bevel=1) for i in range(9)] + [turned([(0, 262), (18, 262), (18, 270), (12, 274), (0, 274)], "polymer", 24), box((30, 40, 20), "darksteel", (0, 74, 46), bevel=3, seg=2), box((3, 90, 5), "lens", (-26.6, 170, 24), bevel=0.8)])
    barrel = merge([rod(9, 140, 300, "darksteel", z, bevel=0.6), muzzle_brake(292, z, 12, 44, 2)])
    shroud = cut(bar(octa(36, 34, 9), 148, 268, "gunmetal", z, bevel=1.6, seg=2), rod(12, 130, 290, "void", z, bevel=0), *[slot_cutter(156 + i * 27, 176 + i * 27, 8, 60, "void", (0, z), a) for i in range(4) for a in (0, 90)])
    stock = merge([rod(7, -260, -110, "darksteel", 84, bevel=0.5), rod(7, -260, -110, "darksteel", 58, bevel=0.5), slab2([(-250, 100), (-250, 34), (-268, 24), (-280, 30), (-282, 96), (-270, 104)], 34, "polymer", bevel=5, seg=2), slab2([(-280, 100), (-280, 26), (-292, 28), (-292, 98)], 32, "rubber", bevel=3, seg=2)])
    ctl = [pin(-100, 62, 3, 41), pin(40, 46, 3, 41), cyl(6, 44, "darksteel", (0, -40, 56), (0, 90, 0), seg=14, bevel=0.7), box((3, 20, 6), "accent", (-22.5, -33, 57), (15, 0, 0), bevel=1), grooves(104, 138, 5, 68, 20, 26, 12)]
    body = merge([rec, bolt_face, lid, barrel, shroud, stock, ctl, pistol_grip(-14, 42, 100, 12, 31, 45), trigger_group(26, 38, 9, 46, 32), rail(-104, 142, 103)])
    bolt = merge([box((6, 10, 7), "darksteel", (-21, 108, 88), bevel=1), box((16, 8, 16), "grip", (-30, 108, 88), (0, 0, -12), bevel=3, seg=2)])
    return dict(body=body, bolt=bolt, mag=helix, irons=irons(-84, 126, 108)), dict(
        muzzle=(0, 338, z), eject=(23, -8, 80), optic=(0, 0, 108), sight=iron_sight(-84, 108), under=(0, 200, -4), grip_r=(0, -16, -2), grip_l=(0, 176, 2), mag=(0, 160, 24), bolt=(-32, 108, 88), side=(-20, 240, 82))


@gun(marks=[("l", 60, 66, 8, "BREAKER 12"), ("l", 60, 55, 3.4, "12 GA   HALBERD WORKS"), ("r", -60, 48, 6, "BREAKER 12")], box=(-110, 130, -10, 100))
def breaker():
    """Pump shotgun: forged receiver, vented heat shield, shell carrier on the left."""
    z = 74
    port, bolt_face, _ = ejection_port(0, 72, 74, 19, 20)
    rec = slab2([(-112, 66), (-98, 40), (-40, 30), (96, 30), (118, 36), (118, 92), (-60, 94), (-96, 88)], 38, "gunmetal", bevel=6, seg=3)
    rec = cut(rec, port, box((24, 84, 10), "void", (0, 48, 30), bevel=3, axes="z"))
    barrel = [turned([(0, 110), (13.5, 110), (13, 200), (11.5, 480), (11.5, 496), (9.2, 496), (9.2, 470), (0, 470)], "darksteel", z), rod(12.5, 110, 430, "darksteel", 46, bevel=1), turned([(0, 424), (14.5, 424), (14.5, 440), (11, 448), (0, 448)], "gunmetal", 46),
              bar(octa(32, 58, 10), 396, 410, "gunmetal", 60, bevel=1.5)]
    arc = [(17.5 * math.cos(a), 17.5 * math.sin(a)) for a in np.linspace(-0.25, math.pi + 0.25, 13)]
    shield = cut(bar(arc + [(x * 0.88, zz * 0.88) for x, zz in arc[::-1]], 128, 388, "gunmetal", z, bevel=0), *[cyl(4.6, 60, "void", (0, y, z + 6), (0, a, 0), seg=10) for y in np.linspace(146, 370, 10) for a in (0, 58, -58)])
    carrier = merge([box((5, 96, 46), "polymer", (-21.5, 40, 62), bevel=2, seg=2)] + [shell(4 + i * 24, 62, -33) for i in range(4)] + [box((2, 96, 8), "polymer", (-38, 40, 62), bevel=0.8)] + [box((18, 2.5, 8), "polymer", (-30, -8 + i * 24, 62), bevel=0.6) for i in range(5)])
    stock = merge([slab2([(-104, 84), (-104, 44), (-150, 40), (-236, 22), (-300, 8), (-306, 84), (-292, 92), (-150, 88)], 36, "polymer", bevel=8, seg=3), slab2([(-302, 90), (-298, 4), (-318, 2), (-324, 46), (-318, 90)], 38, "rubber", bevel=5, seg=2), sling_loop(-270, 8, 0, 0, 8)]
                  + [box((39, 4, 3), "void", (0, -320, 14 + i * 13), bevel=0.6) for i in range(6)])
    sights = [box((6, 10, 14), "gunmetal", (0, 482, 90), bevel=1.2), cyl(1.6, 12, "accent", (0, 482, 98), (90, 0, 0), seg=10, bevel=0.5)]
    body = merge([rec, bolt_face, barrel, shield, carrier, stock, sights, pistol_grip(-26, 40, 104, 20, 31, 46), trigger_group(20, 32, 10, 44, 32), rail(-60, 110, 96), pin(-50, 48, 3, 39), pin(100, 50, 3, 39), box((5, 12, 7), "accent", (0, -72, 90), bevel=1.5)])
    pump = merge([slab2([(190, 62), (190, 30), (204, 22), (330, 22), (344, 32), (344, 62)], 44, "polymer", bevel=8, seg=3), *[box((45.5, 5, 30), "grip", (0, 214 + i * 15, 42), bevel=2) for i in range(8)], box((4, 90, 5), "darksteel", (17, 150, 46), bevel=1), box((4, 90, 5), "darksteel", (-17, 150, 46), bevel=1)])
    return dict(body=body, bolt=pump, mag=shell(0, 0, 0).at((0, 40, 16), (90, 0, 0)), irons=merge([irons(-44, 96, 101)])), dict(
        muzzle=(0, 496, z), eject=(22, 36, 74), optic=(0, 20, 101), sight=iron_sight(-44, 101), under=(0, 270, 20), grip_r=(0, -28, 0), grip_l=(0, 268, 32), mag=(0, 40, 16), bolt=(0, 268, 32), side=(-20, 386, 60))


@gun(marks=[("l", 60, 62, 8, "MERIDIAN"), ("l", 60, 51, 3.4, "LR-90   CAL 8.6   AURELIAN ARMS"), ("r", -110, 50, 7, "MERIDIAN LR-90")], box=(-130, 260, -10, 110))
def meridian():
    """Bolt-action sniper rifle: aluminium chassis, heavy fluted barrel, folded bipod."""
    z = 76
    act = bar([(-15, 60), (15, 60), (18, 66), (18, 84), (10, 94), (-10, 94), (-18, 84), (-18, 66)], -120, 150, "darksteel", bevel=1.5, seg=2)
    act = cut(act, box((20, 92, 22), "void", (16, 30, 80), bevel=4, axes="x", seg=2), slot_cutter(-112, -10, 11, 22, "void", (14, 84), -35))
    boltbody = merge([rod(9, -100, 74, "steel", z + 4, seg=20, bevel=1), *[rod(9.6, -40 + i * 26, -36 + i * 26, "steel", z + 4, seg=20, bevel=0.5) for i in range(4)], turned([(0, -128), (9, -128), (12, -122), (12, -104), (9, -98), (0, -98)], "darksteel", z + 4), sweep(rounded([(10, -84, 78), (30, -86, 66), (50, -92, 40)], 12, 4), circle(4.4, 10), "steel"), cyl(9.5, 26, "grip", (54, -93, 33), (0, 28, 0), seg=16, bevel=4, bseg=3)])
    chassis = slab2([(-126, 62), (-126, 34), (-60, 26), (-30, 20), (40, 22), (60, 4), (132, 4), (140, 22), (200, 30), (430, 38), (452, 52), (452, 66), (160, 66)], 40, "fde", bevel=4, seg=2)
    chassis = cut(chassis, box((27, 64, 60), "void", (0, 96, 0), bevel=3, axes="z"), *[slot_cutter(226 + i * 44, 256 + i * 44, 11, 60, "fde", (0, 52), 0) for i in range(5)], bar(octa(30, 30, 8), 150, 470, "void", 76))
    barrel = merge([fluted(15, 150, 470, z, "gunmetal", 8, 2.6), rod(12.5, 460, 720, "gunmetal", z, bevel=1), muzzle_brake(716, z, 18, 82, 3)])
    stock = merge([cut(slab2([(-130, 74), (-130, 36), (-170, 30), (-250, -8), (-330, -18), (-344, -8), (-344, 76), (-330, 84), (-160, 80)], 36, "fde", bevel=5, seg=2), slab2([(-180, 62), (-186, 40), (-256, 8), (-316, 2), (-316, 62)], 60, "fde", bevel=0)),
                   slab2([(-180, 112), (-180, 98), (-306, 98), (-306, 112)], 34, "grip", bevel=5, seg=2), *[rod(5, 0, 24, "steel").at((0, y, 76), (90, 0, 0)) for y in (-208, -278)],
                   slab2([(-344, 84), (-344, -18), (-368, -14), (-372, 40), (-366, 84)], 40, "rubber", bevel=5, seg=2), rod(3.4, -344, -310, "steel", 20, 8), box((10, 20, 26), "gunmetal", (0, -292, -24), bevel=3, seg=2)])
    bipod = merge([box((52, 24, 18), "gunmetal", (0, 424, 34), bevel=3, seg=2)] + [merge([rod(6.2, 250, 424, "gunmetal", 26, s * 20, bevel=1, seg=14), rod(4.6, 210, 260, "steel", 26, s * 20, bevel=1, seg=12), rod(8.5, 196, 214, "rubber", 26, s * 20, bevel=3, seg=14), box((9, 14, 9), "darksteel", (s * 20, 300, 26), bevel=2)]) for s in (-1, 1)])
    ctl = [pin(-110, 48, 3.4, 41), pin(20, 40, 3, 41), pin(186, 48, 3.4, 41), box((5, 20, 7), "darksteel", (-20, -106, 78), (15, 0, 0), bevel=1.5), box((18, 10, 14), "darksteel", (0, 52, 2), bevel=2)]
    body = merge([act, chassis, barrel, stock, bipod, ctl, pistol_grip(-22, 28, 106, 10, 32, 47, "fde"), trigger_group(20, 22, 9, 42, 30), rail(-112, 210, 98)])
    return dict(body=body, bolt=boltbody, mag=curved_mag(96, 8, -62, 60, 25, 3, "polymer", ribs=3, window=False), irons=irons(-90, 190, 103)), dict(
        muzzle=(0, 798, z), eject=(22, 30, 80), optic=(0, 30, 103), sight=iron_sight(-90, 103), under=(0, 330, 40), grip_r=(0, -24, -16), grip_l=(0, 262, 34), mag=(0, 96, -24), bolt=(56, -93, 33), side=(-22, 440, 60))


@gun(marks=[("l", 30, 64, 7, "KESTREL DM-7"), ("l", 30, 54, 3.4, "CAL 7.6   AURELIAN ARMS"), ("r", -80, 52, 6, "KESTREL")], box=(-130, 160, -10, 110))
def kestrel():
    """Semi-automatic marksman rifle: machined receiver in oiled walnut furniture."""
    z = 78
    port, bolt_face, _ = ejection_port(-10, 66, 80, 18, 18)
    rec = bar([(-16, 48), (16, 48), (18, 52), (18, 84), (11, 94), (-11, 94), (-18, 84), (-18, 52)], -118, 152, "gunmetal", bevel=1.6, seg=2)
    rec = cut(rec, port, slot_cutter(-20, 100, 7, 8, "void", (18, 88), 0))
    lower = cut(slab2([(-112, 52), (-112, 34), (-40, 22), (38, 20), (44, -4), (118, -4), (122, 30), (146, 38), (146, 52)], 32, "gunmetal", bevel=3, seg=2), box((26, 64, 50), "void", (0, 82, -6), bevel=3, axes="z"))
    fore = slab2([(150, 92), (150, 46), (176, 38), (384, 46), (400, 54), (400, 88), (384, 94)], 46, "wood", bevel=10, seg=3)
    fore = cut(fore, *[slot_cutter(192 + i * 46, 226 + i * 46, 9, 9, "wood", (s * 23, 76), 0) for i in range(4) for s in (-1, 1)], rod(12, 140, 420, "void", z, bevel=0))
    barrel = [rod(10, 150, 596, "darksteel", z, bevel=0.6), rod(6, 396, 470, "darksteel", z + 20, bevel=0.6), bar(octa(26, 44, 7), 462, 486, "darksteel", z + 9, bevel=1.5, seg=2), box((5, 14, 20), "darksteel", (0, 474, z + 40), bevel=1.4, taper=(0.7, 0.7))]
    stock = merge([slab2([(-112, 82), (-112, 40), (-160, 28), (-250, 2), (-330, -18), (-338, -12), (-346, 74), (-334, 82), (-170, 86)], 40, "wood", bevel=10, seg=3), slab2([(-176, 100), (-184, 82), (-300, 80), (-310, 96)], 36, "wood", bevel=8, seg=3), slab2([(-340, 82), (-334, -20), (-352, -18), (-362, 76)], 40, "rubber", bevel=5, seg=2), pin(-240, 62, 4, 41)])
    ctl = [pin(-98, 42, 3, 33), pin(134, 42, 3, 33), cyl(6.5, 37, "darksteel", (0, -44, 36), (0, 90, 0), seg=14, bevel=0.7), box((3, 22, 6), "darksteel", (-19, -38, 38), (16, 0, 0), bevel=1), box((16, 9, 20), "darksteel", (0, 40, 2), (10, 0, 0), bevel=2)]
    body = merge([rec, bolt_face, lower, fore, barrel, stock, ctl, pistol_grip(-18, 28, 100, 20, 31, 46, "wood", "wood"), trigger_group(22, 22, 9, 42, 31), rail(-110, 146, 98), muzzle_brake(594, z, 11, 50, 1, style="flute"), sling_loop(-300, -8, 0, 0, 8), sling_loop(380, 44, 0, 0, 8)])
    bolt = merge([box((6, 11, 8), "darksteel", (19, 70, 88), bevel=1), sweep(rounded([(20, 70, 88), (34, 70, 90), (42, 66, 98)], 6, 3), circle(4, 10), "steel")])
    return dict(body=body, bolt=bolt, mag=curved_mag(82, 2, -104, 60, 25, 16, "darksteel", ribs=4, window=False), irons=irons(-86, 128, 103)), dict(
        muzzle=(0, 644, z), eject=(21, 28, 80), optic=(0, 14, 103), sight=iron_sight(-86, 103), under=(0, 300, 40), grip_r=(0, -20, -14), grip_l=(0, 286, 40), mag=(0, 82, -40), bolt=(40, 68, 94), side=(-24, 380, 74))


@gun(marks=[("l", 110, 62, 9, "BULWARK HG-60"), ("l", 110, 50, 3.6, "CAL 7.6 LINKED   HALBERD WORKS"), ("r", -90, 56, 8, "BULWARK")], box=(-140, 210, -10, 120))
def bulwark():
    """Belt-fed machine gun: ribbed top cover, exposed belt, shrouded barrel, carrying handle."""
    z = 74
    rec = slab2([(-136, 88), (-136, 44), (-110, 34), (170, 34), (196, 44), (196, 88)], 48, "gunmetal", bevel=3, seg=2)
    port, bolt_face, _ = ejection_port(24, 92, 62, 24, 18)
    rec = cut(rec, port, slot_cutter(-60, 130, 8, 9, "void", (24, 80), 0), box((90, 40, 20), "void", (-20, 58, 88), bevel=0))
    cover = merge([slab2([(-116, 88), (-112, 108), (20, 116), (118, 116), (132, 104), (136, 88)], 44, "gunmetal", bevel=4, seg=2), *[box((46, 5, 8), "gunmetal", (0, -92 + i * 16, 104 + min(i, 6)), bevel=1.6) for i in range(7)], box((30, 14, 8), "darksteel", (0, -116, 100), bevel=2, seg=2), pin(128, 96, 4, 50)])
    links = []
    for i in range(13):
        t = i / 12
        x, zz = -18 - 52 * t ** 0.9, 92 - 78 * t ** 2.1
        ang = math.degrees(math.atan2(-78 * 2.1 * t ** 1.1, -52)) + 180
        links.append(merge([rod(5.4, 34, 74, "brass", 0, seg=10, bevel=0.8), turned([(0, 74), (4.4, 74), (3.9, 82), (0, 94)], "copper", 0, seg=10), box((11, 9, 3), "darksteel", (0, 50, 5), bevel=0.8)]).at((x, 4, zz), (0, -ang, 0)))
    bag = merge([slab2([(6, 24), (6, -70), (16, -82), (108, -82), (118, -70), (118, 24)], 70, "olive", bevel=9, seg=3).at((-38, 0, -8)), box((74, 118, 12), "polymer", (-38, 62, 16), bevel=3, seg=2), box((3, 26, 46), "darksteel", (-74.5, 62, -24), bevel=1), box((5, 16, 12), "darksteel", (-76, 62, -4), bevel=1.5), *[box((72, 120, 4), "polymer", (-38, 62, -26 - i * 28), bevel=1.5) for i in range(2)]])
    shroud = cut(bar(octa(50, 54, 14), 190, 420, "gunmetal", z, bevel=2, seg=2), rod(18, 180, 440, "void", z, bevel=0), *[slot_cutter(204 + i * 42, 236 + i * 42, 12, 90, "void", (0, z), a) for i in range(5) for a in (0, 45, -45)])
    barrel = merge([rod(13, 190, 600, "darksteel", z, bevel=1), muzzle_brake(596, z, 16, 66, 3), rod(7, 200, 470, "darksteel", 46, bevel=1), bar(octa(36, 52, 9), 462, 484, "darksteel", 62, bevel=2, seg=2)])
    handle = merge([pipe([(0, 196, 98), (0, 184, 134), (0, 320, 142), (0, 332, 104)], 5, "darksteel", seg=10, bend=16, up=(1, 0, 0)), cyl(10.5, 104, "grip", (0, 252, 138), (-87, 0, 0), seg=16, bevel=3, bseg=2)])
    bipod = merge([box((44, 22, 22), "gunmetal", (0, 474, 36), bevel=3, seg=2)] + [merge([rod(5.6, 280, 470, "gunmetal", 30, s * 17, bevel=1, seg=12), rod(8, 262, 284, "rubber", 30, s * 17, bevel=3, seg=12)]) for s in (-1, 1)])
    stock = merge([cut(slab2([(-132, 90), (-132, 46), (-180, 40), (-260, 2), (-320, -14), (-330, 86), (-316, 96)], 42, "polymer", bevel=7, seg=3), slab2([(-188, 74), (-200, 50), (-262, 22), (-300, 14), (-300, 72)], 60, "polymer", bevel=0)), slab2([(-326, 96), (-320, -18), (-344, -14), (-350, 92)], 44, "rubber", bevel=6, seg=2)])
    fore = merge([slab2([(198, 50), (198, 34), (216, 22), (350, 22), (370, 36), (370, 50)], 52, "polymer", bevel=7, seg=2), grooves(220, 346, 10, 36, 26, 16)])
    ctl = [pin(-120, 60, 4, 49), pin(150, 46, 4, 49), cyl(7, 54, "darksteel", (0, -44, 46), (0, 90, 0), seg=14, bevel=0.7)]
    body = merge([rec, bolt_face, cover, links, shroud, barrel, handle, bipod, stock, fore, ctl, pistol_grip(-26, 38, 104, 16, 32, 47), trigger_group(18, 34, 10, 42, 31), rail(-60, 116, 119)])
    bolt = merge([box((7, 14, 9), "darksteel", (26, 96, 80), bevel=1.4), cyl(6, 24, "grip", (40, 96, 80), (0, 90, 0), seg=14, bevel=2, bseg=2)])
    return dict(body=body, bolt=bolt, mag=bag, irons=irons(-44, 104, 124)), dict(
        muzzle=(0, 658, z), eject=(27, 58, 62), optic=(0, 20, 124), sight=iron_sight(-44, 124), under=(0, 300, 20), grip_r=(0, -28, -6), grip_l=(0, 296, 28), mag=(-38, 62, -30), bolt=(42, 96, 80), side=(-26, 400, 74))


@gun(size=1024, marks=[("l", 128, 50, 6, "WARDEN P11"), ("l", 128, 42, 2.8, "9 MM   HALBERD WORKS"), ("r", 0, 50, 6, "WARDEN")], box=(-50, 160, -10, 80))
def warden():
    """Service pistol: sculpted slide, polymer frame, threaded barrel."""
    z = 46
    slide = bar([(-13, 32), (13, 32), (14, 34), (14, 52), (10, 60), (-10, 60), (-14, 52), (-14, 34)], -46, 146, "gunmetal", bevel=1.2, seg=2)
    slide = cut(slide, box((20, 46, 16), "void", (8, 62, 56), bevel=2, axes="y"), slab2([(100, 62), (108, 54), (150, 52), (150, 70)], 9, "void", bevel=0).at((14, 0, 0)), slab2([(100, 62), (108, 54), (150, 52), (150, 70)], 9, "void", bevel=0).at((-14, 0, 0)))
    slide = merge([slide, grooves(-38, -12, 7, 44, 14, 18, 8), grooves(112, 132, 5, 42, 14, 12, 8), box((9, 12, 8), "gunmetal", (0, -32, 63), bevel=1.2), box((2.6, 13, 5), "void", (0, -32, 66), bevel=0), box((4, 7, 7), "gunmetal", (0, 138, 63), bevel=1), cyl(1.3, 4, "accent", (0, 134, 64), (90, 0, 0), seg=8),
                   box((5, 4, 4), "accent", (-4.6, -38.2, 64), bevel=0.5), box((5, 4, 4), "accent", (4.6, -38.2, 64), bevel=0.5), box((9, 20, 7), "steel", (5, 62, 53), bevel=1.4), rod(9, 140, 149, "darksteel", z, bevel=1, seg=18)])
    frame = slab2([(-50, 34), (-56, 24), (-40, 14), (36, 12), (40, 8), (146, 14), (146, 34)], 25, "polymer", bevel=3, seg=2)
    grip = slab2([(-46, 22), (-56, -10), (-72, -84), (-66, -92), (-20, -92), (-14, -60), (-2, -20), (8, 12)], 29, "polymer", bevel=7, seg=3)
    pan = slab2([(-46, 4), (-62, -74), (-28, -78), (-18, -40), (-8, 0)], 31, "grip", bevel=2, seg=2)
    bar_ = merge([rod(6.5, 60, 172, "darksteel", z, bevel=0.6), *[rod(7.1, 156 + i * 3.4, 157.8 + i * 3.4, "darksteel", z, bevel=0.2, seg=16) for i in range(4)], rail(82, 142, 10, "polymer").at((0, 224, 20), (180, 0, 0))])
    ctl = [pin(-4, 20, 2, 26), pin(30, 20, 2, 26), box((3, 26, 5), "darksteel", (-13.5, 6, 30), bevel=1), box((3, 14, 8), "darksteel", (-13.5, 60, 25), bevel=1.4), box((4, 9, 9), "darksteel", (-15, -2, -2), bevel=1.6), slab2([(-50, 48), (-58, 58), (-64, 54), (-52, 36)], 8, "darksteel", bevel=1.2)]
    body = merge([frame, grip, pan, bar_, ctl, trigger_group(24, 16, 8, 58, 30, "polymer")])
    mag = merge([box((21, 30, 104), "darksteel", (0, -34, -40), (-15, 0, 0), bevel=2, seg=2), box((29, 52, 9), "polymer", (0, -46, -96), (0, 0, 0), bevel=3, seg=2), cyl(4.4, 24, "brass", (0, -26, 4), (-90, 0, 0), seg=12, bevel=1.5)])
    return dict(body=body, bolt=slide, mag=mag), dict(
        muzzle=(0, 172, z), eject=(14, 62, 58), optic=(0, -10, 60), sight=(0, -36, 66.5), under=(0, 110, 8), grip_r=(0, -40, -34), grip_l=(0, -34, -50), mag=(0, -44, -60), bolt=(0, -26, 48), side=(0, 112, 6))


@gun(size=1024, marks=[("l", 190, 62, 7, "MAGNATE"), ("l", 190, 53, 3, "CAL 11   AURELIAN ARMS"), ("r", 96, 62, 7, "MAGNATE")], box=(-60, 220, -20, 90))
def magnate():
    """Heavy revolver: slab-sided vented barrel, fluted cylinder, walnut grip."""
    z = 52
    frame = cut(slab2([(-52, 62), (-60, 44), (-44, 24), (-30, 14), (78, 14), (88, 22), (88, 70), (-30, 72)], 27, "gunmetal", bevel=3.5, seg=2), box((60, 54, 42), "void", (0, 44, 44), bevel=2, axes="x"))
    barrel = cut(slab2([(84, 70), (84, 26), (214, 30), (222, 36), (222, 70)], 24, "gunmetal", bevel=4, seg=2), *[slab2([(98 + i * 28, 66), (102 + i * 28, 62), (118 + i * 28, 62), (114 + i * 28, 66)], 50, "void", bevel=0) for i in range(4)], rod(5.6, 190, 240, "void", z + 2, bevel=0), box((40, 100, 3), "void", (26, 150, 44), bevel=0), box((40, 100, 3), "void", (-26, 150, 44), bevel=0))
    barrel = merge([barrel, rod(9, 214, 226, "darksteel", z + 2, bevel=1), box((5, 20, 12), "gunmetal", (0, 206, 75), bevel=1.2, taper=(0.8, 0.5)), cyl(1.3, 5, "accent", (0, 200, 78), (90, 0, 0), seg=8), box((14, 12, 8), "gunmetal", (0, -24, 75), bevel=1.2), box((3, 14, 5), "void", (0, -24, 78), bevel=0)])
    cylr = cut(rod(21, 20, 68, "darksteel", 44, seg=36, bevel=1.6), *[slot_cutter(38, 84, 9, 10, "darksteel", (math.cos(t) * 23, 44 + math.sin(t) * 23), -math.degrees(t)) for t in (np.arange(6) + 0.5) * math.pi / 3], *[rod(5.6, 62, 80, "void", 44 + math.sin(t) * 13, math.cos(t) * 13, seg=12, bevel=0) for t in np.arange(6) * math.pi / 3])
    cylr = merge([cylr] + [merge([rod(5.3, 16, 21, "brass", 44 + math.sin(t) * 13, math.cos(t) * 13, seg=12, bevel=0.6), rod(4.6, 58, 66, "copper", 44 + math.sin(t) * 13, math.cos(t) * 13, seg=12, r2=2.6, bevel=0)]) for t in np.arange(6) * math.pi / 3] + [rod(4, 12, 110, "steel", 44, bevel=1, seg=12)])
    grip = slab2([(-46, 40), (-60, 18), (-74, -40), (-92, -84), (-84, -96), (-46, -92), (-34, -56), (-24, -8), (-12, 20)], 33, "wood", bevel=11, seg=4)
    ham = slab2([(-46, 52), (-44, 74), (-60, 86), (-70, 82), (-58, 70), (-58, 48)], 8, "darksteel", bevel=1.5)
    body = merge([frame, barrel, grip, ham, trigger_group(16, 20, 9, 36, 34), pin(0, 30, 2.4, 28), pin(76, 24, 2.4, 28), screw(-17, -58, -30, 4), screw(17, -58, -30, 4), box((4, 12, 10), "darksteel", (-15, -18, 50), bevel=1.5)])
    return dict(body=body, mag=cylr), dict(
        muzzle=(0, 228, z + 2), eject=(0, 30, 44), optic=(0, 30, 72), sight=(0, -28, 79.5), under=(0, 150, 26), grip_r=(0, -58, -30), grip_l=(0, -50, -48), mag=(0, 44, 44), bolt=(0, -62, 78), side=(0, 150, 24))


@gun(marks=[("l", 120, 92, 14, "ANVIL RL-7"), ("l", 120, 72, 5, "REUSABLE LAUNCHER   KEEP BACKBLAST CLEAR"), ("r", -120, 92, 14, "ANVIL RL-7")], box=(-240, 260, -10, 140))
def anvil():
    """Shoulder-fired launcher: ribbed tube, flared vent, folding sight unit."""
    z = 82
    tube = merge([cut(rod(44, -330, 360, "olive", z, seg=32, bevel=2), rod(39, -345, 372, "void", z, seg=28, bevel=0)), *[rod(47, y, y + 12, "gunmetal", z, seg=32, bevel=2) for y in (-300, -150, 40, 190, 330)], turned([(44, -330), (40, -340), (54, -410), (62, -410), (60, -400), (44, -330)], "gunmetal", z, seg=32),
                  *[box((98, 30, 12), "gunmetal", (0, y, z - 30), bevel=3, seg=2) for y in (-20, 120)]])
    pad = slab2([(-230, 46), (-226, 18), (-190, 2), (-130, 2), (-100, 18), (-96, 46)], 56, "rubber", bevel=10, seg=3)
    spine = slab2([(-40, 48), (-40, 30), (-10, 22), (150, 22), (172, 34), (172, 48)], 34, "polymer", bevel=5, seg=2)
    sight = merge([box((26, 120, 20), "gunmetal", (-56, 60, z + 18), bevel=4, seg=2), box((34, 74, 50), "polymer", (-62, 70, z + 52), bevel=7, seg=3), cyl(15, 20, "gunmetal", (-62, 112, z + 54), (-90, 0, 0), seg=20, bevel=2), cyl(12, 2, "lens", (-62, 122, z + 54), (-90, 0, 0), seg=20), cyl(13, 24, "rubber", (-62, 26, z + 54), (90, 0, 0), seg=20, bevel=2), cyl(10, 2, "lens", (-62, 14, z + 54), (90, 0, 0), seg=20)])
    fore = slab2([(150, 30), (146, -40), (154, -62), (186, -62), (192, -40), (186, 30)], 34, "polymer", bevel=9, seg=3)
    ctl = [box((40, 34, 12), "darksteel", (0, -230, z + 46), bevel=3, seg=2), pipe([(0, -60, z + 44), (0, -50, z + 74), (0, 20, z + 74), (0, 30, z + 44)], 5, "darksteel", bend=12, up=(1, 0, 0)), box((4, 20, 8), "accent", (-19, -20, 36), bevel=1.5)]
    body = merge([tube, pad, spine, sight, fore, ctl, pistol_grip(-16, 28, 102, 12, 32, 47), trigger_group(24, 26, 10, 46, 32)])
    rocket = merge([turned([(0, 290), (30, 290), (36, 300), (36, 372), (30, 400), (14, 440), (6, 448), (0, 448)], "olive", z, seg=24), rod(37, 306, 314, "accent", z, seg=24, bevel=1), rod(37, 356, 361, "accent", z, seg=24, bevel=1), rod(7, 440, 456, "steel", z, bevel=2)])
    return dict(body=body, mag=rocket), dict(
        muzzle=(0, 380, z), eject=(0, -410, z), optic=(-62, 20, z + 90), sight=(-62, 14, z + 54), under=(0, 170, -20), grip_r=(0, -18, -18), grip_l=(0, 170, -16), mag=(0, 340, z), bolt=(0, -230, z + 50), side=(44, 200, z))


@gun(marks=[("l", 60, 66, 8, "HX-0 NULL ARC"), ("l", 60, 55, 3.6, "HALCYON DIRECTORATE   SUBLEVEL 9   DO NOT OPERATE"), ("r", -80, 52, 6, "PROTOTYPE 0")], box=(-120, 160, -10, 110))
def nullarc():
    """Zombies wonder weapon: coil-wound arc emitter with exposed plasma cells."""
    z = 78
    rec = slab2([(-124, 92), (-130, 50), (-60, 34), (96, 30), (140, 44), (156, 60), (150, 100), (110, 108), (-70, 104)], 50, "grey", bevel=7, seg=3)
    rec = cut(rec, slab2([(-20, 92), (-20, 64), (88, 60), (92, 92)], 120, "void", bevel=0))
    cells = merge([cyl(11, 96, "copper", (0, 36, 64), (-90, 0, 0), seg=20, bevel=2)] + [cyl(18, 5, "steel", (0, -14 + i * 24, 78), (-90, 0, 0), seg=24, bevel=1.4) for i in range(5)])
    coil = merge([rod(15, 150, 420, "darksteel", z, seg=20, bevel=1)] + [sweep([(math.cos(a) * 21, 176 + a * 5.1, z + math.sin(a) * 21) for a in np.linspace(0, 2 * math.pi * 6.5, 92)], circle(3.3, 6), "copper", up=(0, 1, 0))] + [rod(25, y, y + 12, "gunmetal", z, seg=28, bevel=2.4) for y in (156, 392)])
    prongs = [sweep(rounded([(math.cos(a) * 20, 400, z + math.sin(a) * 20), (math.cos(a) * 30, 440, z + math.sin(a) * 30), (math.cos(a) * 26, 496, z + math.sin(a) * 26), (math.cos(a) * 12, 524, z + math.sin(a) * 12)], 20, 4), rect(9, 6, 1.5), "steel", up=(math.cos(a), 0, math.sin(a))) for a in (np.arange(3) * 2 * math.pi / 3 + math.pi / 2)]
    hoses = [pipe([(s * 20, -60, 98), (s * 34, -20, 118), (s * 30, 90, 116), (s * 16, 160, 98)], 4.6, "rubber", seg=8, bend=30, up=(1, 0, 0)) for s in (-1, 1)]
    stock = merge([cut(slab2([(-120, 88), (-124, 52), (-180, 40), (-290, 10), (-310, 20), (-312, 84), (-296, 92)], 38, "polymer", bevel=6, seg=2), slab2([(-170, 74), (-180, 56), (-280, 30), (-286, 74)], 60, "polymer", bevel=0)), slab2([(-308, 94), (-306, 8), (-326, 10), (-330, 90)], 40, "rubber", bevel=5, seg=2)])
    gauge = merge([cyl(15, 12, "gunmetal", (-14, -50, 108), (20, -30, 0), seg=20, bevel=2), cyl(12, 1.5, "lens", (-17, -52, 114), (20, -30, 0), seg=20)])
    fore = slab2([(160, 56), (160, 34), (180, 24), (300, 24), (318, 38), (318, 56)], 40, "grip", bevel=7, seg=2)
    ctl = [pin(-100, 60, 4, 51), pin(110, 46, 4, 51), *[screw(s * 25, y, zz) for s in (-1, 1) for y, zz in ((-60, 52), (-60, 92), (118, 58), (132, 88))], box((5, 30, 14), "accent", (-25, -92, 74), bevel=2)]
    glow = merge([cyl(15, 20, "lens", (0, -2 + i * 24, 78), (-90, 0, 0), seg=20, bevel=1) for i in range(4)] + [rod(7, 420, 450, "lens", z, seg=16, bevel=3)])
    body = merge([rec, cells, coil, prongs, hoses, stock, gauge, fore, ctl, pistol_grip(-18, 34, 104, 14, 32, 47), trigger_group(24, 30, 10, 44, 31)])
    mag = merge([cyl(17, 74, "steel", (0, 74, 14), seg=20, bevel=3, bseg=2), cyl(18.5, 10, "gunmetal", (0, 74, -20), seg=20, bevel=2), cyl(17.6, 26, "accent", (0, 74, 10), seg=20, bevel=1)])
    return dict(body=body, mag=mag, glow=glow), dict(
        muzzle=(0, 520, z), eject=(0, 40, 78), optic=(0, 0, 108), sight=(0, -50, 128), under=(0, 240, 20), grip_r=(0, -20, -12), grip_l=(0, 240, 30), mag=(0, 74, -10), bolt=(-14, -50, 108), side=(-20, 300, 78))


def objects(name):
    reset()
    parts, sockets = GUNS[name][0]()
    return [to_object(g.at(scale=0.001), k) for k, g in parts.items()], sockets


def marks_of(meta):
    return (bl.text_image(meta["marks"], meta["box"]), [v * 0.001 for v in meta["box"]]) if meta.get("marks") else None


def build(name, draft=False):
    meta, t0 = GUNS[name][1], time.time()
    obs, sockets = objects(name)
    bl.unwrap(obs, margin=0.0022)
    tris = sum(len(p.vertices) - 2 for o in obs for p in o.data.polygons)
    os.makedirs(OUT, exist_ok=True)
    out = os.path.join(OUT, name)
    bl.bake_set(obs, out, meta.get("size", 2048) // (2 if draft else 1), 512, decal=marks_of(meta))
    den, fill = bl.stretch_report(obs[0])
    finish(out, obs, sockets, "weapon")
    print(f"{name}: {tris} tris, texel density 5/50/95% {den}, uv fill {fill}, {time.time() - t0:.0f}s", flush=True)
    return obs, out


def finish(out, obs, sockets, mat):
    """Collapse to one game material, add socket empties and export."""
    extra = []
    for k, p in sockets.items():
        e = bpy.data.objects.new("s_" + k, None)
        e.location = [c * 0.001 for c in p]
        bpy.context.scene.collection.objects.link(e)
        extra.append(e)
    for o in obs:
        o.data.materials.clear()
        o.data.materials.append(blender_mat("glow" if o.name.startswith("glow") else "lens" if o.name.endswith("_lens") else mat))
        o.data.color_attributes.remove(o.data.color_attributes[0])
    export_glb(out + ".glb", obs + extra, vertex_color="NONE")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    P = os.environ.get("PREVIEW_DIR", "/tmp")
    for n in args or GUNS:
        if "--look" in sys.argv:
            obs, _ = objects(n)
            L = max(o.dimensions[1] for o in obs)
            tris = sum(len(p.vertices) - 2 for o in obs for p in o.data.polygons)
            bl.look(obs, f"{P}/look_{n}.jpg", marks_of(GUNS[n][1]), cam=(-1.25 * L, -0.45 * L, 0.5 * L), look=(0, 0.14 * L, 0.02), fov=42, res=(900, 440), samples=10)
            print(n, tris, "tris", flush=True)
            continue
        obs, out = build(n, "--draft" in sys.argv)
        if "--preview" in sys.argv:
            bl.preview(obs, f"{P}/{n}_l.jpg", tex=out, cam=(-0.80, -0.55, 0.38), look=(0, 0.06, 0.03), fov=40)
