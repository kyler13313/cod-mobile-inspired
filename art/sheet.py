"""Contact sheet for inspecting textures: each row is albedo, normal, ORM and a lit 2x2 tiling (to expose seams)."""
import sys, os
import numpy as np
from PIL import Image, ImageDraw
T = os.path.join(os.path.dirname(__file__), "..", "game", "assets", "textures")
names, out, S = sys.argv[2:], sys.argv[1], 300
sheet = Image.new("RGB", (S * 4 * 2, S * ((len(names) + 1) // 2)))
for i, n in enumerate(names):
    a, nm, o = (Image.open(f"{T}/{n}_{s}.webp").convert("RGB").resize((S, S), Image.LANCZOS) for s in ("albedo", "normal", "orm"))
    A, NM, O = ((np.tile(np.asarray(im.resize((S // 2, S // 2), Image.LANCZOS), np.float32) / 255, (2, 2, 1))) for im in (a, nm, o))
    v = NM * 2 - 1
    L = np.array([-0.45, 0.5, 0.74]); H = (L + [0, 0, 1]) / np.linalg.norm(L + [0, 0, 1])
    d = np.clip((v * L).sum(-1), 0, 1)[..., None]
    s = np.clip((v * H).sum(-1), 0, 1)[..., None] ** (2 / (O[..., 1:2] ** 4 + 0.01))
    lit = (A ** 2.2 * (d * 1.9 + 0.25) * O[..., :1] + s * (0.05 + 0.6 * O[..., 2:])) ** (1 / 2.2)
    x, y = (i % 2) * S * 4, (i // 2) * S
    for k, im in enumerate((a, nm, o, Image.fromarray((np.clip(lit, 0, 1) * 255).astype(np.uint8)))):
        sheet.paste(im, (x + k * S, y))
    ImageDraw.Draw(sheet).text((x + 6, y + 4), n, fill=(255, 255, 0))
sheet.save(out, quality=88)
