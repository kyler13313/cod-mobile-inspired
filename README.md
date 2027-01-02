# Iron Vesper

An original first-person shooter for Android phones: dark, modern-day military, six modes, bots that think for themselves, and matches with friends over Wi-Fi without any server.

Everything in it is made for this project. Levels, weapons, soldiers, infected, sounds and interface come out of the scripts in `art/`; weapons are fictional props. It uses nothing from Call of Duty or any other game. The few outside sources are listed in [docs/LICENSES.md](docs/LICENSES.md).

![A fight on Frostline, Medium preset](docs/img/fight.webp)
![Frostline](docs/img/frostline.webp)
![Coldharbor](docs/img/coldharbor.webp)
![Sublevel 9](docs/img/sublevel9.webp)

Version 0.3.1, 288 MB, Android 7 or newer, 64-bit. How to install it: [below](#install-the-apk).

## What is in the game
| | |
|---|---|
| Modes | Team Deathmatch, Domination, Search & Destroy, Free-for-All, Gun Game, Zombies |
| Levels | **Coldharbor** (container port, rain), **Frostline** (Arctic radar station, snow), **Sublevel 9** (flooded research level, Zombies only) |
| Weapons | 11 to choose from in 8 classes, 1 prototype found only in Zombies, 13 attachments, 7 finishes, 4 pieces of equipment |
| Movement | Walk, sprint, tactical sprint, slide, crouch, prone, jump, climb, lean around corners (by button, or by itself when aiming at an edge), rest the weapon on cover, reload while running |
| Windows | Shots crack a pane, then it bursts and the shards stay on the floor. Jump at a window, whole or broken, and you go through it and roll on the other side |
| Effects | Explosions, smoke, dust, steam and flames are films out of a fluid simulation. Every surface answers a bullet in its own way, chips bounce and stay, soldiers breathe in the cold, steps throw up snow and water |
| Papers | 18 notes, logs and posters with a story of their own lie around the levels. Walk up, tap **COLLECT**; **Papers** in the main menu and the pause menu keeps them to read again and says how many are left. All of them together open a weapon finish |
| Bots | Six personalities, four levels, and a director that slowly fits them to the players |
| Together | One phone hosts for the others on the same Wi-Fi or its own hotspot. Bots fill empty seats and hand them over. If the host disappears, another phone carries on |
| Online | Own hub and match servers, ready to be put on a rented machine ([docs/ONLINE.md](docs/ONLINE.md)) |

What has been tested, and how, is in [TESTING.md](TESTING.md). **So far one phone has run it**, and only screenshots came back from there; that and everything else that is missing or wrong is in [KNOWN_ISSUES.md](KNOWN_ISSUES.md).

## Install the APK
1. Download [iron-vesper.apk](https://github.com/kyler13313/cod-mobile-inspired/raw/main/apk/iron-vesper.apk) with the phone, or from the [Releases](../../releases) once a version is published there. GitHub limits how often the first link can be used per month; a release has no such limit.
2. Open it and allow installs from that source when asked. The build is signed with a test key, so Play Protect may ask once more.
   On a Samsung phone, Auto Blocker stops every app that is not from the Play Store or Galaxy Store. Turn it off under Settings › Security and privacy › Auto Blocker, install, and turn it on again. This comes back with each update.
3. The first start picks the graphics preset for the phone. It can be changed under Settings › Graphics, where the field of view stands at the top (60 to 110 degrees; also in the pause menu).

To play together: **Local › Host a game** on one phone, **Local** on the others. If the game does not appear in the list, type the code from the host's lobby.

## Build it yourself
On Ubuntu 24.04:
```bash
tools/setup_env.sh                                   # Godot 4.7.2, export templates, Android SDK; with "art" also Blender as a module
godot --headless --path game --import                # first time, and after adding files
godot --headless --path game res://tests/run.tscn    # automated checks
godot --headless --path game --export-debug Android ../build/iron-vesper.apk
```
To get the source without the finished app, clone with `GIT_LFS_SKIP_SMUDGE=1 git clone …`.

No Android Studio and no Gradle are needed. To change the art, run `tools/setup_env.sh art` and see [ASSET_PIPELINE.md](ASSET_PIPELINE.md). For a version with your own signature, see [docs/RELEASE.md](docs/RELEASE.md).

On a computer the game also runs directly: `godot --path game`. Keys: WASD and mouse, Shift sprint, C crouch or slide, Z prone, Space jump, Q and E lean, R reload, F use, 1 and 2 weapons, G and T equipment, V melee, I inspect, Tab scores.

## Documents
| | |
|---|---|
| [ROADMAP.md](ROADMAP.md) | Phases, what is done, what comes next |
| [GAME_ARCHITECTURE.md](GAME_ARCHITECTURE.md) | How the program is built |
| [ASSET_PIPELINE.md](ASSET_PIPELINE.md), [docs/ASSET_CHECKLIST.md](docs/ASSET_CHECKLIST.md) | How art and sound are made and inspected |
| [TESTING.md](TESTING.md), [KNOWN_ISSUES.md](KNOWN_ISSUES.md) | Checks, results, limits |
| [DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md) | Decisions and what they were based on |
| [docs/ENGINE_DECISION.md](docs/ENGINE_DECISION.md), [docs/RESEARCH.md](docs/RESEARCH.md), [docs/IDENTITY.md](docs/IDENTITY.md), [docs/ONLINE.md](docs/ONLINE.md) | Engine choice, research, name and look, online play |
