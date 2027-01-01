# Gameplay research

## Limits of this research
- **No gameplay video was watched.** The build machine cannot reach video sites, and nothing here claims otherwise.
- Most web pages were also unreachable. Findings come from search-result excerpts of the sources listed, so numbers marked *(excerpt)* were
  read in an excerpt, not checked in the full article. Anything marked *(ours)* is our own design choice, not a researched fact.

## Findings and what we do about them

| Topic | Finding | Our decision |
|---|---|---|
| Map flow | Treyarch describes two side lanes plus a centre lane linking both spawns; pros call three lanes essential *(excerpt)* | Every multiplayer map is three lanes with a unique landmark per lane. First contact 5-7 s after spawn *(ours)* |
| Lane control | Official guides advise holding two of three lanes *(excerpt)* | Each lane has at least two cross-connections so a held lane can be flanked |
| Spawns | Older titles used fixed points scored by where enemies are; newer "squad spawns" drop you near teammates and are widely disliked; the top complaint is spawning in an enemy's sight *(excerpt)* | Fixed points, scored by enemy distance, enemy line of sight, recent deaths and ally proximity. Line of sight is a near-veto |
| Time to kill | CoD Mobile rifles are listed around 0.15-0.25 s *(excerpt, poorly documented)*; Black Ops 6 was reported as one of the slowest in the series | 100 health, rifles 0.28-0.40 s *(ours)*: slower, because thumbs are slower than a mouse |
| Touch controls | CoD Mobile has an advanced mode with separate hip-fire, fully movable HUD, toggle/hold ADS *(excerpt)* | Floating stick, drag-to-look that also works from the fire button, full HUD editor, presets for two thumbs, four-finger claw and left-handed |
| Zombies scaling | 150 health, +100 a round to round 9, then x1.1 a round; 24 alive at once *(excerpt, community measured)* | Our own curve with the same shape: gentle linear start, then compounding. Alive cap depends on device tier |
| Why bots feel good | Bungie's 2002 talk: intelligible, interactive, unpredictable; "real" perception with no cheating; intent is communicated *(excerpt)* | Bots only act on what they saw, heard or were told. Behaviour is readable: they call out, hesitate, retreat when hurt |
| Believability | Players enjoy bots that resemble people, surprise them and sometimes make mistakes; bots trained on human play were preferred to scripted ones *(excerpts, several papers)* | Six personalities, aim error that settles over time, reaction delay, memory that fades, overshoot on target switches |
| Weapon feel | GDC notes list camera shake, kick, firing pattern and vibration as the parts of weapon feel; Destiny's "combat corridor" keeps the screen centre clear *(excerpt)* | Spring-driven kick separate from aim recoil, sound in layers, reload motion kept low and to the side of the crosshair |
| LAN on Android | Android 17 blocks local network for apps targeting SDK 37; apps below that keep access | Target SDK 36 |

## Sources
- [Xbox Wire: how Treyarch crafts multiplayer maps](https://news.xbox.com/en-us/2025/10/27/how-treyarch-crafts-multiplayer-maps-call-of-duty-black-ops-7/)
- [GamesRadar: how to build a great CoD map, according to pros](https://www.gamesradar.com/how-to-build-a-great-call-of-duty-multiplayer-map-according-to-the-players-that-know-the-game-best)
- [Official Black Ops 6 map guide: Fringe](https://www.callofduty.com/guides/blackops6/multiplayer-maps/call-of-duty-guides-black-ops-6-multiplayer-map-guide-fringe.html)
- [PC Gamer: spawn problems in Black Ops 6](https://www.pcgamer.com/games/call-of-duty/black-ops-6-spawns-are-even-worse-than-usual)
- [Upcomer: squad spawns explained](https://upcomer.com/are-there-squad-spawns-in-modern-warfare-2-multiplayer/)
- [Jack Hanke: the math of CoD Zombies](https://jackhanke.github.io/posts/zombies) and [Zombie charts](https://callofdutyzombies.com/topic/137395-zombie-charts)
- [Bungie, GDC 2002: The Illusion of Intelligence](https://halo.bungie.org/misc/gdc.2002.haloai/talk.html?page=2)
- [Believable FPS bots, ICE bot paper](https://ice.ci.ritsumei.ac.jp/%7Eruck/PAP/jsst09-hirono.pdf), [BotPrize overview](https://www.wikipedia.org/wiki/Computer_game_bot_Turing_test)
- [Activision: CoD Mobile controls](https://blog.activision.com/call-of-duty/2019-10/Getting-a-Grip-on-the-Call-of-Duty-Mobile-Controls)
- [GDC 2024 weapon feel notes](https://media.gdcvault.com/gdc2024/Slides/GDC+slide+presentations/Mattson_Derek_ASecondShot_Notes.pdf), [FPS animation tips](https://cgcookie.com/lessons/general-tips-for-any-fps-animation)
- [Android local network permission](https://developer.android.com/privacy-and-security/local-network-permission)
- [Unity licence activation](https://docs.unity3d.com/Manual/LicenseActivationMethods.html), [Godot renderers](https://docs.godotengine.org/en/4.7/tutorials/rendering/renderers.html)
