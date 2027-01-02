# Asset checklist

An asset counts as finished when it has passed all seven inspections. Half of that a program can measure; the other half is somebody looking at pictures from the real engine, because Blender's pictures hide what the phone will show.

## The seven inspections
| | What must be true | How it is checked |
|---|---|---|
| **1 Geometry** | No collapsed faces, no part inside out, no holes a player can see into, edges that catch light, no bare boxes or cylinders within reach | `art/check.py`, `art/check.py levels`, then close-ups from all sides |
| **2 Normals** | Soft where a shape is round, hard where it has an edge, nothing turned against its face | `art/check.py`, then a light moved across the surface |
| **3 UV** | Weapons, people and objects: nothing shares texture space by accident, at most 1 % overlap. Levels: tiles of a fixed size in metres, a second set for light without overlap | `art/check.py`; the light pages of a level show overlaps as smears |
| **4 Material** | Colour between about 10 and 180 of 255, only metal is metallic, roughness tells paint from rubber, cloth, glass and wet ground, markings are readable and invented | `art/check.py` for the range, pictures for the rest |
| **5 Lighting** | No black and no burnt-out corner, the same brightness in Low and High, highlights come from a lamp one can see | Pictures on the Low and the High preset |
| **6 Collision** | One can neither walk nor shoot through it, nor get stuck; the shape is as simple as it can be | `tests/run.tscn -- map=<level> marks`, and bots that play whole matches there |
| **7 Cost** | Inside its budget: weapon 15,000 triangles, person 24,000, level view 350,000 and 50 draw calls on High; simpler versions for the distance | `art/check.py`; the picture tool prints draw calls and triangles of each view |

## Measured
The output of `python3 art/check.py`. Texels per metre is an average over the whole model.

@@TABLE@@

`door` shares texture space on purpose: both leaves and all hinges use the same pieces.

Levels (`python3 art/check.py levels`, and the build):

@@LEVELS@@

## Looked at
In the engine, with the shaders, textures and compression of the game.

@@LOOKED@@

## What a new asset needs
1. Script it, look at it with `--look`, correct the shape before anything is baked.
2. Build it, run `art/check.py`.
3. Import it, take pictures in the engine: for a weapon held, aimed, reloaded and inspected; for a prop on its place in a level; for a level from every spawn, flag and overlook.
4. Write down here what was seen.
