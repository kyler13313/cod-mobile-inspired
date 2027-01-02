# Testing

A feature counts as done when it was run, not when it was written. This page says what runs by itself, what was looked at, and what somebody with a phone still has to do.

**One phone so far.** On 2027-01-02 the owner played Coldharbor on theirs; three screenshots show a running match with 60 fps on the counter. Model, heat and longer play are not known. Every result below comes from one computer without a graphics card.

## Automated checks
```bash
godot --headless --path game --import                                     # first
godot --headless --path game --script res://tests/parse.gd                # every script, scene and shader loads
godot --headless --path game res://tests/run.tscn                         # everything in the table marked with •
godot --headless --path game res://tests/run.tscn -- units guns           # single groups
godot --headless --path game res://tests/run.tscn -- map=frostline marks tdm dom snd ffa gun    # bots on a real level
godot --headless --path game res://tests/run.tscn -- map=sublevel9 doors zombies
python3 art/check.py ; python3 art/check.py levels                        # models, then the parts of the levels
/opt/bpy/bin/python art/check.py holes                                    # what can be looked through from where soldiers stand
```

| Group | What it proves |
|---|---|
| • units | Effects start on time after hours of play. Commands and join codes survive being packed, wrong codes are refused, broken loadouts and names are repaired, a damaged save falls back to its copy, two copies of a profile merge without loss |
| • moves | Walk, sprint, tactical sprint, slide, crouch, prone, jump, climb, lean; forbidden combinations stay impossible; the same commands always lead to the same place |
| • guns | Time to kill, headshots, reload, switching, recoil, walls, grenades, melee, and hits judged by what the shooter saw |
| • tdm, dom, snd, ffa, gun | A whole match between bots reaches a result, with real fights and every kind of movement |
| • zombies | Rounds advance with a co-op squad of bots, several infected at once, spread out instead of in a line |
| • rules | Doors, power, perks, wall weapons, supply cache, going down, revival, every step of the secret with its boss; carrying, planting and defusing; capturing; ties |
| • net | Three real programs on one computer: finding the host, joining late through a connection that loses and delays packets, same picture everywhere, coming back to the same seat, taking over when the host is killed or leaves, co-op Zombies |
| • online | Six real programs: hub, match server, players. Sign-in, queue, tickets, return after a drop, progress on a second device, a crashed server |
| marks | On a real level every flag, bomb site, overlook and spawn point can be walked to |
| doors | In Zombies, closed doors really cut rooms off, open ones lead everywhere |
| fair | How long a person who runs sideways and never shoots survives three bots, for each of the four levels of difficulty |
| • sense | Enemies see only what would be on their own screen, do not hear somebody walking up from behind, turn late and slowly after a shot behind them; leaning finds the open side of a corner |
| papers | Every paper has its picture, lies on a surface and can be read by somebody standing near it |
| glass | On a real level every window cracks at the first shot and opens at the next, and a jump at it, from both sides, ends in a roll on walkable ground |
| bench | Processor time of the simulation |

### Results
Last full run: 2027-01-02, version 0.3.1. Models did not change since 0.2.0, so their part of the last row is from then. Of the walk-throughs, `@menus` was run again, and `@papers` up to the collection in the pause menu; its pictures of the field of view are from 0.2.0.

| Run | Checks | Failed |
|---|---|---|
| units, moves, guns, rules, fair, papers, sense | 177 | 0 |
| bots on the test level: tdm, dom, snd, ffa, gun, zombies | 20 | 0 |
| Frostline: marks, four modes, glass | 48 | 0 |
| Coldharbor: marks, three modes, glass | 80 | 0 |
| Sublevel 9: marks, doors, zombies | 114 | 0 |
| net | 23 | 0 |
| online | 16 | 0 |
| `art/check.py`: 24 models; 3 levels with 26,042 parts | all | 0 |
| `art/check.py holes`: looks that meet the back of something, from where soldiers stand | Coldharbor 0.10 %, Frostline 0.07 %, Sublevel 9 0.03 % (before: 1.02, 0.74, 0.03) | 0 |

`fair` measures seconds until a person who runs sideways and never shoots back goes down in front of three bots: Recruit 14.8, Regular 4.9, Hardened 1.6, Veteran 0.9. Before bots were slowed down it was 1.9, 0.9, 1.3 and 0.9.

