"""Packs the tiling surface library (art/textures) into the two arrays the world shader reads.
Run: python3 art/pack.py     -> game/assets/textures/world_a.webp (base colour) and world_n.webp (normal xy, roughness, cavity)
"""
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "textures")
OUT = os.path.join(HERE, "..", "game", "assets", "textures")
LAYERS = ["concrete", "concrete_floor", "asphalt", "paint", "steel", "rust", "treadplate", "brick", "plaster", "floor_tile",
          "ceiling_tile", "planks", "canvas", "rubber", "dirt", "snow", "rock", "panel", "roofing", "smooth"]
METAL = {"steel": 1.0, "treadplate": 1.0, "panel": 0.0}
COLS, ROWS, SIZE = 5, 4, 1024


def main():
    a = Image.new("RGB", (COLS * SIZE, ROWS * SIZE), (200, 200, 200))
    n = Image.new("RGBA", (COLS * SIZE, ROWS * SIZE), (128, 128, 128, 255))
    for i, name in enumerate(LAYERS):
        at = (i % COLS * SIZE, i // COLS * SIZE)
        if name == "smooth":  # plain satin plastic or enamel, for small things whose colour comes from the vertices
            a.paste((205, 205, 205), (*at, at[0] + SIZE, at[1] + SIZE))
            n.paste((128, 128, 112, 255), (*at, at[0] + SIZE, at[1] + SIZE))
            continue
        al, no, orm = (Image.open(f"{SRC}/{name}_{k}.webp").convert("RGB").resize((SIZE, SIZE), Image.LANCZOS) for k in ("albedo", "normal", "orm"))
        a.paste(al, at)
        nx, ny, _ = no.split()
        ao, ro, _ = orm.split()
        n.paste(Image.merge("RGBA", (nx, ny, ro, ao)), at)
    a.save(f"{OUT}/world_a.webp", quality=93, method=4)
    n.save(f"{OUT}/world_n.webp", quality=95, method=4, exact=True)
    print("packed", len(LAYERS), "surfaces")


if __name__ == "__main__":
    main()
