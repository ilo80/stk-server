# Architecture

## Goal

This project is a dedicated-server derivative of SuperTuxKart. It keeps wire and simulation compatibility with upstream clients while progressively removing code and data that a server cannot use.

Compatibility comes before size. A smaller package that changes collision geometry, kart dimensions, item placement, scripting, or network checksums is not a valid server package.

## Current boundary

The current milestone uses upstream's `SERVER_ONLY` compile-time path and introduces explicit headless code and runtime-data boundaries.

The runtime package contains:

- startup, physics, item, kart, and network configuration;
- audio descriptor metadata used by headless dummy objects, without encoded audio;
- kart and track XML metadata;
- SPM and B3D meshes used for kart dimensions and collision geometry;
- track scripts, navigation data, library objects, and game-mode models;
- license and attribution files.

It excludes:

- texture and encoded audio content, which is replaced by empty marker files
  so that surface materials resolve exactly as on upstream servers;
- screenshots;
- skins, fonts, translations, GUI layouts, and shaders;
- replays, tutorial definitions, and desktop/mobile packaging resources;
- work-in-progress assets.

The profile is named `headless-compatible-v6`. It is intentionally conservative because server physics still uses parts of Irrlicht's scene and mesh APIs.
It leaves out tracks marked `internal="Y"` (cutscenes, the story-mode
overworld, and the tutorial), which servers never offer to players. Like
`headless-compatible-v5`, it contains an empty marker for every image
and encoded audio file, listed under `media_markers` in the manifest. Material
lookup is path based, so without them no track surface material resolved on
the server. Unlike `headless-compatible-v3`, it does not contain empty `challenges`,
`gui`, `po`, `replay`, `shaders`, `skins`, or `ttf` directories: the file
manager no longer resolves GUI, skin, font, translation, or replay asset
types, and treats challenge and shader directories as optional.

At runtime the server writes its configuration, logs, and player data below
`SUPERTUXKART_SAVEDIR`, plus add-on and user grand prix directories. It does
not create screenshot, replay, or texture-cache directories, and it does not
copy kart icons into player profiles.

The repository no longer ships translation units whose implementations are
wholly disabled by `SERVER_ONLY`, including renderer backends, image codecs,
audio backends, menus, dialogs, widgets, skins, cutscenes, race overlays,
the graphical rescue referee, local input-device implementations, and local
demo, profiling, and tutorial modes. The shared input action enumeration stays
part of the simulation and wire-protocol boundary. Outgoing client connection
and lobby protocols, cameras, font rasterization, text billboards, and the
graphical debug menu are also absent. Replay playback and recording, ghost
karts, local player controllers, and client-side network-AI controllers have
been removed; network rewind and remote player controllers remain because they
are part of authoritative online simulation. Incoming peer connection and
server lobby protocols remain part of the dedicated networking boundary. Small
server adapters preserve the shared state and notification interfaces without
constructing a GUI. Discord presence and mobile asset extraction are also
absent. It also omits
client-only third-party libraries, runtime data, mobile and console ports, and
packaging tools. Irrlicht's built-in GUI environment and widget implementations
are disabled in the headless library. Mesh, material, and scene implementations
remain where the simulation still depends on them.

Because only server builds are supported, retained sources no longer carry
preprocessor branches for client, mobile, console, sound, recorder, or GLES
builds. `SERVER_ONLY` is still defined so that shared upstream headers keep
their server configuration, but `src/` does not test it.
Likewise, the former runtime `--no-graphics` switch is gone: the server has no
graphical mode, so code paths that only ran with graphics enabled, such as
menu screen stacks, video mode enumeration, and visual hit effects, have been
removed.

Game modes no longer hold a race GUI: in-race messages, kart icon lists for
the race overlay, the track minimap, resolution changes, and message dialogs
are gone. Track scripts can still call the overlay-message functions, which
have no effect on the server.

The per-frame graphics update path is gone as well. `World::updateGraphics`
and the chain it drove (kart models and effects, attachments, projectiles,
items, track objects, smoothed network transforms, and weather) were never
called on a dedicated server, including upstream ones. Simulation state only
advances through the fixed-tick `update` functions.

## Dependency direction

```text
server entry point
  -> lobby and network protocols
  -> race and game modes
  -> kart, item, and track simulation
  -> Bullet physics
  -> headless mesh and XML loading

asset assembler
  -> stk-code/data
  -> stk-assets
  -> immutable runtime data package + SHA-256 manifest
```

## Migration milestones

1. Prove the generated package against LAN and WAN servers for every supported game mode.
   `tools/network_compat_test.py` covers LAN normal races, time trials, grand
   prix, and free-for-all battles with upstream network AI clients. Capture
   the flag, soccer, and WAN servers still need a client that can play them.
2. Record runtime file access and tighten the profile from extension-based filtering to an explicit dependency closure.
   `network_compat_test.py --trace-file-access` records the server's file
   system calls and `tools/report_file_access.py` reports opened, checked, and
   untouched package files. Loading every 1.4 track touched 3436 of 4178
   files. The untouched ones are licenses, particle definitions loaded on
   demand, library objects that add-on tracks may use, and the internal
   tracks, which the profile now excludes. Excluding the rest would need
   coverage of every mode and add-on, so the profile stays extension based.
3. Replace the remaining globbed source list with explicit server targets.
   Done: `sources.cmake` lists every server source, `tests/test_sources_cmake.py`
   keeps it in sync with `src/`, and the build files no longer carry client,
   mobile, console, recorder, wiimote, or audio options. The bundled Irrlicht
   only contains files that the server compiles.
4. Continue isolating simulation from rendering interfaces, beginning with scene nodes and kart models.
   Not started as such. Graphics updates no longer run, but karts, items,
   track objects, and physical objects still create Irrlicht scene nodes and
   meshes, and collision shapes are built from those meshes. Replacing them
   needs a mesh-only loading path whose collision output is compared with the
   current one on every track, as was done for surface materials.
5. Continue removing client-only interfaces still retained by simulation code.
   `tools/report_unused_functions.py` lists functions the linker discards as
   unreferenced. Candidates are removed only when the build still succeeds and
   no other reference to their name remains, which also protects code that
   only other platforms or optional dependencies compile.
6. Add a stable server extension API only after compatibility tests cover deterministic simulation and protocol behavior.
   Not started. The compatibility test covers the lobby and game flow, but not
   deterministic simulation; capture the flag, soccer, and WAN servers also
   still need a client that can play them.

## Non-goals for the first milestone

- changing the SuperTuxKart network protocol;
- replacing Bullet, ENet, AngelScript, or the mesh formats;
- claiming that every retained mesh is necessary;
- adding a mod API before the upstream behavior is covered by tests.
