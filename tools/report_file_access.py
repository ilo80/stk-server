#!/usr/bin/env python3
"""Report which files of a runtime package a dedicated server accessed.

Feed it the strace logs written by ``network_compat_test.py
--trace-file-access`` (or any ``strace -f -e trace=%file`` log of the
server) together with the package root. Files that were opened, files whose
existence was only checked (such as media markers), and files that were never
touched are counted per extension, and the untouched files are listed.

The report is evidence for tightening the asset profile, not a rule: files
can be needed only by game modes, tracks, or add-ons that the recorded runs
did not exercise.
"""

from __future__ import annotations

import argparse
from collections import Counter
import os
from pathlib import Path
import re
import sys
from typing import Iterable, Sequence


CALL = re.compile(
    r'\b(openat|open|stat|lstat|newfstatat|statx|access|faccessat2?|readlink)'
    r'\((?:AT_FDCWD|\d+), "([^"]+)"|\b(open|stat|lstat|access)\("([^"]+)"'
)
OPEN_CALLS = {"open", "openat"}


def parse_traces(traces: Iterable[Path], package: Path) -> tuple[set[str], set[str]]:
    """Return ``(opened, touched)`` package-relative paths found in traces."""
    package = package.resolve()
    opened: set[str] = set()
    touched: set[str] = set()
    for trace in traces:
        with trace.open(encoding="utf-8", errors="replace") as lines:
            for line in lines:
                match = CALL.search(line)
                if not match or " = -1 " in line:
                    continue
                call = match.group(1) or match.group(3)
                raw = match.group(2) or match.group(4)
                path = Path(os.path.normpath(raw))
                try:
                    relative = path.relative_to(package).as_posix()
                except ValueError:
                    continue
                touched.add(relative)
                if call in OPEN_CALLS:
                    opened.add(relative)
    return opened, touched


def package_files(package: Path) -> set[str]:
    return {
        path.relative_to(package).as_posix()
        for path in package.rglob("*")
        if path.is_file()
    }


def _extension(path: str) -> str:
    return Path(path).suffix.casefold() or Path(path).name


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--package", type=Path, required=True,
                        help="Runtime package root (SUPERTUXKART_DATADIR)")
    parser.add_argument("--untouched", type=Path,
                        help="Write the untouched files to this path")
    parser.add_argument("traces", type=Path, nargs="+", help="strace log files")
    args = parser.parse_args(argv)

    package = args.package.resolve()
    files = package_files(package)
    opened, touched = parse_traces(args.traces, package)
    opened &= files
    touched &= files

    total = Counter(_extension(path) for path in files)
    read = Counter(_extension(path) for path in opened)
    seen = Counter(_extension(path) for path in touched)
    print(f"{len(files)} files, {len(opened)} opened, "
          f"{len(touched - opened)} only checked, {len(files - touched)} untouched")
    print(f"{'extension':<14}{'files':>8}{'opened':>8}{'checked':>9}{'untouched':>11}")
    for extension, count in total.most_common():
        print(f"{extension:<14}{count:>8}{read[extension]:>8}"
              f"{seen[extension] - read[extension]:>9}{count - seen[extension]:>11}")

    if args.untouched:
        args.untouched.write_text("\n".join(sorted(files - touched)) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
