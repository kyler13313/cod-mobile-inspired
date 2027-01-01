"""Interface icons, drawn on a 48 grid. Run: python3 art/icons.py -> game/ui/icons/*.svg"""
import math
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "game", "ui", "icons")
L = lambda d, w=3.2: f'<path d="{d}" stroke-width="{w}"/>'
F = lambda d: f'<path d="{d}" fill="#fff" stroke="none"/>'
C = lambda x, y, r, w=3.2: f'<circle cx="{x}" cy="{y}" r="{r}" stroke-width="{w}"/>'
D = lambda x, y, r: f'<circle cx="{x}" cy="{y}" r="{r}" fill="#fff" stroke="none"/>'
limb = lambda d, w=5.4: f'<path d="{d}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'


def star(cx, cy, k, pts=((0, -17), (2.4, -3.4), (10.4, 0), (2.4, 3.4), (0, 12), (-2.4, 3.4), (-10.4, 0), (-2.4, -3.4))):
    return F("M" + " L".join(f"{cx + x * k:.2f} {cy + y * k:.2f}" for x, y in pts) + "Z")


def gear():
    p = []
    for i in range(8):
        a = math.pi / 4 * i
        for da, r in ((-0.26, 14), (-0.17, 19), (0.17, 19), (0.26, 14)):
            p.append(f"{24 + r * math.cos(a + da):.2f} {24 + r * math.sin(a + da):.2f}")
    return L("M" + " L".join(p) + "Z") + C(24, 24, 6)


def bullet(x, y, k=1.0, a=0):
    return f'<g transform="translate({x} {y}) rotate({a}) scale({k})">' + F("M-4.5 -4 C-4.5 -11 -2 -16 0 -17.5 C2 -16 4.5 -11 4.5 -4Z") + F("M-4.5 -2 H4.5 V12 H-4.5Z") + F("M-5.5 14 H5.5 V17 H-5.5Z") + "</g>"


