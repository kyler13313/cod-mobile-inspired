# Architecture

```
            touch / keyboard            bot minds             remote players
                  │                        │                        │
             view/controls             ai/bot, buddy             net/net
                  └───────────── one Cmd per tick ─────────────────┘
                                          │
                         match/match.gd  (60 ticks a second, no visuals)
            actors · arsenal · projectiles · spawns · mode rules · horde · director
                                          │
                 presented(event, args)   │   snapshots and events
                     ┌────────────────────┴───────────────┐
              view/stage.gd                            net/net.gd
   bodies, hands, effects, sound, HUD             other phones, same code
```

## Layers

**core/** `App` moves between menu, loading, match and results. `Settings`, `Profile` and `Store` keep what must survive. `Sfx` owns all sound.
`Data` loads the JSON tables once and computes their digest.

**match/** A `Match` is a node that can run without a screen, which is how tests, bots-only games and dedicated servers use it.
- `Actor` is a soldier: a movement state machine (idle, walk, sprint, tactical sprint, slide, air, mantle, mounted, downed, roll, dead) combined with a stance (stand, crouch, prone).
  `step(cmd)` can be replayed, which client prediction depends on.
- `Arsenal` is the weapon state machine (ready, raise, lower, reload, inspect, melee, throw). Movement and arsenal ask each other before changing state, so reloading while sprinting works and firing while sprinting cannot happen.
- `modes/` holds one file per rule set on top of `mode.gd`. The match asks the mode: may this one respawn, who won, what does this kill count.
- Hits are analytic (capsules for body, head, limbs) against positions rewound to what the shooter saw.
- **Windows.** `GameMap.windows` lists the openings, `glass` how much each pane still holds. Panes are bodies on a layer of their own (`GameMap.GLASS`): soldiers stop at them, bullets and looks do not. `Match.strike` weakens a pane, `Actor.window_way` says whether a jump would go through, and the HUD asks the same function before it offers VAULT. The state travels with welcome, checkpoint and the event `GLASS`.

**ai/** `Bot` has four layers: senses, memory, choice of a plan by utility, controllers for legs and aim. It acts on what it has seen, heard, felt or been told.
Personalities change the weights, difficulty changes reaction, aim error and memory. `Director` watches the humans' results and moves difficulty slowly; it also limits how many bots fire at one person at once, and how much their bullets hurt people (`MERCY`).
`Horde` steers the infected along the navigation mesh without physics bodies, gives them slots around their target and side routes. `Buddy` is the co-op bot for Zombies.

**net/** See below.

**view/** Reads the simulation and never writes to it. `Stage` owns the picture of a match. `MapLook` dresses the level for the chosen graphics preset. `Fx` owns everything short-lived in four ring buffers (moving pieces, chips, cases, marks); a particle is twelve start values, and the shader computes its flight, so a live one costs the processor nothing. `Stage` decides what an event looks like, `Fx` how it is built; what each surface gives off stands in `Fx.STUFF`.
`LightField` gives the baked light at any point to moving things. `Panes` breaks the glass: the cracks are cut once per pane around the first hit, and a shader flies every shard along its own arc, so a burst costs one draw call. `Papers` puts the sheets of `data/papers.json` into the level. `BodyView` and `Viewmodel` blend clips for legs and torso, and solve both arms onto the weapon.

**ui/** Built in code from `kit.gd`. `hud/` draws itself with few nodes; `touch.gd` tracks each finger separately.

## Network model
- One side is the authority: a phone (`Net.open_host`), a dedicated server (`net/server.gd`) or the same device when playing alone. All three run the same code.
- Clients send the last few `Cmd`s every tick (so single losses do not matter), predict their own soldier, and correct it when the host disagrees. Everybody else is shown slightly in the past between two snapshots.
- Twenty snapshots a second go out unreliably, 15 bytes per soldier plus the full state of the receiver's own soldier; events such as kills are reliable.
- **Seats.** Every seat has an occupant. A joining person replaces a bot on the side with fewer people; a leaving person's seat is played by a bot until its owner, known by a secret token, returns.
- **Losing the host.** Every five seconds clients receive a checkpoint with the whole match and an agreed line of successors. If the host is gone, the first successor restores the checkpoint and the others join it. If that fails, the match ends with a message.
- **Finding games.** UDP broadcast on the local network, or a join code of five or eight characters that carries the address.
- **Online.** `net/hub.gd` signs players in, stores progress, queues them and hands out single-use tickets for match servers, which it starts itself. Details in `docs/ONLINE.md`.

## Lighting
Light is baked in Blender Cycles and read by the game's own shaders, not by Godot's `LightmapGI`:
- large surfaces read a lightmap plus the direction of the strongest light (for highlights and normal maps),
- props carry their light per vertex,
- moving things take first-order harmonics from a probe grid,
- reflections come from the sky or from box-projected probes rendered once at load.

At run time there is one shadow-casting moon (Medium and High) and a few short-lived lights for muzzle flashes and explosions.

## Graphics presets
| | Low | Medium | High |
|---|---|---|---|
| Render scale (times the player's own setting) | 0.72 | 0.85 | 1.0 |
| Edge smoothing | FXAA | MSAA 2x | MSAA 4x |
| Shadows | baked only | moon | moon, larger |
| Textures of weapons and people | 1024 or smaller | full | full |
| Model detail switches | early | normal | late |

Reflections are the same on all three: probes are drawn once while loading and cost next to nothing afterwards.

`Settings.detect()` picks one at first start from memory, cores and GPU family. Players can change it at any time.

## Decisions worth knowing
- **GDScript everywhere.** The simulation of ten soldiers runs about twenty times faster than real time on one desktop core. Should a phone be too slow, `match/` and `ai/` are the parts to port, and they have no visual dependencies.
- **Generated art.** No artist and no licensed asset packs were available, so modelling is code. It keeps every asset original, consistent and repeatable.
- **No planar reflection.** Rendering a level twice is the most expensive thing one can do on a phone, and wet ground and water already reflect the probes and the lamps. The decision is open for a single mirror-like hero surface.
- **No physics bodies for infected.** Two dozen of them cost about as much as two soldiers.
