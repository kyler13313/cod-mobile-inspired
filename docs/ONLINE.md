# Online play

## Options compared

| | Own hub and match servers (chosen) | Nakama, self-hosted | Epic Online Services | Google Play Games | Photon Fusion |
|---|---|---|---|---|---|
| Cost | One small server | One server plus a database | Free, according to Epic | n/a | Free to 100 people at once, then from about 125 USD a month [1] |
| Matchmaking, sessions | Written here, about 220 lines | Built in | Built in | Real-time multiplayer was switched off on 31 March 2020 [2] | Built in |
| Who simulates the match | Dedicated server, same code as a phone host | Needs a separate game server | A player's device, peer to peer | n/a | A player's device or own servers |
| Godot on Android | Works today, no plug-in | Official client in GDScript [3] | Unofficial plug-ins; arm64 listed, needs a Gradle build [4] | n/a | GDExtension, marked as preview in 2026 [5] |
| Cheating | Server decides hits, speed and score | Depends on the game server | Host can cheat | n/a | Host can cheat |
| Dependence on a vendor | None | Low, open source | Medium | n/a | High |

Read from search results, not tried out: [1] [third-party price overview](https://crux.supercraft.host/blog/photon-fusion-pricing-2026/) and [Photon](https://doc.photonengine.com/photon/current/pricing),
[2] [XDA](https://www.xda-developers.com/google-ending-support-real-time-turn-based-multiplayer-api-play-games-services/), [3] [nakama-godot](https://github.com/heroiclabs/nakama-godot),
[4] [EOSG](https://3ddelano.github.io/epic-online-services-godot), [Epic](https://onlineservices.epicgames.com/en-US/services-games), [5] [Godot asset store](https://store.godotengine.org/asset/photon/photon-fusion/). Prices change; check before deciding.

**Recommendation: keep the own hub for now.** It reuses the match code that phones already run, nothing in the app depends on a vendor, and it can be tested on any computer.
Move accounts and matchmaking to Nakama when there are more than a few hundred people at once or when people want friends lists and sign-in on a new phone. Only `net/hub.gd` and `net/online.gd` would change; the match does not know how its players were found.

## How it works

```
phone ──ws──► hub (27650/tcp) ──starts──► match server 1 (27700/udp)
  │            accounts, queue            match server 2 (27701/udp) …
  └───────────── match traffic ──udp────► the one it was sent to
```

1. The phone opens a WebSocket to the hub and says which version and game data it has. Different versions are turned away.
2. Progress is exchanged and merged: experience is counted per device and only ever grows, so an offline phone and the server copy can be joined without losing or doubling anything. Loadouts follow the copy that was edited last.
3. Choosing a mode puts the player in a queue. Free seats in running matches are filled first. Someone alone waits at most five seconds, then gets a match with bots, which real players replace as they arrive.
4. The hub gives the match server a ticket and the phone the same ticket. It works once and for 45 seconds. Somebody who drops out gets back in through the secret key of their seat.
5. A match server without people goes idle after 40 seconds. If one crashes, the hub starts it again and players see a clear message.

## Running a server

Any Linux machine with an open TCP port 27650 and UDP ports 27700 upwards. Measured on a 2.8 GHz Xeon: a match of ten soldiers takes about a tenth of one core and 175 MB, the hub about one percent and 140 MB.

```bash
# from the source folder
godot --headless --path game -- --hub --public=YOUR.PUBLIC.IP --servers=4
# or as a stand-alone program
godot --headless --path game --export-release Server ../build/server/iron-vesper-server.x86_64
./iron-vesper-server.x86_64 --headless -- --hub --public=YOUR.PUBLIC.IP --servers=4
```

Players enter the address once under **Online**. Progress is stored in the server's user folder (`~/.local/share/godot/app_userdata/Iron Vesper/accounts`); back it up.

For a public server put a reverse proxy with a certificate in front of port 27650 and let players enter `wss://your.domain`, because the account key travels over this connection. Add the proxy's connection limit per address as well.

## What was tested, and what was not
`godot --headless --path game res://tests/run.tscn -- online` starts a real hub, its match server and three players as six separate programs on one computer and checks:
sign-in, a lone player's match with bots, a second player joining it, refusal without a ticket, returning after a dropped connection, progress on a second device, waiting for a free server, a crashed match server, and a clean stop.

The stand-alone program was exported and run on 2027-01-02: two players signed in, queued and met in one match on it. It is 145 MB, because the export leaves pictures out.

**Not tested:** a server on the internet, phones on mobile data, `wss://` through a proxy, more than three players, and long running time. Nobody operates a public server yet, so the Online page stays empty until somebody enters an address.

## Known limits
- Progress is reported by the phone. A modified app can claim any level; levels only unlock items that are available to everybody.
- The account is a random key on the phone. Deleting the app's data deletes access to it.
- One hub process, one machine. Several machines need a hub that starts servers remotely.
