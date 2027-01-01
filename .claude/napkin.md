# Napkin Runbook

## Curation Rules
- Re-prioritize on every read.
- Keep recurring, high-value notes only.
- Max 10 items per category.
- Each item includes date + "Do instead".

## Execution & Validation (Highest Priority)
1. **[2027-01-01] Code that parses is not code that works**
   Do instead: run the matching group of `godot --headless --path game res://tests/run.tscn -- <group>`, then look at a picture from `tests/tour.tscn` or `tools/shot.tscn` for anything visible.
2. **[2027-01-01] New `class_name` scripts are unknown until the next import**
   Do instead: `godot --headless --path game --import`, then `--script res://tests/parse.gd`.
3. **[2027-01-01] Tests started with `--script` do not see autoloads**
   Do instead: write them as scenes, or as a group in `game/tests/run.gd`.
4. **[2027-01-01] Navigation answers are empty until the map has been assembled on another thread**
   Do instead: wait for `NavigationServer3D.map_get_iteration_id(nav) != 0`; after opening a door wait one real second.
5. **[2027-01-01] New shaders compile in the background and show nothing at first**
   Do instead: wait 20 to 30 drawn frames before taking a picture.
6. **[2027-01-01] Network behaviour on one process proves little**
   Do instead: `run.tscn -- net` and `-- online` start real separate processes; add cases there.
7. **[2027-01-01] After a change in `game/data/*.json` or `Net.PROTOCOL`, old and new builds must refuse each other**
   Do instead: leave the digest check in `_hello` alone; bump `PROTOCOL` when a message changes shape.

## Shell & Command Reliability
1. **[2027-01-01] Background jobs die when the container restarts**
   Do instead: commit and push finished art before starting a long bake; bakes take 40 to 90 minutes on 4 cores.
2. **[2027-01-01] Renders during a bake take many times longer**
   Do instead: do documents, code and headless tests while a bake runs.
3. **[2027-01-01] `/opt/bpy` has no pip, and bpy prints a blocked huggingface.co on every run**
   Do instead: `uv pip install --python /opt/bpy/bin/python …`; ignore the notice.
4. **[2027-01-01] Output paths for `--write-movie` in an exported build must be absolute**
   Do instead: pass `$PWD/...`.

## Domain Behavior Guardrails
1. **[2027-01-01] Never use an emission shader in the map bake**
   Do instead: put a real lamp next to the glowing part, and keep strong lamps at least 0.5 m from rails and props.
2. **[2027-01-01] Passages under about 1.5 m are closed to bots and infected (agent radius 0.45 m)**
   Do instead: keep doorways, stairs and landings at 1.5 m or more, then run the `doors` group or a bot match.
3. **[2027-01-01] Blender axes turn into Godot axes as (x, y, z) → (x, z, −y)**
   Do instead: give level coordinates in Blender axes in `art/maps/*.py`; only `build_map.gd` converts.
4. **[2027-01-01] Pillow multiplies colour by alpha when it resizes RGBA, which turned small textures black**
   Do instead: resize band by band (`bakelib`).
5. **[2027-01-01] GDScript cannot infer `:=` from Variant or Dictionary values**
   Do instead: write the type, `var x: bool = d.key`.
6. **[2027-01-01] ENet waits about 30 s before it gives up on a silent peer**
   Do instead: `_impatient(peer)` in `net.gd` on both ends.
7. **[2027-01-01] The Mobile renderer has no SSR, SSAO, volumetric fog or TAA**
   Do instead: bake the light, use reflection probes, fog cards and beam meshes.

## User Directives
1. **[2026-12-31] No Call of Duty names, maps, logos, sounds or code; weapons stay fictional props**
   Do instead: invent names and shapes (see `docs/IDENTITY.md`).
2. **[2026-12-31] Never claim something works that has not been run; say so when something was not tested on a phone**
   Do instead: record what was checked and how in `TESTING.md` and `KNOWN_ISSUES.md`.
3. **[2026-12-31] No placeholder geometry in finished parts of the game**
   Do instead: keep unfinished maps and modes out of the menus (`Data.meta` hides maps without a scene).
4. **[2026-12-31] Keep working through the phases without asking for approval after every script**
   Do instead: decide, write the reason into `DEVELOPMENT_LOG.md`, go on.
5. **[2026-12-31] Update the documents after every major phase**
   Do instead: README, ROADMAP, DEVELOPMENT_LOG, ASSET_PIPELINE, GAME_ARCHITECTURE, TESTING, KNOWN_ISSUES.
