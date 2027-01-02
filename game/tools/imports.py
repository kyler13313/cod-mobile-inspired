#!/usr/bin/env python3
"""Sets how Godot compresses each texture. Run after adding art:  python3 game/tools/imports.py && godot --headless --path game --import

World texture arrays are packed first by art/pack.py. Maps and shared surfaces are stored as ETC2/ASTC (and S3TC/BPTC for desktop).
Models use Basis Universal: one file for every GPU, less than half the download, turned into the phone's own format while loading.
"""
import os
import re
import sys

from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
VRAM = {"compress/mode": 2, "mipmaps/generate": "true", "detect_3d/compress_to": 0, "roughness/mode": 1}
MODEL = {**VRAM, "compress/mode": 4, "compress/uastc_level": 0, "compress/rdo_quality_loss": 6.0}
RULES = [  # first match wins: (pattern, importer, params)
    (r"assets/textures/world_a\.webp", "2d_array_texture", {"compress/mode": 2, "compress/high_quality": "false", "mipmaps/generate": "true", "slices/horizontal": 5, "slices/vertical": 4}),
    (r"assets/textures/world_n\.webp", "2d_array_texture", {"compress/mode": 2, "compress/high_quality": "true", "mipmaps/generate": "true", "slices/horizontal": 5, "slices/vertical": 4}),
    (r"maps/.*/(light|dir)\.webp", "2d_array_texture", {"compress/mode": 2, "compress/high_quality": "true", "mipmaps/generate": "false", "slices/horizontal": "pages", "slices/vertical": 1}),
    (r"maps/.*/radar\.webp", "texture", {"compress/mode": 0, "mipmaps/generate": "true", "detect_3d/compress_to": 0}),
    (r"assets/textures/sky_.*\.webp", "texture", {"compress/mode": 2, "compress/high_quality": "true", "mipmaps/generate": "true", "detect_3d/compress_to": 0}),
    (r"assets/textures/decals\.webp", "texture", {**VRAM, "compress/normal_map": 2, "compress/high_quality": "true"}),
    (r"assets/(weapons|characters|props|objects)/.*_normal\.webp", "texture", {**MODEL, "compress/normal_map": 1}),
    (r"assets/(weapons|characters|props|objects)/.*\.webp", "texture", {**MODEL, "compress/normal_map": 2}),
    (r"assets/textures/.*\.webp", "texture", {**VRAM, "compress/normal_map": 2, "compress/high_quality": "true"}),
    (r"assets/papers/.*\.webp", "texture", {**VRAM, "compress/normal_map": 2}),
    (r"assets/fx/books\.webp", "2d_array_texture", {"compress/mode": 2, "compress/high_quality": "false", "mipmaps/generate": "true", "slices/horizontal": 1, "slices/vertical": 6}),
    (r"assets/fx/.*\.webp", "texture", {**VRAM, "compress/normal_map": 2}),
    (r"ui/(art|brand)/.*\.webp", "texture", {"compress/mode": 1, "compress/lossy_quality": 0.85, "mipmaps/generate": "true", "detect_3d/compress_to": 0}),
    (r"ui/.*\.(png|webp|svg)", "texture", {"compress/mode": 0, "mipmaps/generate": "true", "detect_3d/compress_to": 0}),
]
LIMIT = {r"assets/.*_orm\.webp": 1024, r"assets/(characters|objects)/.*_normal\.webp": 1024}  # largest side where nobody sees the difference


def main():
    changed = 0
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for f in files:
            path = os.path.relpath(os.path.join(base, f), ROOT).replace(os.sep, "/")
            rule = next((r for r in RULES if re.fullmatch(r[0], path)), None)
            if not rule:
                continue
            _, importer, params = rule
            params = dict(params)
            for frag, size in LIMIT.items():
                if re.fullmatch(frag, path):
                    params["process/size_limit"] = size
            if params.get("slices/horizontal") == "pages":
                w, h = Image.open(os.path.join(ROOT, path)).size
                params["slices/horizontal"] = w // h
            meta = os.path.join(ROOT, path + ".import")
            old = open(meta).read() if os.path.exists(meta) else ""
            uid = re.search(r'uid="[^"]+"', old)
            keep = dict(re.findall(r"^([a-z_0-9]+/[a-z_0-9/]+)=(.*)$", old, re.M)) if f'importer="{importer}"' in old else {}
            want = {**keep, **{k: str(v) for k, v in params.items()}}
            if keep and all(keep.get(k) == str(v) for k, v in params.items()):
                continue
            kind = "CompressedTexture2DArray" if importer == "2d_array_texture" else "CompressedTexture2D"
            with open(meta, "w") as out:
                out.write(f'[remap]\n\nimporter="{importer}"\ntype="{kind}"\n' + (uid.group(0) + "\n" if uid and keep else "") + f'\n[deps]\n\nsource_file="res://{path}"\n\n[params]\n\n' + "".join(f"{k}={v}\n" for k, v in want.items()))
            changed += 1
    print(f"{changed} import settings changed")


if __name__ == "__main__":
    sys.exit(main())
