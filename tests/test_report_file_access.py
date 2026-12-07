from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "report_file_access.py"
SPEC = importlib.util.spec_from_file_location("report_file_access", SCRIPT)
assert SPEC and SPEC.loader
report = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = report
SPEC.loader.exec_module(report)


class ParseTracesTest(unittest.TestCase):
    def test_classifies_opened_checked_and_failed_calls(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            package = root / "package"
            trace = root / "server.trace"
            trace.write_text(
                f'12 openat(AT_FDCWD, "{package}/data/stk_config.xml", O_RDONLY) = 3\n'
                f'12 newfstatat(AT_FDCWD, "{package}/data/tracks/a/sea.png", {{st_mode=S_IFREG}}, 0) = 0\n'
                f'13 openat(AT_FDCWD, "{package}/data/missing.xml", O_RDONLY) = -1 ENOENT (No such file)\n'
                f'13 openat(AT_FDCWD, "/etc/hosts", O_RDONLY) = 4\n'
                f'14 stat("{package}/data/../data/items.xml", {{st_mode=S_IFREG}}) = 0\n',
                encoding="utf-8",
            )

            opened, touched = report.parse_traces([trace], package)

        self.assertEqual({"data/stk_config.xml"}, opened)
        self.assertEqual(
            {"data/stk_config.xml", "data/tracks/a/sea.png", "data/items.xml"},
            touched,
        )


if __name__ == "__main__":
    unittest.main()
