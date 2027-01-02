# Known issues and limits

State of 2027-01-02.

## Not tested, and why
| What | Why | What was done instead |
|---|---|---|
| Most things on a physical phone: heat, memory, touch feel, vibration, long play. One phone ran Coldharbor with 60 fps on three screenshots | No device is attached to the build machine, and it has no hardware virtualisation for an emulator | The exported contents were run with Godot's Linux player of the same version and the same renderer; APK structure, signature, alignment and manifest were checked with Google's tools |
| Real Wi-Fi, hotspots, routers that isolate devices | One machine | Several real processes over the network stack, with a relay that loses and delays packets |
| Online play over the internet, TLS, more than three people | Needs a rented server | Hub, match servers and clients as real processes on one machine |
| How anything sounds | The build machine has no ears | Levels, spectra and lengths were measured and compared with the recordings; nothing clips |
| Frame rates | The build machine draws without a graphics card | Draw calls and triangles per view are counted, see [TESTING.md](TESTING.md) |

Video research was not possible: video sites are blocked on the build machine. [docs/RESEARCH.md](docs/RESEARCH.md) rests on written sources and says so.

## Limits by design
- The Mobile renderer has no screen-space reflections or ambient occlusion. Reflections come from probes, occlusion is baked.
- Phones without Vulkan get Godot's Compatibility renderer. Colours and light were compared and match; edge smoothing is missing on Low there, and halos around lamps look slightly different.
- Graphics preset changes inside a match apply fully from the next match on.
- Bots do not jump, climb or go through windows, but they shoot through them and notice less behind glass. Every important place can be reached on foot, and a test proves it.
- People on different versions of the game cannot play together; they get a message that says so.
- A hosting phone must keep the game in the foreground. Android pauses it otherwise, and after about fourteen seconds another phone takes over.

## Open
| Issue | Effect | Plan |
|---|---|---|
| Seen from outside, a rolling soldier keeps the weapon level, and gets up quickly at the end | Looks stiff for a third of a second | Let the arms follow the clip during the roll |
| Smoke meets walls and floors with a visible edge | Shows when a cloud stands in a corner | Read the depth buffer on the High preset |
| Muzzle flashes do not light up smoke | Only surfaces and weapons answer to the flash | Give smoke the nearest short light |
| Glass walls and display cases that are not windows do not break | Bullets leave a mark only | Register them as windows, as in `mapkit.window` |
| Some windows have a desk right behind them | The button offers no VAULT from that side | Move the furniture with the next light bake |
| "Invalid polygon data" in the log when a teammate stands exactly beside the camera | None to be seen: the name marker is far outside the picture then | Skip markers outside the picture in `ui/hud/tags.gd` |
| The build is signed with a test key | Cannot go to a store, Play Protect may warn | Create a key of your own, see [docs/RELEASE.md](docs/RELEASE.md) |
| APK of almost 240 MB | Long download | Move the normal maps of the levels to a smaller format, split by texture type in an app bundle |
| Godot reports a few leaked objects when it quits | None while playing | Look into it with the next engine update |