ICONS = {
    "fire": bullet(21, 27, 1.0, 45) + L("M33 6 L36 12 L42 15", 3),
    "ads": C(24, 24, 14) + L("M24 4 V15 M24 33 V44 M4 24 H15 M33 24 H44") + D(24, 24, 2.4),
    "reload": L("M18 12 H30 V33 L27 38 H18Z") + L("M18 18 H30 M18 24 H30 M18 30 H30", 2.2) + L("M39 17 A18 18 0 0 1 36 38 M36 38 V31 M36 38 H42.5") + L("M9 31 A18 18 0 0 1 11 11 M11 11 V18 M11 11 H4.5"),
    "jump": D(27, 8, 4.4) + limb("M26 15 L22 27 L31 31 L27 40") + limb("M22 27 L13 31 L8 39") + limb("M26 17 L36 12", 4.4) + limb("M26 17 L16 20", 4.4),
    "crouch": D(20, 12, 4.4) + limb("M20 19 L23 31 L35 30 L34 42") + limb("M23 31 L16 37 L10 42") + limb("M20 21 L33 22", 4.4),
    "prone": D(39, 24, 4.4) + limb("M33 29 L15 33 L4 34") + limb("M33 29 L42 34", 4.4) + L("M4 41 H44", 2.4),
    "slide": D(15, 14, 4.4) + limb("M17 20 L23 33 L42 38") + limb("M23 33 L33 27 L36 32") + limb("M17 21 L27 23", 4.4) + L("M3 30 H12 M3 37 H16", 2.4),
    "stand": D(24, 7, 4.4) + limb("M24 14 V28 L18 43") + limb("M24 28 L30 43") + limb("M24 16 L15 26", 4.4) + limb("M24 16 L33 26", 4.4),
    "sprint": D(30, 7, 4.4) + limb("M28 14 L22 27 L31 32 L30 42") + limb("M22 27 L15 35 L6 36") + limb("M28 16 L37 21 L42 17", 4.4) + limb("M28 16 L18 16 L14 23", 4.4),
    "melee": F("M8 40 L26 22 L30 26 L12 43 L8 44Z") + F("M27 20 L41 5 L43 7 C43 14 38 21 32 25Z") + L("M22 19 L33 30", 3.4),
    "frag": F("M24 18 C33 18 38 24 38 31 C38 39 32 44 24 44 C16 44 10 39 10 31 C10 24 15 18 24 18Z") + F("M19 10 H29 V16 H19Z") + L("M29 11 L38 13 L41 26", 3) + C(13, 11, 4.4, 2.6),
    "knife": F("M5 43 L24 24 L29 29 L12 45Z") + F("M26 21 L43 4 C44 13 39 22 32 27Z") + L("M5 20 L12 13 M5 31 L9 27 M20 9 L25 4", 2.6),
    "flash": F("M24 3 L27.5 16 L38 9 L31 20 L45 24 L31 28 L38 39 L27.5 32 L24 45 L20.5 32 L10 39 L17 28 L3 24 L17 20 L10 9 L20.5 16Z"),
    "smoke": F("M14 38 A9 9 0 0 1 11 21 A11 11 0 0 1 31 14 A10 10 0 0 1 40 30 A7 7 0 0 1 35 38Z") + L("M10 44 H36", 2.6),
    "swap": L("M8 17 H38 M38 17 L30 9 M38 17 L30 25") + L("M40 32 H10 M10 32 L18 24 M10 32 L18 40"),
    "lean_l": D(15, 13, 4.4) + limb("M17 20 L27 32 L27 43") + L("M31 9 C27 6 23 5 20 6", 2.6),
    "lean_r": D(33, 13, 4.4) + limb("M31 20 L21 32 L21 43") + L("M17 9 C21 6 25 5 28 6", 2.6),
    "inspect": L("M4 24 C11 13 18 10 24 10 C30 10 37 13 44 24 C37 35 30 38 24 38 C18 38 11 35 4 24Z") + D(24, 24, 6),
    "pause": F("M14 9 H21 V39 H14Z") + F("M27 9 H34 V39 H27Z"),
    "board": L("M6 10 H42 V38 H6Z") + L("M12 18 H24 M12 25 H24 M12 32 H24", 2.8) + L("M31 18 H36 M31 25 H36 M31 32 H36", 2.8),
    "settings": gear(),
    "back": L("M28 9 L13 24 L28 39 M13 24 H41", 3.8),
    "next": L("M18 9 L33 24 L18 39", 3.8),
    "prev": L("M30 9 L15 24 L30 39", 3.8),
    "check": L("M8 25 L19 36 L40 12", 4.4),
    "close": L("M11 11 L37 37 M37 11 L11 37", 4),
    "plus": L("M24 8 V40 M8 24 H40", 4),
    "minus": L("M8 24 H40", 4),
    "lock": F("M10 21 H38 V42 H10Z") + L("M16 21 V14 A8 8 0 0 1 32 14 V21", 3.8),
    "hand": limb("M17 25 V11 M23 23 V8 M29 23 V10 M35 26 V16", 4.6) + F("M14 22 H37.5 V31 C37.5 38 33 43 27 43 C21 43 18 40 15 35 L8 26 C10 23 13 24 14 26Z"),
    "revive": F("M19 6 H29 V19 H42 V29 H29 V42 H19 V29 H6 V19 H19Z"),
    "door": L("M10 43 V6 H38 V43 M5 43 H43") + L("M10 16 H38 M10 26 H38 M10 36 H38", 2.4),
    "bomb": L("M6 16 H42 V40 H6Z") + L("M15 16 V10 H33 V16") + L("M13 24 H26 V32 H13Z", 2.6) + D(34, 25, 2.2) + D(34, 32, 2.2),
    "defuse": L("M10 6 L22 24 L16 42 M38 6 L26 24 L32 42", 4.2) + D(24, 24, 3.6),
    "flag": L("M12 5 V44", 3.8) + F("M14 7 L40 9 L33 18 L40 28 L14 26Z"),
    "shield": L("M24 5 L40 11 V23 C40 33 33 40 24 44 C15 40 8 33 8 23 V11Z", 3.6),
    "skull": F("M24 5 C35 5 41 12 41 22 C41 28 38 31 35 33 V41 H13 V33 C10 31 7 28 7 22 C7 12 13 5 24 5Z M16.5 19 A4.6 4.6 0 1 0 16.6 19Z M31.5 19 A4.6 4.6 0 1 0 31.6 19Z M24 29 L21 34 H27Z").replace("/>", ' fill-rule="evenodd"/>'),
    "headshot": C(24, 24, 15, 2.8) + L("M24 3 V12 M24 36 V45 M3 24 H12 M36 24 H45", 2.8) + F("M24 15 C29 15 32 18 32 23 C32 26 31 27 29 28 V32 H19 V28 C17 27 16 26 16 23 C16 18 19 15 24 15Z"),
    "wifi": L("M5 18 C16 8 32 8 43 18 M11 26 C19 19 29 19 37 26 M17 33 C21 29.5 27 29.5 31 33", 3.6) + D(24, 39, 3),
    "globe": C(24, 24, 18) + L("M6 24 H42 M24 6 C14 15 14 33 24 42 M24 6 C34 15 34 33 24 42", 2.6),
    "people": D(17, 15, 6) + F("M5 38 C5 28 10 24 17 24 C24 24 29 28 29 38Z") + D(33, 17, 5) + F("M32 37 C32 31 30.5 28 28.5 25.5 C36 23.5 43 27 43 37Z"),
    "person": D(24, 14, 7.5) + F("M9 42 C9 30 15 25 24 25 C33 25 39 30 39 42Z"),
    "bot": L("M9 17 H39 V39 H9Z") + L("M24 17 V8 M3 25 V32 M45 25 V32") + D(24, 7, 3) + D(18, 27, 3) + D(30, 27, 3) + L("M18 34 H30", 2.6),
    "copy": L("M16 14 H40 V42 H16Z") + L("M32 14 V6 H8 V34 H16"),
    "edit": L("M8 40 L10 31 L33 8 L40 15 L17 38Z") + L("M28 13 L35 20", 2.6),
    "refresh": L("M39 20 A16 16 0 1 0 40 28 M39 20 V9 M39 20 H28"),
    "power": L("M15 12 A16 16 0 1 0 33 12 M24 5 V23", 3.8),
    "weapon": F("M3 18 H30 V15 H33 V18 H45 V21 H33 V24 H25 L23 30 H18 L19 24 H13 L8 31 H3Z"),
    "armory": F("M3 14 H27 V11 H30 V14 H45 V17 H30 V20 H22 L20 26 H15 L16 20 H11 L7 26 H3Z") + F("M3 32 H27 V29 H30 V32 H45 V35 H30 V38 H22 L20 44 H15 L16 38 H11 L7 44 H3Z"),
    "play": F("M13 7 L40 24 L13 41Z"),
    "ping": F("M6 32 H12 V42 H6Z") + F("M16 25 H22 V42 H16Z") + F("M26 17 H32 V42 H26Z") + F("M36 8 H42 V42 H36Z"),
    "clock": C(24, 24, 17) + L("M24 13 V24 L32 29"),
    "star": star(24, 27, 1.45),
    "trophy": L("M14 7 H34 V20 C34 27 30 31 24 31 C18 31 14 27 14 20Z") + L("M14 11 H6 C6 19 9 23 15 23 M34 11 H42 C42 19 39 23 33 23 M24 31 V39 M15 42 H33", 3),
    "palette": L("M24 6 C13 6 5 14 5 24 C5 34 13 42 22 42 C26 42 27 39 25 36 C23 33 25 30 29 30 H35 C40 30 43 27 43 23 C43 13 34 6 24 6Z") + D(15, 20, 2.8) + D(23, 14, 2.8) + D(32, 16, 2.8),
    "sound": F("M5 18 H13 L24 9 V39 L13 30 H5Z") + L("M30 17 C33 21 33 27 30 31 M36 12 C42 19 42 29 36 36"),
    "screen": L("M5 9 H43 V34 H5Z M16 42 H32 M24 34 V42"),
    "touch": C(24, 18, 12, 2.8) + F("M21 16 C21 12 27 12 27 16 V26 L37 29 C39 30 39 32 38.5 34 L36 44 H21 L13 33 C14 30 17 30 21 33Z"),
    "info": C(24, 24, 18) + L("M24 21 V34", 4) + D(24, 14.5, 2.6),
    # perks
    "stoic": L("M24 4 L41 11 V23 C41 34 33 41 24 45 C15 41 7 34 7 23 V11Z") + F("M24 12 L34 16 V23 C34 30 30 34 24 37Z"),
    "quickhand": L("M20 9 H33 V31 L30 37 H20Z") + L("M4 15 H14 M8 23 H14 M4 31 H14") + L("M20 16 H33 M20 23 H33", 2.4),
    "second_wind": L("M4 26 H14 L19 13 L27 37 L32 22 L35 26 H44", 3.6),
    "doublet": bullet(15, 25, 1.05) + bullet(33, 25, 1.05),
    "longstride": L("M8 36 L20 24 L8 12 M20 36 L32 24 L20 12 M32 36 L44 24 L32 12", 3.8),
    # drops
    "resupply": bullet(11, 25, 0.95) + bullet(24, 25, 0.95) + bullet(37, 25, 0.95),
    "overkill": L("M7 12 L24 24 L41 12 M7 26 L24 38 L41 26", 5),
    "windfall": star(24, 25, 1.3, ((0, -17), (3.6, -3.6), (17, 0), (3.6, 3.6), (0, 17), (-3.6, 3.6), (-17, 0), (-3.6, -3.6))),
    "purge": D(24, 24, 3.6) + "".join(F("M" + " L".join(f"{24 + r * math.cos(t + a):.1f} {24 + r * math.sin(t + a):.1f}" for a, r in ((-0.5, 7), (-0.5, 19), (-0.25, 20), (0, 20.4), (0.25, 20), (0.5, 19), (0.5, 7))) + "Z") for t in (-math.pi / 2, -math.pi / 2 + 2.094, -math.pi / 2 + 4.189)),
}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for k, v in ICONS.items():
        open(f"{OUT}/{k}.svg", "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" width="96" height="96" viewBox="0 0 48 48" fill="none" stroke="#fff" stroke-linecap="butt" stroke-linejoin="miter">{v}</svg>\n')
    print(len(ICONS), "icons")
