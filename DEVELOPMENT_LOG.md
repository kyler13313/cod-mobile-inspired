# Development log

Newest first. Decisions with their reasons; the details are in the commits.

## 2027-01-02: things one could look through, papers to collect
- **Three screenshots from the first phone.** An aircraft with a black hole for a nose, a container floating above another, doors with a gap through to the other side. All three were one kind of fault: the game does not draw the back of a surface, and there the back was what one saw. The aircraft's whole outer skin faced inwards, and what looked like its side was the inner lining. The container stood where it should, but had no underside, so the sky showed through it. Behind the doors there was nothing.
- **The old check could not see it.** It looks for closed parts that are inside out; a skin with a door in it is open. `check.py holes` stands where soldiers stand, looks 500 ways and counts the backs it meets. It named the aircraft and the containers first, then two nobody had reported: the canvas of the truck and both shells of the great dish.
- **Papers could be collected all along, and nobody could know.** The button said READ, the page said "Put it back". It says COLLECT now, the page says that it was added, and the collection also opens from the pause menu.
- **One press of Android's back button did two things** in a page opened during a match: it closed the page and the pause menu under it.

## 2027-01-02: real sounds, enemies with eyes only in front, leaning
- **Guns that went "ding".** The owner heard it at once. Two causes: the hit marker was a small bell, struck on every hit, and the shots were computed noise that swelled where a real shot snaps. Shots, reloads, steps and impacts are now built from free recordings: a real crack, the same kind of shot slowed down as its body, a short push, and the echo of the place. Six takes per gun, eight per ground, never the same one twice in a row. Hits knock instead of ringing.
- **Enemies knew too much.** They saw 83 degrees to each side, heard steps through walls nearly to the metre, and looked at every position a teammate called out, so they stood facing the corner. Now they see 45 degrees to each side like a player, hear steps behind them only when somebody runs, guess the place of a sound roughly, and need a moment before they turn, at the speed of a person. Radio calls send them somewhere but do not turn their eyes. Test group `sense` holds that.
- **Leaning existed and nobody found it.** Two small buttons to hold with the thumb that walks. They are larger, a tap is enough, the head comes out 60 cm instead of 42, and aiming beside an edge leans by itself (can be turned off). Others now see it too: before, only the place to hit moved. The camera used to tip the wrong way.
- **Shots feel heavier.** The picture jumps out and tips a little per shot, the weapon comes back harder and the aim settles sooner, vibration follows the size of the gun. Camera shake turns it down.

## 2027-01-02: new logo
The four-point star looked like everybody's sparkle icon. The owner picked a cut plate out of four sketches: leaning steel letters, sliced by one glowing slash. `art/brand.py` draws logo and launcher icon from the same code.

## 2027-01-02, morning: effects out of a simulation
- **Smoke that was painted looked painted.** The old effects were four still pictures that grew and faded. `art/vfx.py` now lets hot gas rise, curl and cool in a small 3D fluid simulation and films it: 64 pictures each for explosion, dust, flames and steam. A bullet's dust is counted from 9000 flying grains, because a fluid rounds such a thin jet into a mushroom.
- **Still one draw call.** The films lie on top of each other in one texture array of 6 × 1024², about 8 MB on the phone. Sparks, smoke, blood and tracers of a whole fight go to the graphics chip together; chips, cases and marks take one call each. What a phone shows less of on Low is the number of pieces, not the quality of one.
- **Light from above only.** The films carry shade, heat and opacity separately. The game adds the light of the place, so the same smoke is grey in the port and blue in the Arctic.
- **Effects came late after some minutes.** The engine keeps the four extra numbers of an instance with 11 bits. The time of birth was one of them: after ten minutes of play a flash of 0.05 s could start half a second off. It travels in two parts now and stays exact for hours; `units` checks that.
- **The places do something on their own.** Steam over drains and pipes, sparks out of lamps with a loose contact, rain that bursts on the ground, snow that runs over it, dust in the air of rooms.
- **Small print.** All signs are twice as sharp, and loose sheets, notice boards, the whiteboard and the calendar say something instead of showing grey lines.
- **The camera flew away at very low frame rates.** Found by counting draw calls at 3 frames a second: after a landing, the springs of camera and weapon grew with every step. A weak phone could have met that at 12. One step of the picture is now 0.05 s at most.
- **A walk-through without steps passed.** A wrong file name counted as success. It is an error now.

## 2027-01-02, morning: windows, a roll, fairer bots, papers
- **Bots killed people too fast.** Measured instead of guessed: somebody who ran sideways in front of three bots lived 0.9 s on Regular. Now it is 3.8 s (Recruit 11.3, Hardened 2.1, Veteran 1.1). Three things changed: bullets of bots hurt people less below Veteran, the first shot at a person takes a moment longer, and fewer bots shoot at the same person at once. Test group `fair` keeps the order of the levels. Bots against bots play as before.
- **Windows are parts of the match, not of the picture.** A pane is a body that stops soldiers but not bullets, and host and players agree on how much of it is left. So a shot-out window is open for everybody, also for somebody who joins later.
- **One question for button and jump.** The jump button offers VAULT only when the same function that carries out the jump says yes. In a first version they used different distances, and the button promised jumps that ended on the sill.
- **The roll keeps its speed.** Steering in the air used to brake the leap to walking pace before the ground, and nothing was left to roll with.
- **Papers.** The levels had sheets with grey lines on them. Eighteen of them now say something, and they tell one story across three levels: nine crates, a cat with one and a half ears, and a subject who hums. Picture and transcript come from the same file, so they cannot disagree. `near()` prefers a door unless one looks straight at the paper.
- **Field of view** existed, fifth in a list. It is on top now, wider (60 to 110 degrees), and in the pause menu, where the picture follows at once.
- **A paper in a wall** and one behind a door frame passed the first test and failed in pictures; the test now measures on which side of the surface a sheet lies.
- **Phones without Vulkan.** The fallback renderer passes only whole floating-point formats to shaders, so the packed light of the levels arrived as nonsense. Repacked; both renderers show the same picture.
## 2027-01-02: inside-out parts, light on large props, repeatable walk-throughs
- **A tenth of everything was inside out.** A black air duct led to it: the helpers that sweep a section along a path and turn a profile on a lathe built inward faces whenever the outline was listed in one of its two directions. About 2000 parts in the levels and up to 14 % of a weapon's surface showed their far side from within. Nobody had seen it, because such a part still has the right outline. Fixed in the two helpers, counted by `art/check.py`, and every model and level built again.
- **Light on large props.** A hangar door of six metres kept its baked light in four corners, and all four were buried in the frame: black. Long faces of props are now cut into pieces of two metres. That costs 5 to 8 % more triangles.
- **Menus moved to Frostline's roof.** The glowing dome says more about the game than a dark harbour.
- **A tie in Free-for-All was a victory** for whoever stood first in the list. It is a draw now.
- **Walk-throughs that anyone can repeat.** `tests/tours` press the real buttons: every menu, a whole match, three fingers at once. A bot can play with the player's own controls, so a real fight can be watched through the player's eyes.
- **The setup script** was run on an empty home directory for the parts that build and export the game. Its `art` part was not repeated from zero.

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
