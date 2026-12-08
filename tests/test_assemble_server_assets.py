from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "assemble_server_assets.py"
SPEC = importlib.util.spec_from_file_location("assemble_server_assets", SCRIPT)
assert SPEC and SPEC.loader
assets_tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(assets_tool)


class AssembleServerAssetsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.code_data = self.root / "code-data"
        self.assets = self.root / "assets"
        self.code_data.mkdir()
        self.assets.mkdir()

        for name in assets_tool.CORE_FILES:
            (self.code_data / name).write_text(name, encoding="utf-8")
        (self.code_data / "client.png").write_bytes(b"image")
        (self.code_data / "grandprix").mkdir()
        (self.code_data / "grandprix" / "cup.grandprix").write_text("cup", encoding="utf-8")
        (self.code_data / "grandprix" / "basic_drive.tutorial").write_text(
            "tutorial", encoding="utf-8"
        )
        for directory in assets_tool.BUILTIN_DIRECTORIES:
            (self.code_data / directory).mkdir()
        (self.code_data / "gfx" / "explosion.xml").write_text("<particles/>", encoding="utf-8")

        for directory in assets_tool.ASSET_DIRECTORIES:
            (self.assets / directory).mkdir()
        (self.assets / "licenses.txt").write_text("asset license", encoding="utf-8")

        self._make_vehicle("karts", "tux")
        self._make_vehicle("karts", "gnu")
        self._make_vehicle("tracks", "lighthouse")
        self._make_vehicle("tracks", "snowtuxpeak")
        (self.assets / "models" / "tire.spm").write_bytes(b"mesh")
        (self.assets / "models" / "tire.png").write_bytes(b"image")
        (self.assets / "models" / "referee.xml").write_text("<referee/>", encoding="utf-8")
        (self.assets / "models" / "thunderbird.spm").write_bytes(b"mesh")
        (self.assets / "music" / "main_theme.music").write_text(
            "<music/>", encoding="utf-8"
        )
        (self.assets / "music" / "main_theme.ogg").write_bytes(b"audio")
        (self.assets / "sfx" / "sfx.xml").write_text(
            "<sfx-config/>", encoding="utf-8"
        )
        (self.assets / "sfx" / "horn.ogg").write_bytes(b"audio")
        (self.assets / "textures" / "materials.xml").write_text("<materials/>", encoding="utf-8")

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _make_vehicle(self, category: str, name: str) -> None:
        directory = self.assets / category / name
        directory.mkdir()
        config = "kart.xml" if category == "karts" else "track.xml"
        (directory / config).write_text(f"<{category}/>", encoding="utf-8")
        (directory / f"{name}.spm").write_bytes(b"mesh")
        (directory / f"{name}.png").write_bytes(b"image")
        (directory / "licenses.txt").write_text("license", encoding="utf-8")

    def test_collects_meshes_configuration_and_licenses_without_media(self) -> None:
        files = assets_tool.collect_files(self.code_data, self.assets)
        destinations = {relative.as_posix() for _, relative in files}

        self.assertIn("data/karts/tux/kart.xml", destinations)
        self.assertIn("data/karts/tux/tux.spm", destinations)
        self.assertIn("data/karts/tux/licenses.txt", destinations)
        self.assertIn("data/textures/materials.xml", destinations)
        self.assertIn("data/grandprix/cup.grandprix", destinations)
        self.assertNotIn("data/grandprix/basic_drive.tutorial", destinations)
        self.assertIn("data/gfx/explosion.xml", destinations)
        self.assertIn("data/music/main_theme.music", destinations)
        self.assertIn("data/sfx/sfx.xml", destinations)
        self.assertNotIn("data/karts/tux/tux.png", destinations)
        self.assertNotIn("data/models/tire.png", destinations)
        self.assertNotIn("data/models/referee.xml", destinations)
        self.assertNotIn("data/models/thunderbird.spm", destinations)
        self.assertNotIn("data/music/main_theme.ogg", destinations)
        self.assertNotIn("data/sfx/horn.ogg", destinations)
        self.assertNotIn("data/client.png", destinations)

    def test_media_markers_replace_selected_images_and_audio(self) -> None:
        markers = {
            path.as_posix()
            for path in assets_tool.collect_media_markers(
                self.assets, tracks=["lighthouse"], karts=["tux"]
            )
        }

        self.assertEqual(
            {
                "data/karts/tux/tux.png",
                "data/models/tire.png",
                "data/music/main_theme.ogg",
                "data/sfx/horn.ogg",
                "data/tracks/lighthouse/lighthouse.png",
            },
            markers,
        )

    def test_internal_tracks_are_excluded_unless_selected(self) -> None:
        self._make_vehicle("tracks", "overworld")
        (self.assets / "tracks" / "overworld" / "track.xml").write_text(
            '<track name="Overworld" internal = "Y"/>', encoding="utf-8"
        )

        default = {relative.as_posix() for _, relative in
                   assets_tool.collect_files(self.code_data, self.assets)}
        selected = {relative.as_posix() for _, relative in
                    assets_tool.collect_files(self.code_data, self.assets,
                                              tracks=["overworld"])}

        self.assertNotIn("data/tracks/overworld/track.xml", default)
        self.assertIn("data/tracks/lighthouse/track.xml", default)
        self.assertIn("data/tracks/overworld/track.xml", selected)

    def test_selection_limits_tracks_and_karts(self) -> None:
        files = assets_tool.collect_files(
            self.code_data,
            self.assets,
            tracks=["lighthouse"],
            karts=["tux"],
        )
        destinations = {relative.as_posix() for _, relative in files}

        self.assertIn("data/tracks/lighthouse/track.xml", destinations)
        self.assertIn("data/karts/tux/kart.xml", destinations)
        self.assertFalse(any("snowtuxpeak" in path for path in destinations))
        self.assertFalse(any("/gnu/" in path for path in destinations))

    def test_replace_only_accepts_managed_output(self) -> None:
        output = self.root / "output"
        output.mkdir()
        with self.assertRaises(assets_tool.AssemblyError):
            assets_tool.assemble(self.code_data, self.assets, output, replace=True)

    def test_assemble_writes_deterministic_manifest(self) -> None:
        output = self.root / "output"
        manifest = assets_tool.assemble(
            self.code_data,
            self.assets,
            output,
            tracks=["lighthouse"],
            karts=["tux"],
        )

        self.assertEqual(assets_tool.PROFILE_NAME, manifest["profile"])
        self.assertTrue((output / assets_tool.MANIFEST_NAME).is_file())
        self.assertTrue((output / "data" / "tracks" / "lighthouse" / "lighthouse.spm").is_file())
        marker = output / "data" / "tracks" / "lighthouse" / "lighthouse.png"
        self.assertTrue(marker.is_file())
        self.assertEqual(0, marker.stat().st_size)
        self.assertIn("data/tracks/lighthouse/lighthouse.png", manifest["media_markers"])
        self.assertEqual(0, (output / "data" / "music" / "main_theme.ogg").stat().st_size)
        self.assertFalse((output / "data" / "tracks" / "snowtuxpeak").exists())
        for directory in assets_tool.REQUIRED_DATA_DIRECTORIES:
            self.assertTrue((output / "data" / directory).is_dir())
        for directory in assets_tool.CLIENT_DATA_DIRECTORIES:
            self.assertFalse((output / "data" / directory).exists())


if __name__ == "__main__":
    unittest.main()
