# Asset pipeline

Everything visible is modelled by Python scripts that drive Blender 4.5 as a module, and everything audible is synthesised. Nothing is drawn or modelled by hand, so any asset can be changed in a script and built again. Sources outside this repository are listed in `docs/LICENSES.md`.

```
art/*.py ──model──► bmesh ──unwrap──► bake (Cycles, CPU) ──► game/assets/**  .glb + _albedo/_normal/_orm.webp + _lo_ versions
art/maps/*.py ─geometry, lamps, marks─► light bake ──► art/out/<map>  ──build_map.gd──► game/maps/<map>/<map>.scn + light/dir/radar.webp
art/vfx.py ─simulate, film─► art/out/fx ──pack──► game/assets/fx/books.webp
art/audio.py ──► game/assets/audio/*.ogg, *.wav
```

`art/out` and `art/.cache` are not in the repository; the scripts create them again.

## Building each kind of asset
Blender's Python is `/opt/bpy/bin/python` (see `tools/setup_env.sh`). Every script prints what it did; `--look` or `--draft` gives a quick result first.

| What | Command | Time on 4 cores |
|---|---|---|
| Tiling surfaces, then the two arrays for levels | `textures.py [name]`, then `pack.py` | minutes |
| A weapon | `weapons.py corvid [--look \| --draft]` | 1–4 min |
| Attachments and equipment | `attachments.py` | minutes |
| Soldiers | `soldier.py vesper halcyon [--look]` | 5–6 min each |
| Their first-person arms | `soldier.py vesper halcyon --arms [--look]` | 8 min each |
| Infected | `infected.py [name] [--look]` | 5–10 min each |
| Animations | `anims.py soldier zombie bloater brute zero` | 1 min |
| Flags, doors, cache, dispensers | `objects.py [--look]` | 10 min |
| A level | `maps/coldharbor.py [--look out.png cam aim lens \| --draft \| --props]` | look 1 min, draft 4–12 min, final 40–60 min, only the props 10–15 min |
| Signs, stains, screens, boards, loose sheets | `decals.py` | 15 s |
| Explosions, dust, flames, steam, muzzle fire, blood, bullet marks | `vfx.py [boom dust jet flame steam muzzle blood marks scorch]`, then `vfx.py pack` | 1–4 min for a simulated film, seconds for the others; several can run at once |
| Papers to read, from `game/data/papers.json` | `papers.py [id] [--sheet out.png]` (any Python with Pillow) | seconds |
| Sounds and voice lines (`/opt/audio/bin/python`) | `audio.py [prefix] [--sheet out.png]`; guns, hits, reloads and steps are built from the CC0 recordings in `art/rec` | seconds, all of it minutes |
| Interface icons; logo and launcher icon | `icons.py`; `brand.py` | seconds |

After new files: `python3 game/tools/imports.py`, then `godot --headless --path game --import`, and for levels `godot --headless --path game --script res://tools/build_map.gd -- <map>`.

## Films for effects
`vfx.py` holds a small fluid solver (advection, buoyancy, swirl, pressure by FFT) on grids of about 100³ cells. Each film has 8 × 8 pictures: red is the light from above that reaches the smoke, green the heat, blue the glow of the fire inside it, alpha the opacity. `shaders/particle.gdshader` blends between two pictures, adds the light of the place and turns heat into colour. A new film needs a function in `vfx.py`, a layer in `pack()` and a kind in the shader and in `Fx`.

## Rules for models
1. **Units and axes.** Level scripts: metres, x east, y north, z up. Weapons: millimetres, y towards the muzzle. Props face −y. `build_map.gd` and the exporters convert.
2. **Shape first.** Edges get real bevels; details that catch light are geometry, fine scratches and seams are normal map. No bare boxes or cylinders where a player can come close.
3. **Unwrapping.** Weapons, people and objects have one unique UV layout without shared areas (the bake needs it). Level surfaces repeat tiling textures at a fixed size in metres, and carry a second, unique UV set for light.
4. **Material.** Base colour, normal, and one ORM texture: occlusion, roughness, metal. Colour stays between about 10 and 180 of 255; only metal layers are metallic.
5. **Weapons are props.** Only what one sees is built: shells, rails, moving outer parts. There are no internals, no real dimensions and no real markings.

