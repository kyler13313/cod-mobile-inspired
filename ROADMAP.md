# Roadmap

State of 2027-01-02. "Done" means built and checked as described in [TESTING.md](TESTING.md); nothing has been checked on a phone yet.

| Phase | State | What exists | What is missing |
|---|---|---|---|
| 1 Foundation | done | Engine decision, research, architecture, toolchain script, Android export | |
| 2 Visual vertical slice | done | Art pipeline, baked light, Coldharbor, soldier, first weapons, effects, HUD | |
| 3 Gameplay | done, needs a phone | Movement and weapon state machines, touch controls with three presets and a layout editor, loadouts, match framework | Feel on glass: sensitivity curves, button sizes, aim assist strength |
| 4 Bots | done | Senses, memory, utility plans, six personalities, four levels, slow adaptation | Jumping and climbing by bots |
| 5 Local multiplayer | done, needs phones | Hosting, discovery, codes, prediction, lag compensation, bot hand-over, return after a drop, host takeover. Tested with several processes on one machine | Real Wi-Fi and hotspots |
| 6 Zombies | done | Rounds, doors, power, perks, wall weapons, supply cache, 7 kinds of infected with two bosses among them, a secret in six steps, revive, co-op | Second Zombies level |
| 7 Content | under way | 3 levels with breakable windows, 12 weapons, 13 attachments, 7 finishes, 6 modes, 18 papers to find | See below |
| 8 Online | built, not hosted | Hub, queue, tickets, match servers, progress sync. Tested with real processes on one machine | A rented server, a domain with TLS, tests over the internet, store accounts |
| 9 Polish and release | under way | Sounds, announcer, menus, three graphics presets | Measurements on phones, release signing, store listing |

## Next
1. First session on real phones: start, frame times, heat, touch feel, two phones on one hotspot. Everything below depends on what that shows.
2. Tune presets, aim assist and button layout with those results.
3. Put the hub on a small server and play over mobile data.

## Content, in this order
The aim of the directive is 50 weapons and 15 levels. They come in stages, and each stage is finished before the next begins.

| Stage | Weapons | Levels |
|---|---|---|
| Now | 12 | 3 |
| A | 18: one more of each main class with its own handling | 5: a carrier deck at night, a city block after an evacuation |
| B | 30 | 8: metro, desert airfield, second Zombies level |
| C | 50 | 15 |

Computing is not the bottleneck: a weapon bakes in a few minutes, a level in 30 to 60. Both are single scripts (`art/weapons.py`, `art/maps/<name>.py`) plus one table entry. The work is in the design, the inspection and the play test of each one.

## Ideas that wait
- Planar reflection for a single hero surface on the High preset.
- Streaming of level parts, once a level is larger than what a mid-range phone can hold. The three levels so far fit as a whole.
- Killcam and replays: the snapshots already contain what they need.
