#!/usr/bin/env python3
"""List server functions that the linker discards as unreferenced.

Configure a separate build that prints garbage-collected sections, build it,
and pass the build log and directory:

    cmake -S . -B build/gc-report -G Ninja -DCMAKE_BUILD_TYPE=STKRelease \\
      "-DCMAKE_EXE_LINKER_FLAGS=-Wl,--print-gc-sections"
    cmake --build build/gc-report > build/gc-report/build.log 2>&1
    python tools/report_unused_functions.py build/gc-report

Only functions with an external, non-weak definition in src/ are reported.
The list contains candidates, not proof: a function inlined at every call
site, or only called from code for another platform or optional dependency,
is listed as well. Remove a candidate only if the build still succeeds and no
other reference to its name remains in the sources.
"""

from __future__ import annotations

import argparse
import collections
from pathlib import Path
import re
import subprocess
import sys
from typing import Sequence


REMOVED = re.compile(
    r"removing unused section '\.text\.([^']+)' in file "
    r"'([^']*supertuxkart\.dir/(src/[^']+)\.o)'"
)


def unused_functions(build_dir: Path, log: str) -> dict[str, list[str]]:
    by_object: dict[tuple[str, str], set[str]] = collections.defaultdict(set)
    for symbol, obj, source in REMOVED.findall(log):
        by_object[(obj, source)].add(symbol)

    result: dict[str, list[str]] = collections.defaultdict(list)
    for (obj, source), symbols in by_object.items():
        nm = subprocess.run(["nm", obj], capture_output=True, text=True,
                            cwd=build_dir, check=True).stdout
        strong = {fields[2] for fields in (line.split() for line in nm.splitlines())
                  if len(fields) == 3 and fields[1] == "T"}
        names = sorted(symbols & strong)
        if names:
            demangled = subprocess.run(["c++filt", *names], capture_output=True,
                                       text=True, check=True).stdout.splitlines()
            result[source].extend(sorted(demangled))
    return result


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("build_dir", type=Path, help="Build directory of the gc report build")
    parser.add_argument("--log", type=Path, help="Build log (default: BUILD_DIR/build.log)")
    args = parser.parse_args(argv)

    log_path = args.log or args.build_dir / "build.log"
    report = unused_functions(args.build_dir.resolve(), log_path.read_text(errors="replace"))
    total = 0
    for source in sorted(report):
        for function in report[source]:
            print(f"{source}\t{function}")
            total += 1
    print(f"{total} unreferenced functions", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