## Materials
- **Weapons, people, objects** get layered procedural materials in `bakelib.py`: base coat, wear on exposed edges, dirt in recesses, markings. Cycles bakes them into one set of 2048² textures; a 512² or 1024² `_lo_` set serves the Low preset and other people's weapons.
- **Levels** use 20 tiling surfaces (concrete, asphalt, paint, steel, rust, treadplate, brick, plaster, tiles, planks, canvas, rubber, dirt, snow, rock, panel, roofing …) packed in two texture arrays, so a level needs one material and few draw calls. A face picks its surface with `"paint"`, a tint with `c="#4d5d60"`, a self-lit part with `"smooth:glow=5"`, and stays free of settled snow with `"concrete:bare=1"`.

## Levels
`mapkit.Map` collects geometry, collision, lamps and marks. `finish()` merges everything into chunks of 14 m, adds the two kinds of light and writes the files.

- **Light.** Cycles renders each lightmap page four times with slightly tilted normals. From that come the brightness, the direction of the strongest light (for normal maps and highlights) and how open a place is to the sky (rain and snow). Large surfaces read this from textures (`lit="lm"`), props from their vertices (`lit="vx"`; long faces are cut into pieces of 2 m, because light can only change where there is a corner). After changes to props alone, `--props` keeps the pages and lights only the props again. A grid of light probes serves everything that moves.
- **Windows.** `m.window(…)` builds frame and pane and remembers the opening; `way=False` for one that leads nowhere. `build_map.gd` takes pane and uprights out of the walls so that they can break.
- **Marks.** `m.mark("spawns" | "flags" | "bombs" | "posts" | "zones" | "zspawns" | "uses", …)` place the game on the level. `--marks` rewrites only them, without a new bake.
- **Navigation** is built by `build_map.gd` from the collision shapes: cells of 10 cm, 40 cm distance from walls. Passages need 1.1 m of clear width, stairs 1.3 m.

Steps for a new level: plan on paper (three lanes, a landmark each, two cross-connections) → geometry with `--look` → `--draft` → scene → `tests/run.tscn -- map=<name> marks tdm dom snd ffa gun` → look at it in the engine → fix → final bake → look again.

## Inspection
`python3 art/check.py` measures every exported model: triangles against the budget, collapsed faces, normals that point the wrong way, parts that are inside out, UVs used twice, texels per metre, colour range. `python3 art/check.py levels` looks for parts that are inside out in the built levels. Both fail when a rule is broken. What a program cannot judge is ticked off by looking at pictures; `docs/ASSET_CHECKLIST.md` has the list and the state of every asset.

Pictures from the real engine, without a graphics card:
```bash
godot --path game --rendering-method mobile res://tools/shot.tscn -- map out coldharbor 2 x,y,z,tx,ty,tz     # also: view, body, zeds, weapons, soldier, shapes
```

## Traps we have met
- Blender starts with a cube, a 1000 W lamp and a camera. `Map.finish()` removes them; before it did, every level had a black square in the middle.
- An emissive material in the light bake makes it unusably noisy. Glowing parts are painted in the game; the light comes from a real lamp next to them.
- Two faces in one plane flicker and bake black. Keep 2–3 cm between skins.
- A lamp closer than 20 cm to a prop burns out its vertices.
- A part whose faces point inwards looks almost right: one sees its far side from within, and its baked light is black. `sweep()` and `lathe()` turn closed shapes the right way by themselves since a tenth of everything had been inside out; for hand-made faces, run `check.py levels`.
- Smoothing is decided per object, so ground must be one single piece or its seams show.
- `sweep()` sections are (sideways, up), `Pillow.resize` mixes colour with transparency: resize channels one by one.
