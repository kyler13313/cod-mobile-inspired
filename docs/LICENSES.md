# Licences

Everything drawn, modelled or heard in Iron Vesper comes from the scripts in `art/`, with the following outside sources. None of them comes from Call of Duty or another game.

## Shipped inside the game

| What | Used for | Licence | Where from |
|---|---|---|---|
| Human base mesh and bone weights of MPFB 2 / MakeHuman | Bodies under the uniforms, hands, the infected | CC0 1.0 (the assets; only the add-on's program code is GPL, and none of it is shipped) | github.com/makehumancommunity/mpfb2, `LICENSE.ASSETS.md` |
| Animation clips of Mesh2Motion | Starting material for part of the body animations (`art/anims.py`) | CC0 1.0 (the app's code is MIT, not shipped) | github.com/Mesh2Motion/mesh2motion-app, `LICENSE-CC0.MD` |
| Barlow typeface | All interface text, level signs | SIL Open Font License 1.1, text in `game/assets/fonts/OFL.txt` | fonts.google.com/specimen/Barlow |
| Godot Engine 4.7.2 | Engine | MIT; its text and its list of libraries stand under Settings › About › Licences | godotengine.org/license |
| Typefaces in the pictures of the papers: Special Elite, Permanent Marker (pictures only, the fonts are not shipped) | `art/papers.py` | Apache 2.0 | fonts.google.com |
| Typefaces in the pictures of the papers: Caveat, Courier Prime (pictures only) | `art/papers.py` | SIL Open Font License 1.1 | fonts.google.com |
| Recordings of gunshots (pack "Gunshots": 22 Pistol, 22 Magnum, Black Powder, Unknown), reloads, splashes, squishes, twigs: `art/rec/{gunshot,reload,splash,squish,twig_snap}*` | Raw material for weapon, hit and step sounds in `art/audio.py`; cut, layered and retuned for fictional weapons | CC0 1.0 | authors on opengameart.org, by way of the npm package `game-sound-effects` 0.2.6, whose `more-sounds.json` names each file's origin |
| Recordings of footsteps and impacts: `art/rec/{footstep,impact}*` | The same | CC0 1.0 | Kenney (kenney.nl), packs Impact Sounds and RPG Audio, by way of the same package |
| Announcer recordings | Voice lines | Made with the Kokoro speech model (Apache 2.0) through `kokoro-onnx` (MIT); the recordings are output of the model, not the model itself | github.com/thewh1teagle/kokoro-onnx |

## Used only while building

Blender as a Python module (GPL; its output is free of it), NumPy, SciPy, Pillow, soundfile (BSD and similar). They are not part of the game.

## Duties when publishing

1. Keep `OFL.txt` next to the font.
2. Keep the page Settings › About › Licences: it shows Godot's licence, its third-party list and Barlow's licence.
3. Nothing else has to be credited. MakeHuman and Mesh2Motion are named in the credits out of courtesy.

Names, emblems, factions, weapons, levels and sounds are original. Weapons are fictional props: silhouettes, mechanisms and markings belong to no real product.
