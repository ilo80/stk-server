# Architecture

## Goal

This project is a dedicated-server derivative of SuperTuxKart. It keeps wire and simulation compatibility with upstream clients while progressively removing code and data that a server cannot use.

Compatibility comes before size. A smaller package that changes collision geometry, kart dimensions, item placement, scripting, or network checksums is not a valid server package.

## Current boundary

The first milestone uses upstream's `SERVER_ONLY` compile-time path and introduces a reproducible runtime-data boundary.

The runtime package contains:

- startup, physics, item, kart, and network configuration;
- kart and track XML metadata;
- SPM and B3D meshes used for kart dimensions and collision geometry;
- track scripts, navigation data, library objects, and game-mode models;
- license and attribution files.

It excludes:

- textures and screenshots;
- music and sound effects;
- skin images, fonts, translations, GUI layouts, and shaders (the small skin XML definitions remain because upstream initializes a dummy GUI skin in server builds);
- replays and desktop/mobile packaging resources;
- work-in-progress assets.

The profile is named `headless-compatible-v1`. It is intentionally conservative because upstream still routes server physics through parts of Irrlicht's scene and mesh APIs.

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
2. Record runtime file access and tighten the profile from extension-based filtering to an explicit dependency closure.
3. Replace the globbed source list with explicit server targets and remove translation units that compile to empty or client-only objects.
4. Isolate simulation from rendering interfaces, beginning with dummy textures and scene nodes.
5. Remove client-only third-party libraries and platform packaging from the server build graph.
6. Add a stable server extension API only after compatibility tests cover deterministic simulation and protocol behavior.

## Non-goals for the first milestone

- changing the SuperTuxKart network protocol;
- replacing Bullet, ENet, AngelScript, or the mesh formats;
- claiming that every retained mesh is necessary;
- adding a mod API before the upstream behavior is covered by tests.
