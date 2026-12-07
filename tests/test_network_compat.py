from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "network_compat_test.py"
SPEC = importlib.util.spec_from_file_location("network_compat_test", SCRIPT)
assert SPEC and SPEC.loader
compat = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = compat
SPEC.loader.exec_module(compat)


def cycle_log(*markers: str) -> str:
    return "\n".join(f"Mon Dec 07 17:29:39 2026 [info   ] {marker}" for marker in markers)


class CountCyclesTest(unittest.TestCase):
    def test_counts_complete_ordered_cycles(self) -> None:
        log = cycle_log(*compat.SERVER_CYCLE, *compat.SERVER_CYCLE)
        self.assertEqual(compat.count_cycles(log), 2)

    def test_ignores_incomplete_cycle(self) -> None:
        log = cycle_log(*compat.SERVER_CYCLE, *compat.SERVER_CYCLE[:-1])
        self.assertEqual(compat.count_cycles(log), 1)

    def test_requires_checkpoint_order(self) -> None:
        log = cycle_log(*reversed(compat.SERVER_CYCLE))
        self.assertEqual(compat.count_cycles(log), 0)


class ScenarioTest(unittest.TestCase):
    def test_server_modes_are_network_modes(self) -> None:
        network_modes = {0, 1, 3, 4, 6, 7, 8}
        for scenario in compat.SCENARIOS.values():
            self.assertIn(scenario.server_mode, network_modes, scenario.name)

    def test_server_config_is_well_formed(self) -> None:
        import xml.etree.ElementTree as ElementTree

        root = ElementTree.fromstring(
            compat.SERVER_CONFIG.format(server_mode=3, clients=2).split("?>", 1)[1]
        )
        self.assertEqual(root.find("server-mode").get("value"), "3")
        self.assertEqual(root.find("owner-less").get("value"), "true")


if __name__ == "__main__":
    unittest.main()
