# Engine decision

**Chosen: Godot 4.7.2, Mobile renderer (Vulkan), with automatic fallback to the OpenGL ES 3 Compatibility renderer.**

## What the build machine has (inspected, not assumed)

| Item | Finding |
|---|---|
| OS / CPU / RAM / disk | Ubuntu 24.04, 4 vCPU Xeon 2.8 GHz, 15 GB RAM, 60 GB free |
| GPU | None. Vulkan (lavapipe) and OpenGL (llvmpipe) run in software, so images are correct but frame rates mean nothing |
| KVM | None, so the Android emulator has no hardware acceleration |
| Engines, Blender, Android SDK | None preinstalled |
| JDK | OpenJDK 21 |
| Network | Allowlist: GitHub, PyPI, npm, dl.google.com and similar. Ordinary websites are blocked |

`tools/setup_env.sh` installs everything that was missing.

## Comparison

| | Unity 6 | Unreal 5.7 | Godot 4.7 |
|---|---|---|---|
| Android fidelity ceiling | High (URP) | Highest | Medium-high |
| PBR, lightmaps, probes, HDR bloom on Android | Yes | Yes | Yes, on the Mobile renderer |
| Screen-space reflections / SSAO on Android | URP options | Yes, costly | Not on Mobile renderer (SSR and SSAO are Forward+ only) |
| Animation tooling | Strongest | Strongest | Good: AnimationTree, IK modifiers |
| Networking | Netcode packages | Built-in replication | Built-in ENet + RPC |
| Base APK size | ~20-40 MB | 100 MB+ | 28 MB (measured) |
| Editor footprint | ~10 GB | 60 GB+ | 160 MB |
| Licence on a headless machine | Personal can only be activated through Unity Hub with an account | Epic account needed to download | MIT, none |
| Can be installed and run here | **No** | **No** | **Yes** |

Unity and Unreal were ruled out on facts, not familiarity. Unity's documentation says the Hub is the only way to activate a Personal
licence and that manual/command-line activation does not cover Personal. Unreal needs an authenticated download that is larger than this
disk can hold once built. An engine that cannot be run cannot be tested, and an untested game is what this project must not ship.

## What Godot costs us, and the answer to each

| Limitation | Answer |
|---|---|
| No SSR on mobile | Box-projected reflection probes per room, the sky outside, and highlights of the strongest lamp from the baked light direction on wet ground and water |
| No SSAO on mobile | Ambient occlusion baked into lightmaps and into every hero asset's texture |
| Lightmap baking needs a GPU and the editor | Lighting is baked in Blender Cycles on the CPU and read by the game's own shaders ([GAME_ARCHITECTURE.md](../GAME_ARCHITECTURE.md)) |
| No volumetric fog on mobile | Depth/height fog plus light-cone meshes |
| No hosted backend | Own matchmaking hub that reuses the match server code, see `docs/ONLINE.md` |
| GDScript is slower than C++/C# | AI is time-sliced; hit tests are analytic; no per-frame allocation in hot paths |

4.8.0 had just been tagged; 4.7.2 was preferred because it already had two maintenance releases.

Target SDK stays at **36** on purpose: from Android 17, apps targeting 37 have local-network access blocked until a permission is granted,
which would break LAN play by default.
