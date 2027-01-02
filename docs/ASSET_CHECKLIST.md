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

| Model | Triangles | Broken faces | Turned normals | Inside out | UV used | UV shared | Texels per metre | Colour range | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| anvil | 7,052 | 0.2% | 0.0% | 0 | 68% | 0.0% | 1,996 | 10–124 | ok |
| attach | 11,222 | 0.0% | 0.0% | 0 | 59% | 0.0% | 3,006 | 38–107 | ok |
| breaker | 9,680 | 0.0% | 0.0% | 0 | 60% | 0.0% | 2,695 | 22–172 | ok |
| bulwark | 13,596 | 0.4% | 0.0% | 0 | 53% | 0.0% | 1,945 | 14–176 | ok |
| corvid | 13,646 | 0.0% | 0.0% | 0 | 53% | 0.0% | 2,114 | 12–154 | ok |
| gear | 7,308 | 0.0% | 0.0% | 0 | 72% | 0.0% | 961 | 42–157 | ok |
| kestrel | 7,944 | 0.1% | 0.0% | 0 | 62% | 0.0% | 2,593 | 25–152 | ok |
| magnate | 4,858 | 0.6% | 0.0% | 0 | 65% | 0.0% | 2,670 | 29–175 | ok |
| meridian | 10,616 | 0.2% | 0.0% | 0 | 52% | 0.0% | 2,191 | 19–166 | ok |
| nullarc | 7,972 | 0.0% | 0.0% | 0 | 55% | 0.3% | 2,775 | 15–172 | ok |
| pike | 10,978 | 0.1% | 0.0% | 0 | 59% | 0.0% | 2,931 | 26–102 | ok |
| sable | 9,236 | 1.3% | 0.0% | 0 | 55% | 0.0% | 2,979 | 21–119 | ok |
| tessera | 9,218 | 0.2% | 0.0% | 0 | 59% | 0.0% | 2,386 | 22–141 | ok |
| warden | 4,612 | 0.2% | 0.0% | 0 | 69% | 0.0% | 2,559 | 14–153 | ok |
| bloater | 8,629 | 0.0% | 0.0% | 0 | 53% | 0.1% | 795 | 50–146 | ok |
| brute | 12,524 | 0.0% | 0.0% | 0 | 48% | 0.0% | 623 | 42–131 | ok |
| halcyon | 19,871 | 0.0% | 0.0% | 0 | 44% | 0.0% | 570 | 39–86 | ok |
| halcyon_arms | 22,619 | 0.0% | 0.0% | 0 | 52% | 0.0% | 1,905 | 36–94 | ok |
| infected | 22,413 | 0.0% | 0.0% | 0 | 40% | 0.0% | 450 | 43–143 | ok |
| vesper | 19,247 | 0.0% | 0.0% | 0 | 43% | 0.0% | 580 | 41–109 | ok |
| vesper_arms | 22,979 | 0.0% | 0.0% | 0 | 55% | 0.0% | 2,003 | 41–132 | ok |
| zero | 11,167 | 0.0% | 0.0% | 0 | 45% | 0.1% | 860 | 41–150 | ok |
| objects | 17,424 | 0.0% | 0.0% | 0 | 57% | 0.2% | 194 | 19–173 | ok |
| door | 2,752 | 0.0% | 0.0% | 0 | 80% | 52.9% | 359 | 45–135 | ok |

`door` shares texture space on purpose: both leaves and all hinges use the same pieces.

Levels (`python3 art/check.py levels`, and the build):

| Level | Parts | Inside out | Triangles | Chunks | Windows | Places to take cover | File |
|---|---|---|---|---|---|---|---|
| coldharbor | 9,527 | 0 | 395,808 | 48 | 21 | 416 | 15.1 MB |
| frostline | 8,410 | 0 | 361,412 | 37 | 13 | 404 | 14.2 MB |
| sublevel9 | 7,794 | 0 | 319,142 | 43 | 3 | 323 | 12.1 MB |

## Looked at
In the engine, with the shaders, textures and compression of the game.

| What | Seen | Not seen |
|---|---|---|
| Levels | All three on Low and High, Coldharbor and Frostline also on Medium and with the renderer for phones without Vulkan | |
| Weapons | In the hands and through the sight, in the armory | Finish "Last Edition" |
| Soldiers | Both factions standing, running, rolling, in the snow and in the port | |
| Infected | Walking, attacking, falling | Two boss attacks from close by |
| Effects | Each one on Coldharbor with both renderers, snow on Frostline, gas and lightning in Sublevel 9 | |
| Windows | Whole, cracked, falling, empty, on both levels | |
| Signs, boards, papers | As image sheets and in the levels; all 18 papers opened by hand | |
| Interface | Every page and the three button layouts | |

## What a new asset needs
1. Script it, look at it with `--look`, correct the shape before anything is baked.
2. Build it, run `art/check.py`.
3. Import it, take pictures in the engine: for a weapon held, aimed, reloaded and inspected; for a prop on its place in a level; for a level from every spawn, flag and overlook.
4. Write down here what was seen.
