# STK Server

STK Server is a lightweight dedicated-server derivative of [SuperTuxKart](https://github.com/supertuxkart/stk-code). The project preserves upstream client compatibility while removing client-only runtime data and code.

The repository currently provides the first safe boundary:

- a server-only CMake build with an explicit source list and no client
  build options;
- a physically pruned source tree without client renderer and audio backends,
  local input devices, mobile and console ports, GUI, cutscene, local demo,
  profiling, tutorial, client connection protocols, cameras, font rendering,
  graphical debug tools, replay and ghost-kart support, local player and
  client-side network-AI controllers, Discord presence, mobile asset
  extraction, and packaging implementations;
- no graphics-mode code paths: the race GUI, menu screens, dialogs, video
  modes, and the per-frame graphics update are gone;
- a reproducible asset assembler that keeps simulation data, replaces images
  and encoded audio with empty markers, and leaves out internal tracks;
- a content-addressed manifest for every generated runtime package;
- a network compatibility test that plays complete games with unmodified
  upstream network AI clients, and reports of the server's file access and of
  unreferenced functions to guide further pruning.

This is a development baseline, not yet a production release. The status of
each migration milestone, including the remaining simulation/rendering
separation and the later modding API, is tracked in
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Build

Install the minimal server build dependencies on Debian or Ubuntu:

```sh
sudo apt-get install build-essential cmake ninja-build \
  libcurl4-openssl-dev libssl-dev pkg-config zlib1g-dev
```

On Fedora:

```sh
sudo dnf install cmake gcc-c++ ninja-build \
  libcurl-devel openssl-devel pkgconf zlib-devel
```

Then configure and build:

```sh
cmake --preset server-release
cmake --build --preset server-release
```

The build always produces the dedicated server: there is no client option to
enable, and no game assets are needed at build time. The source files are
listed explicitly in `sources.cmake`; add new files there. The current Windows checkout does not include STK's prebuilt dependency bundle, so a native Windows build requires that bundle or a separate dependency setup.

This fork supports server-only configurations. CMake rejects client builds and
mobile or console targets because their source and packaging trees are not
shipped.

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

The package contains `.music` and `sfx.xml` descriptors used to initialise
headless dummy audio objects. It does not contain encoded audio, images, or
font, skin, translation, shader, replay, or GUI files, and the server does not
require their directories.

Every image and encoded audio file of the selected assets is replaced by an
empty file with the same path. The server never reads these markers, but
track surfaces depend on them: a mesh finds its surface material (water and
lava resets, zippers, slowdowns, see-through surfaces) through the path of its
texture file, and a material whose sound file is missing is discarded. Without
the markers, karts can drive off the track without being rescued and clients
see their position corrected. The server logs an error at startup when a
package has none of them.

Tracks marked `internal="Y"` (cutscenes, the story-mode overworld, and the
tutorial) are left out unless selected with `--track`: servers never offer
them.

To see which package files a server actually reads, run the network
compatibility test below with `--trace-file-access` (requires `strace`) and
summarise the traces:

```sh
python tools/report_file_access.py --package build/runtime \
  --untouched untouched.txt work/*/server.trace
```

Validate a full package without writing it:

```sh
python tools/assemble_server_assets.py \
  --assets ../stk-assets \
  --output build/runtime \
  --dry-run
```

## Run a LAN server

Keep writable state outside the immutable runtime package in production. For
a local smoke test:

```sh
mkdir -p build/server-state
SUPERTUXKART_DATADIR="$PWD/build/runtime" \
SUPERTUXKART_SAVEDIR="$PWD/build/server-state" \
  build/server-release/bin/supertuxkart \
    --lan-server="STK Server" --port=2759
```

The first run creates `server_config.xml` below `SUPERTUXKART_SAVEDIR`. Stop
the server with `Ctrl+C` after the log reports `Listening has been started`.

## Test

The assembler has no third-party Python dependencies:

```sh
python -m unittest discover -s tests -v
```

## Network compatibility test

`tools/network_compat_test.py` connects unmodified upstream network AI
clients to the server under test and requires full lobby, loading, game, and
result cycles in each supported mode. The reference client is an upstream
`stk-code` checkout built with `SERVER_ONLY=ON`, which still contains the
client lobby and network AI controllers, for example the fork point of this
repository:

```sh
git worktree add ../stk-upstream d27b64e
cmake -S ../stk-upstream -B ../stk-upstream/build -G Ninja \
  -DCMAKE_BUILD_TYPE=STKRelease -DSERVER_ONLY=ON -DCHECK_ASSETS=OFF
cmake --build ../stk-upstream/build
```

Then run every scenario against a runtime package:

```sh
python tools/network_compat_test.py \
  --server build/server-release/bin/supertuxkart \
  --server-datadir build/runtime \
  --client ../stk-upstream/build/bin/supertuxkart \
  --client-datadir ../stk-upstream \
  --client-assets ../stk-assets
```

The default scenarios cover normal races, time trials, grand prix, and
free-for-all battles. Upstream network AI clients crash while loading capture
the flag and soccer games, against upstream servers too, so those modes are
only run when requested with `--scenario` and still need a graphical client
check.

## License

The program is distributed under the GNU General Public License, version 3 or any later version. See [`COPYING`](COPYING). Assets retain their individual upstream licenses and attribution requirements; see [`docs/LICENSING.md`](docs/LICENSING.md).
