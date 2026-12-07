from __future__ import annotations

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]


def _listed(variable: str) -> list[str]:
    text = (ROOT / "sources.cmake").read_text(encoding="utf-8")
    match = re.search(r"set\(" + variable + r"\n(.*?)\n\)", text, re.S)
    assert match, variable
    return [line.strip() for line in match.group(1).splitlines() if line.strip()]


def _on_disk(*suffixes: str) -> list[str]:
    return sorted(
        path.relative_to(ROOT).as_posix()
        for path in (ROOT / "src").rglob("*")
        if path.suffix in suffixes
    )


class SourcesCmakeTest(unittest.TestCase):
    def test_sources_match_src_tree(self) -> None:
        self.assertEqual(_on_disk(".cpp"), _listed("STK_SOURCES"))

    def test_headers_match_src_tree(self) -> None:
        self.assertEqual(_on_disk(".hpp", ".h"), _listed("STK_HEADERS"))

    def test_lists_are_sorted(self) -> None:
        for variable in ("STK_SOURCES", "STK_HEADERS"):
            listed = _listed(variable)
            self.assertEqual(sorted(listed), listed, variable)


if __name__ == "__main__":
    unittest.main()
