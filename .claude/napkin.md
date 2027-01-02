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
3. **[2027-01-02] A test can pass while the picture is wrong (a paper inside the wall, behind a door frame)**
   Do instead: check the side of the surface, and look at one picture of every placed thing.
4. **[2027-01-01] Navigation answers are empty until the map has been assembled on another thread**
   Do instead: `await _nav(m)` in `run.gd`, or `map_get_iteration_id(nav) != 0` and a valid `map_get_closest_point_owner`; after opening a door wait one real second.
5. **[2027-01-01] New shaders compile in the background and show nothing at first**
   Do instead: wait 20 to 30 drawn frames before taking a picture.
6. **[2027-01-01] Network behaviour on one process proves little**
   Do instead: `run.tscn -- net` and `-- online` start real separate processes; add cases there.
7. **[2027-01-01] After a change in `game/data/*.json` or `Net.PROTOCOL`, old and new builds must refuse each other**
   Do instead: leave the digest check in `_hello` alone; bump `PROTOCOL` when a message changes shape.

## Shell & Command Reliability
1. **[2027-01-01] Background jobs die when the container restarts**
   Do instead: commit and push finished art before starting a long bake; a final level bake takes 30 to 60 minutes on 4 cores.
2. **[2027-01-01] Renders during a bake take many times longer**
   Do instead: do documents, code and headless tests while a bake runs.
3. **[2027-01-01] `/opt/bpy` has no pip, and bpy prints a blocked huggingface.co on every run**
   Do instead: `uv pip install --python /opt/bpy/bin/python …`; ignore the notice.
4. **[2027-01-02] Models can break without anybody noticing; black baked light often means a part is inside out**
   Do instead: `python3 art/check.py` after every model build, `python3 art/check.py levels` and `/opt/bpy/bin/python art/check.py holes` after every level; backs are not drawn, so an open skin that faces the wrong way or a prop without an underside can be looked through.
5. **[2027-01-01] Output paths for `--write-movie` in an exported build must be absolute**
   Do instead: pass `$PWD/...`.
6. **[2027-01-02] Pictures of the interface are slow without a graphics card**
   Do instead: first steps of a tour `size:960x432 set:quality=0`; repeatable ones are in `game/tests/tours`, start them with `@name`.
7. **[2027-01-02] The game on Low can look different from the tool pictures taken on High**
   Do instead: check every level on quality 0 as well; moonlight is a real lamp on Medium and High only.
8. **[2027-01-02] A `net` or `online` run that is cut off leaves its child programs behind, and they hold the ports: the next run fails in new places**
   Do instead: give `net` 200 s and `online` 200 s, run them without picture runs beside them, and after a cut-off stop the leftover `peer.tscn`, `--hub` and `--server` processes first.
9. **[2027-01-02] A wait loop without an end hangs when the job it waits for was killed**
   Do instead: start picture runs with `timeout`, collect them with `wait`, or count the rounds of the loop.

## Domain Behavior Guardrails
1. **[2027-01-01] Never use an emission shader in the map bake**
   Do instead: put a real lamp next to the glowing part, and keep strong lamps at least 0.5 m from rails and props.
2. **[2027-01-01] Passages need 1.1 m of clear width for bots and infected, stairs 1.3 m**
   Do instead: after every change to a level run `run.tscn -- map=<name> marks`; it names each flag, bomb site, overlook or spawn that cannot be walked to.
3. **[2027-01-01] `blender_mat`, lamps and a cube of Blender's start scene end up in a bake**
   Do instead: delete everything Blender starts with (`Map.finish()` does); a black square or strange white light at the origin is this.
4. **[2027-01-01] On hands `cross(index - pinky, wrist -> fingers)` points out of the back only with sign − for the right, + for the left**
   Do instead: look at both sides of a hand in `soldier.py --arms --look` after touching gloves.
5. **[2027-01-01] Blender axes turn into Godot axes as (x, y, z) → (x, z, −y)**
   Do instead: give level coordinates in Blender axes in `art/maps/*.py`; only `build_map.gd` converts.
6. **[2027-01-01] Pillow multiplies colour by alpha when it resizes RGBA, which turned small textures black**
   Do instead: resize band by band (`bakelib`).
7. **[2027-01-01] GDScript cannot infer `:=` from Variant or Dictionary values**
   Do instead: write the type, `var x: bool = d.key`.
8. **[2027-01-01] ENet waits about 30 s before it gives up on a silent peer**
   Do instead: `_impatient(peer)` in `net.gd` on both ends.
9. **[2027-01-01] The Mobile renderer has no SSR, SSAO, volumetric fog or TAA**
   Do instead: bake the light, use reflection probes, fog cards and beam meshes.
10. **[2027-01-02] Extra numbers of a MultiMesh instance keep 11 bits; a time stored there is half a second off after ten minutes**
   Do instead: split times with `Fx._born`; the group `units` checks it.

## User Directives
1. **[2026-12-31] No Call of Duty names, maps, logos, sounds or code; weapons stay fictional props**
   Do instead: invent names and shapes (see `docs/IDENTITY.md`).
2. **[2026-12-31] Never claim something works that has not been run; say so when something was not tested on a phone**
   Do instead: record what was checked and how in `TESTING.md` and `KNOWN_ISSUES.md`.
3. **[2026-12-31] No placeholder geometry in finished parts of the game**
   Do instead: keep unfinished maps and modes out of the menus (`Data.meta` hides maps without a scene).
4. **[2026-12-31] Keep working through the phases without asking for approval after every script**
   Do instead: decide, write the reason into `DEVELOPMENT_LOG.md`, go on.
5. **[2027-01-02] The user does not know Git terms and wants to install the APK from GitHub**
   Do instead: explain each step in plain words; sessions may not publish releases, so give them the file and the clicks.
6. **[2026-12-31] Update the documents after every major phase**
   Do instead: README, ROADMAP, DEVELOPMENT_LOG, ASSET_PIPELINE, GAME_ARCHITECTURE, TESTING, KNOWN_ISSUES.
