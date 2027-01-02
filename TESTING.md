# Testing

A feature counts as done when it was run, not when it was written. This page says what runs by itself, what was looked at, and what somebody with a phone still has to do.

**Nothing here was done on a phone yet.** Every result below comes from one computer without a graphics card.

## Automated checks
```bash
godot --headless --path game --import                                     # first
godot --headless --path game --script res://tests/parse.gd                # every script, scene and shader loads
godot --headless --path game res://tests/run.tscn                         # everything in the table marked with •
godot --headless --path game res://tests/run.tscn -- units guns           # single groups
godot --headless --path game res://tests/run.tscn -- map=frostline marks tdm dom snd ffa gun    # bots on a real level
godot --headless --path game res://tests/run.tscn -- map=sublevel9 doors zombies
python3 art/check.py ; python3 art/check.py levels                        # models, then the parts of the levels
```

| Group | What it proves |
|---|---|
| • units | Commands and join codes survive being packed, wrong codes are refused, broken loadouts and names are repaired, a damaged save falls back to its copy, two copies of a profile merge without loss |
| • moves | Walk, sprint, tactical sprint, slide, crouch, prone, jump, climb, lean; forbidden combinations stay impossible; the same commands always lead to the same place |
| • guns | Time to kill, headshots, reload, switching, recoil, walls, grenades, melee, and hits judged by what the shooter saw |
| • tdm, dom, snd, ffa, gun | A whole match between bots reaches a result, with real fights and every kind of movement |
| • zombies | Rounds advance with a co-op squad of bots, several infected at once, spread out instead of in a line |
| • rules | Doors, power, perks, wall weapons, supply cache, going down, revival, every step of the secret with its boss; carrying, planting and defusing; capturing; ties |
| • net | Three real programs on one computer: finding the host, joining late through a connection that loses and delays packets, same picture everywhere, coming back to the same seat, taking over when the host is killed or leaves, co-op Zombies |
| • online | Six real programs: hub, match server, players. Sign-in, queue, tickets, return after a drop, progress on a second device, a crashed server |
| marks | On a real level every flag, bomb site, overlook and spawn point can be walked to |
| doors | In Zombies, closed doors really cut rooms off, open ones lead everywhere |
| bench | Processor time of the simulation |

### Results
@@RESULTS@@

## Walk-throughs of the real interface
They press real buttons with synthetic fingers, check what happens and take pictures. A failed step ends the run with an error.
```bash
godot --path game --fixed-fps 10 res://tests/tour.tscn -- OUT @menus
godot --path game --fixed-fps 10 res://tests/tour.tscn -- OUT --auto=ffa:coldharbor @match
godot --path game --fixed-fps 30 res://tests/tour.tscn -- OUT --auto=tdm:coldharbor @touch
```
| Tour | Checks |
|---|---|
| menus | Every page opens and closes: play, local, host, lobby, switching sides, online, armory, settings, the layout editor with its three presets, about |
| match | Start, scoreboard, pause, end, results with experience and unlocks, next match |
| touch | One finger walks while a second looks and a third fires; lifting one does not disturb the others |

On a machine without a graphics card, Mesa's software Vulkan driver does: `VK_ICD_FILENAMES=…/lvp_icd.json xvfb-run -a godot --path game …`. Expect seconds per picture.

## Cost of a picture
Measured in the engine on the High preset. Draw calls and triangles are the same on a phone; the time they take is not, so there are no frame rates here.

@@COST@@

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
| 15 | Headphones | Steps and shots come from the right side, the announcer is understandable, nothing crackles |

## Online setups that were tested
| Setup | Result |
|---|---|
| Hub, match server and three players, six programs on one computer, 2027-01-01 | works |
| Anything over the internet | **not tested, must not be called working** |

Before calling more than that working: put the hub on a rented server ([docs/ONLINE.md](docs/ONLINE.md)), play from two phones on different mobile networks for half an hour, then add the setup to this table.
