# STK Server

STK Server is a lightweight dedicated-server derivative of [SuperTuxKart](https://github.com/supertuxkart/stk-code). The project preserves upstream client compatibility while removing client-only runtime data and, incrementally, client-only code.

The repository currently provides the first safe boundary:

- the upstream headless `SERVER_ONLY` build;
- a CMake preset dedicated to that build;
- a reproducible asset assembler that keeps simulation data and removes visual/audio media;
- a content-addressed manifest for every generated runtime package.

This is an early development baseline, not yet a production release. Source-level client removal and a modding API are later milestones described in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Build

On a supported Linux build environment with Ninja and the upstream server dependencies installed:

```sh
cmake --preset server-release
cmake --build --preset server-release
```

The preset enables `SERVER_ONLY` and disables asset discovery during configuration. The current Windows checkout does not include STK's prebuilt dependency bundle, so a native Windows build requires that bundle or a separate dependency setup.

## Assemble runtime data

From the repository root, with `stk-assets` next to this repository:

```sh
python tools/assemble_server_assets.py \
  --assets ../stk-assets \
  --output build/runtime
```

To make a smaller development fixture, select explicit tracks and karts:

```sh
python tools/assemble_server_assets.py \
  --assets ../stk-assets \
  --output build/runtime-smoke \
  --track lighthouse \
  --kart tux
```

The output layout is `<package>/data`. Point `SUPERTUXKART_DATADIR` at `<package>` when starting the binary. Existing output is never replaced unless `--replace` is passed, and replacement is refused unless the directory contains this tool's management manifest.

Validate a full package without writing it:

```sh
python tools/assemble_server_assets.py \
  --assets ../stk-assets \
  --output build/runtime \
  --dry-run
```

## Test

The assembler has no third-party Python dependencies:

```sh
python -m unittest discover -s tests -v
```

## License

The program is distributed under the GNU General Public License, version 3 or any later version. See [`COPYING`](COPYING). Assets retain their individual upstream licenses and attribution requirements; see [`docs/LICENSING.md`](docs/LICENSING.md).
