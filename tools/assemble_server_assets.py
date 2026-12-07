#!/usr/bin/env python3
"""Assemble a conservative, headless-only SuperTuxKart data package."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
from typing import Iterable, Sequence


MANIFEST_NAME = ".stk-server-assets.json"
PROFILE_NAME = "headless-compatible-v6"

SERVER_EXCLUDED_PATHS = {
    "models/referee.xml",
    "models/thunderbird.spm",
}

# Root configuration read during startup or by dedicated-server game modes.
CORE_FILES = {
    "achievements.xml",
    "cacert.pem",
    "country_names.tsv",
    "CREDITS",
    "items.xml",
    "kart_characteristics.xml",
    "localized_name.tsv",
    "official_karts.xml",
    "powerup.xml",
    "stk_config.xml",
    "supertuxkart.git",
}

# Meshes are still required: the server derives collision shapes and kart
# dimensions from them. Images and audio are deliberately absent.
SERVER_EXTENSIONS = {
    ".as",
    ".b3d",
    ".frag",
    ".grandprix",
    ".material",
    ".music",
    ".spm",
    ".txt",
    ".xml",
}

# Audio descriptor files are required to initialise the server-side dummy
# audio objects. The extension allowlist keeps the actual media out.
ASSET_DIRECTORIES = (
    "karts",
    "library",
    "models",
    "music",
    "sfx",
    "textures",
    "tracks",
)
BUILTIN_DIRECTORIES = ("gfx",)
# Asset directories the server resolves at startup. They are created even
# when a selection leaves them empty.
REQUIRED_DATA_DIRECTORIES = (
    "gfx",
    "grandprix",
    "karts",
    "library",
    "models",
    "music",
    "sfx",
    "textures",
    "tracks",
)
# Client-only directories that headless-compatible-v3 packages created empty.
CLIENT_DATA_DIRECTORIES = (
    "challenges",
    "gui",
    "po",
    "replay",
    "shaders",
    "skins",
    "ttf",
)
LEGAL_FILENAMES = {"copying", "copyright", "license", "license.txt", "licenses.txt"}

# Images and encoded audio are replaced by empty files with the same path.
# The server never decodes them, but it resolves media files exactly as
# upstream does, and simulation depends on the outcome: a texture's resolved
# path selects its surface material (reset, zipper, slowdown, ...), and a
# material whose sound file is missing is discarded altogether. Without these
# markers, track surfaces differ from upstream servers and clients.
MEDIA_EXTENSIONS = {
    ".bmp",
    ".dds",
    ".jpeg",
    ".jpg",
    ".ogg",
    ".png",
    ".tga",
    ".wav",
    ".webp",
}


class AssemblyError(RuntimeError):
    """Raised when an input or output cannot be assembled safely."""


def _is_legal_file(path: Path) -> bool:
    return path.name.casefold() in LEGAL_FILENAMES


def _is_server_file(path: Path) -> bool:
    return path.suffix.casefold() in SERVER_EXTENSIONS or _is_legal_file(path)


def _is_media_file(path: Path) -> bool:
    return path.suffix.casefold() in MEDIA_EXTENSIONS


def _validate_identifier(value: str, kind: str) -> str:
    if not value or value in {".", ".."} or Path(value).name != value:
        raise AssemblyError(f"Invalid {kind} identifier: {value!r}")
    return value


def _ensure_directory(path: Path, label: str) -> Path:
    path = path.resolve()
    if not path.is_dir():
        raise AssemblyError(f"{label} directory does not exist: {path}")
    return path


def _iter_tree_files(root: Path) -> Iterable[Path]:
    for path in sorted(root.rglob("*"), key=lambda item: item.as_posix()):
        if path.is_symlink():
            raise AssemblyError(f"Symbolic links are not accepted: {path}")
        if path.is_file():
            yield path


_INTERNAL_TRACK = re.compile(rb"\binternal\s*=\s*[\"']Y", re.IGNORECASE)


def is_internal_track(track_dir: Path) -> bool:
    """Return True for story-mode, cutscene, and tutorial tracks.

    Servers never offer tracks marked ``internal="Y"``: they are excluded
    from votes, grand prix, and the official track list sent to clients.
    """
    config = track_dir / "track.xml"
    return config.is_file() and _INTERNAL_TRACK.search(config.read_bytes()) is not None


def _selected_directories(root: Path, names: Sequence[str], kind: str) -> list[Path]:
    if not names:
        return sorted(
            (
                path
                for path in root.iterdir()
                if path.is_dir() and not (kind == "track" and is_internal_track(path))
            ),
            key=lambda path: path.name,
        )

    selected = []
    for name in names:
        name = _validate_identifier(name, kind)
        path = root / name
        if not path.is_dir():
            raise AssemblyError(f"Unknown {kind} {name!r} in {root}")
        selected.append(path)
    return sorted(set(selected), key=lambda path: path.name)


def collect_files(
    code_data: Path,
    assets: Path,
    tracks: Sequence[str] = (),
    karts: Sequence[str] = (),
) -> list[tuple[Path, Path]]:
    """Return sorted ``(source, relative destination)`` pairs."""
    code_data = _ensure_directory(code_data, "Code data")
    assets = _ensure_directory(assets, "Asset source")

    missing_core = sorted(name for name in CORE_FILES if not (code_data / name).is_file())
    if missing_core:
        raise AssemblyError("Missing required code data: " + ", ".join(missing_core))

    files: dict[str, tuple[Path, Path]] = {}

    def add(source: Path, relative: Path) -> None:
        key = relative.as_posix().casefold()
        previous = files.get(key)
        if previous and previous[1] != relative:
            raise AssemblyError(f"Case-insensitive destination collision: {previous[1]} and {relative}")
        files[key] = (source, relative)

    for name in sorted(CORE_FILES):
        add(code_data / name, Path("data") / name)

    grandprix = code_data / "grandprix"
    if grandprix.is_dir():
        for source in _iter_tree_files(grandprix):
            if _is_server_file(source):
                add(source, Path("data") / source.relative_to(code_data))

    for directory_name in BUILTIN_DIRECTORIES:
        source_root = code_data / directory_name
        if not source_root.is_dir():
            raise AssemblyError(f"Required code data directory does not exist: {source_root}")
        for source in _iter_tree_files(source_root):
            if _is_server_file(source):
                add(source, Path("data") / source.relative_to(code_data))

    for source in _iter_tree_files(assets):
        if source.parent == assets and _is_legal_file(source):
            add(source, Path("data") / source.name)

    for source, relative in _iter_selected_asset_files(assets, tracks, karts):
        if _is_server_file(source) and relative.as_posix() not in SERVER_EXCLUDED_PATHS:
            add(source, Path("data") / relative)

    return sorted(files.values(), key=lambda pair: pair[1].as_posix())


def _iter_selected_asset_files(
    assets: Path,
    tracks: Sequence[str],
    karts: Sequence[str],
) -> Iterable[tuple[Path, Path]]:
    """Yield ``(source, path relative to assets)`` for the selected assets."""
    for directory_name in ASSET_DIRECTORIES:
        source_root = assets / directory_name
        if not source_root.is_dir():
            raise AssemblyError(f"Required asset directory does not exist: {source_root}")

        if directory_name == "tracks":
            roots = _selected_directories(source_root, tracks, "track")
        elif directory_name == "karts":
            roots = _selected_directories(source_root, karts, "kart")
        else:
            roots = [source_root]

        for selected_root in roots:
            for source in _iter_tree_files(selected_root):
                yield source, source.relative_to(assets)


def collect_media_markers(
    assets: Path,
    tracks: Sequence[str] = (),
    karts: Sequence[str] = (),
) -> list[Path]:
    """Return the sorted package paths of empty media marker files."""
    assets = _ensure_directory(assets, "Asset source")
    return sorted(
        (
            Path("data") / relative
            for source, relative in _iter_selected_asset_files(assets, tracks, karts)
            if _is_media_file(source)
        ),
        key=lambda path: path.as_posix(),
    )


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _manifest(
    files: Sequence[tuple[Path, Path]],
    markers: Sequence[Path],
    tracks: Sequence[str],
    karts: Sequence[str],
) -> dict:
    entries = []
    for source, relative in files:
        entries.append(
            {
                "path": relative.as_posix(),
                "sha256": _sha256(source),
                "size": source.stat().st_size,
            }
        )
    return {
        "format": 1,
        "profile": PROFILE_NAME,
        "directories": [f"data/{path}" for path in REQUIRED_DATA_DIRECTORIES],
        "selection": {
            "karts": sorted(set(karts)) if karts else "all",
            "tracks": sorted(set(tracks)) if tracks else "all",
        },
        "files": entries,
        "media_markers": [path.as_posix() for path in markers],
    }


def _is_relative_to(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def assemble(
    code_data: Path,
    assets: Path,
    output: Path,
    tracks: Sequence[str] = (),
    karts: Sequence[str] = (),
    replace: bool = False,
) -> dict:
    """Create a server data package and return its content manifest."""
    code_data = _ensure_directory(code_data, "Code data")
    assets = _ensure_directory(assets, "Asset source")
    output = output.resolve()

    for input_root in (code_data, assets):
        if output == input_root or _is_relative_to(output, input_root):
            raise AssemblyError(f"Output must not be inside an input directory: {output}")

    files = collect_files(code_data, assets, tracks, karts)
    markers = collect_media_markers(assets, tracks, karts)
    copied = {relative.as_posix().casefold() for _, relative in files}
    for marker_path in markers:
        if marker_path.as_posix().casefold() in copied:
            raise AssemblyError(f"Media marker collides with a data file: {marker_path}")
    manifest = _manifest(files, markers, tracks, karts)

    if output.exists():
        marker = output / MANIFEST_NAME
        if not replace:
            raise AssemblyError(f"Output already exists (use --replace): {output}")
        if not marker.is_file():
            raise AssemblyError(f"Refusing to replace an unmanaged directory: {output}")

    output.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=f".{output.name}.tmp-", dir=output.parent))
    try:
        for relative in REQUIRED_DATA_DIRECTORIES:
            (staging / "data" / relative).mkdir(parents=True, exist_ok=True)

        for source, relative in files:
            destination = staging / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, destination)

        for marker_path in markers:
            destination = staging / marker_path
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.touch(exist_ok=False)

        project_license = Path(__file__).resolve().parents[1] / "COPYING"
        if project_license.is_file():
            shutil.copy2(project_license, staging / "COPYING")

        marker = staging / MANIFEST_NAME
        marker.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

        if output.exists():
            shutil.rmtree(output)
        staging.rename(output)
    except Exception:
        shutil.rmtree(staging, ignore_errors=True)
        raise

    return manifest


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets", type=Path, required=True, help="Path to the stk-assets checkout")
    parser.add_argument("--code-data", type=Path, default=Path("data"), help="Path to stk-code's data directory")
    parser.add_argument("--output", type=Path, required=True, help="Package root to create")
    parser.add_argument("--track", action="append", default=[], help="Track identifier to include; repeat as needed")
    parser.add_argument("--kart", action="append", default=[], help="Kart identifier to include; repeat as needed")
    parser.add_argument("--replace", action="store_true", help="Replace an existing package created by this tool")
    parser.add_argument("--dry-run", action="store_true", help="Validate and report without writing")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        files = collect_files(args.code_data, args.assets, args.track, args.kart)
        markers = collect_media_markers(args.assets, args.track, args.kart)
        total_size = sum(source.stat().st_size for source, _ in files)
        if args.dry_run:
            print(f"Would copy {len(files)} files ({total_size / (1024 * 1024):.2f} MiB) "
                  f"and write {len(markers)} empty media markers.")
            return 0

        manifest = assemble(
            args.code_data,
            args.assets,
            args.output,
            tracks=args.track,
            karts=args.kart,
            replace=args.replace,
        )
        print(f"Created {args.output.resolve()} with {len(manifest['files'])} data files "
              f"({total_size / (1024 * 1024):.2f} MiB) and "
              f"{len(manifest['media_markers'])} empty media markers.")
        return 0
    except (AssemblyError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