## Walk-throughs of the real interface
They press real buttons with synthetic fingers, check what happens and take pictures. A failed step ends the run with an error.
```bash
godot --path game --fixed-fps 10 res://tests/tour.tscn -- OUT @menus
godot --path game --fixed-fps 10 res://tests/tour.tscn -- OUT --auto=ffa:coldharbor @match
godot --path game --fixed-fps 30 res://tests/tour.tscn -- OUT --auto=tdm:coldharbor @touch
godot --path game --fixed-fps 12 res://tests/tour.tscn -- OUT --auto=tdm:coldharbor @lean
godot --path game --fixed-fps 30 res://tests/tour.tscn -- OUT --auto=tdm:frostline @window
godot --path game --fixed-fps 10 res://tests/tour.tscn -- OUT --auto=tdm:coldharbor @papers
godot --path game --fixed-fps 12 res://tests/tour.tscn -- OUT --auto=tdm:coldharbor @effects
godot --path game --fixed-fps 30 res://tests/tour.tscn -- OUT --auto=tdm:coldharbor @auto
```
| Tour | Checks |
|---|---|
| menus | Every page opens and closes: papers, play, local, host, lobby, switching sides, online, armory, settings, the layout editor with its three presets, about |
| match | Start, scoreboard, pause, end, results with experience and unlocks, next match |
| touch | One finger walks while a second looks and a third fires; lifting one does not disturb the others |
| window | Two shots open a window, a jump goes through it and ends in a roll; a second window is whole when somebody jumps through it |
| papers | A paper is offered, collected, counts once, gives points and stands in the collection opened from the pause menu; field of view 60 and 110 |
| effects | Every effect once from the same place, to look at: fire, lightning, blood, explosion, flashbang, gas, smoke, a hit taken, shots at a wall |
| auto | The same match as a bot would play it, with a picture every few seconds |

Use at least 12 frames a second. On a machine without a graphics card, Mesa's software Vulkan driver does: `VK_ICD_FILENAMES=…/lvp_icd.json xvfb-run -a godot --path game …`. Expect seconds per picture.

## Cost of a picture
Counted in a running match, with soldiers, weapon and interface, including shadows. Draw calls and triangles are the same on a phone; the time they take is not, so there are no frame rates here.

| Level and view | Low | Medium | High |
|---|---|---|---|
| Coldharbor, yard with an explosion | 184 calls, 360,000 triangles | 216, 673,000 | 219, 860,000 |
| Frostline, in front of the station | 214, 380,000 | 278, 821,000 | not counted |
| Sublevel 9, first room | 193, 261,000 | 152, 242,000 (other moment) | 195, 313,000 |

Textures of the effects take about 8 MB, those of the signs about 21 MB of graphics memory.

## To be done by hand on a phone
Write down phone, Android version, preset and result. A problem goes to [KNOWN_ISSUES.md](KNOWN_ISSUES.md).

| # | Do this | It is right when |
|---|---|---|
| 1 | Install the APK, start it | The menu appears, sound plays, no black screen; note the seconds |
| 2 | Settings › Graphics | The preset fits the phone: High on fast ones, Low on old ones |
| 3 | Play each mode once against bots | Every match reaches its results page |
| 4 | Turn on *Network and frame display* under Settings › Interface, play ten minutes on each level | The rate stays near the chosen limit; note how warm the phone gets and whether it slows down |
| 5 | Left thumb runs, right thumb looks, a third finger fires and aims | Nothing sticks, nothing is lost |
| 6 | Sprint, then crouch | The soldier slides; firing while sprinting first lowers the weapon from the sprint |
| 7 | Stand at a wall or crate, aim | The weapon rests on it and kicks less |
| 8 | Settings › Controls › Button layout | Buttons can be moved and resized and stay that way after a restart; nothing hides under a camera hole |
| 9 | Switch to another app in the middle of a match and back | The match goes on or is paused, sound comes back |
| 10 | Two phones on one Wi-Fi: **Local › Host** on one, **Local** on the other | The game appears within two seconds; both see the same match |
| 11 | The same over the hotspot of one phone, and with the code instead of the list | As above |
| 12 | Leave with one phone, come back | A bot takes the seat and gives it back with the score |
| 13 | Close the app on the hosting phone | After about fourteen seconds the match goes on without it |
| 14 | Zombies for ten rounds with a friend | Doors, power, perks, revival; find the secret |
| 15 | Run at a window and press jump when the button says VAULT; shoot one out first and do it again | The pane bursts, you land rolling, nothing stutters |
| 16 | Read a paper, put it back | The text is readable on your screen, the match goes on |
| 17 | Pause menu, field of view from end to end | The picture behind the menu follows |
| 18 | Headphones | Steps and shots come from the right side, the announcer is understandable, nothing crackles |

## Online setups that were tested
| Setup | Result |
|---|---|
| Hub, match server and three players, six programs on one computer, 2027-01-02 | works |
| The same, signed in and joined through the buttons of the Online page, 2027-01-02 | works |
| Anything over the internet | **not tested, must not be called working** |

Before calling more than that working: put the hub on a rented server ([docs/ONLINE.md](docs/ONLINE.md)), play from two phones on different mobile networks for half an hour, then add the setup to this table.
