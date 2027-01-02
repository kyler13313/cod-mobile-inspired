# Development log

Newest first. Decisions with their reasons; the details are in the commits.

## 2027-01-02: inside-out parts, light on large props, repeatable walk-throughs
- **A tenth of everything was inside out.** A black air duct led to it: the helpers that sweep a section along a path and turn a profile on a lathe built inward faces whenever the outline was listed in one of its two directions. About 2000 parts in the levels and up to 14 % of a weapon's surface showed their far side from within. Nobody had seen it, because such a part still has the right outline. Fixed in the two helpers, counted by `art/check.py`, and every model and level built again.
- **Light on large props.** A hangar door of six metres kept its baked light in four corners, and all four were buried in the frame: black. Long faces of props are now cut into pieces of two metres. That costs 5 to 8 % more triangles.
- **Menus moved to Frostline's roof.** The glowing dome says more about the game than a dark harbour.
- **A tie in Free-for-All was a victory** for whoever stood first in the list. It is a draw now.
- **Walk-throughs that anyone can repeat.** `tests/tours` press the real buttons: every menu, a whole match, three fingers at once. A bot can play with the player's own controls, so a real fight can be watched through the player's eyes.
- **The setup script was proven** on an empty home directory instead of assumed to work.

## 2027-01-01, night: Frostline, clean light, documents
- **Second multiplayer level.** Frostline is a radar station on the ice: long views outside, tight rooms inside, a glowing radar dome as the landmark. It needed a snow surface that settles on everything open to the sky, including props, so the openness that the light bake already knew is now used for snow as well as rain.
- **A bake fault in every level.** Blender starts with a cube, a lamp and a camera, and all three were part of every light bake so far: a black square in the middle and a white light nobody had placed. Removed; all levels baked again. Coldharbor's yard got a real light tower in its place.
- **Bots could not enter Coldharbor's upper floor.** The walkable surface kept 45 cm from walls, more than the doors allowed. It now has cells of 10 cm and keeps 40 cm. A new test walks to every flag, bomb site, overlook and spawn point, because a cut-off room is invisible in normal matches.
- **Gloves.** What a player sees all the time was the weakest model. The hands got armour, seams and leather palms, the sleeves a hem. On the way it turned out that the knuckle guards had been on the palms of every soldier.
- **Measuring instead of trusting.** `art/check.py` inspects every exported model.

## 2027-01-01, evening: Zombies level, sound, online
- Sublevel 9 with doors that really block the way: the level is baked with closed doors, and each door carries a patch of floor for the navigation that is switched on when it opens.
- All sounds are synthesised, the announcer is a speech model with a free licence. Nobody has listened yet.
- Online play runs through an own hub that starts match servers from the same code as a hosting phone. Reason: no subscription, nothing to unlearn between LAN and online, and it can be tested here. Testing with real processes found a hole that let tickets be used twice, lost seats after a reconnect and progress that was not stored.
- When the host vanishes, a new one takes over after 14 s instead of 23 s: ENet's default patience was too long.

## 2027-01-01, day: from simulation to picture
- The match simulation knows nothing of pictures, sound or sockets. That is why tests can play whole matches in seconds, and why the same code runs on phones and servers.
- Light is baked in Blender Cycles, because Godot's own baker needs a graphics card that this machine does not have. The game reads it with its own shaders, which also allowed normal maps and highlights from baked light.
- All soldiers share one skeleton; the arms are solved onto the weapon, so one set of clips fits every weapon.
- No planar reflection: drawing a level twice costs more on a phone than wet ground gains from it.

## 2026-12-31: foundation
- Godot 4.7.2, because it is the only one of the three candidates that can be installed, run and therefore tested here ([docs/ENGINE_DECISION.md](docs/ENGINE_DECISION.md)).
- Art as code, because neither an artist nor licensed packs were available. It keeps everything original and repeatable.
- Ten names were weighed; IRON VESPER won ([docs/IDENTITY.md](docs/IDENTITY.md)).
