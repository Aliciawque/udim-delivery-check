import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("udim_check.py")
MAPS = '{"maps":{"Color.<UDIM>.png":[1001,1011],"Normal.<UDIM>.exr":[1001]}}'


class CommandLineTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.delivery = self.root / "texture delivery"
        self.delivery.mkdir()
        self.manifest = self.root / "tiles.json"
        self.manifest.write_text(MAPS, encoding="utf-8")

    def make(self, *names):
        for name in names:
            (self.delivery / name).write_bytes(b"placeholder")

    def invoke(self, folder=None):
        result = subprocess.run([sys.executable, str(SCRIPT), str(self.manifest),
                                 str(folder or self.delivery)], capture_output=True, text=True)
        return result.returncode, json.loads(result.stdout or result.stderr)

    def kinds(self):
        code, report = self.invoke()
        self.assertEqual(code, 1)
        return [item["kind"] for item in report["problems"]]

    def test_sparse_and_per_map_expected_tiles(self):
        self.make("Color.1001.png", "Color.1011.png", "Normal.1001.exr", "notes.txt")
        code, report = self.invoke()
        self.assertEqual((code, report["ok"], report["expected_tiles"]), (0, True, 3))

    def test_missing_entire_channel_and_tile(self):
        self.make("Color.1001.png")
        self.assertEqual(self.kinds(), ["missing_tile", "missing_tile"])

    def test_stale_extra_texture(self):
        self.make("Color.1001.png", "Color.1011.png", "Normal.1001.exr", "Normal.1011.exr")
        self.assertEqual(self.kinds(), ["unexpected_tile"])

    def test_case_and_empty(self):
        self.make("color.1001.png", "Normal.1001.exr")
        (self.delivery / "Color.1011.png").touch()
        self.assertEqual(self.kinds(), ["case_mismatch", "empty_file"])

    def test_case_duplicates(self):
        self.make("Color.1001.png", "color.1001.png", "Color.1011.png", "Normal.1001.exr")
        if len(list(self.delivery.iterdir())) < 4:
            self.skipTest("case-insensitive filesystem")
        self.assertEqual(self.kinds(), ["duplicate_tile", "case_mismatch"])

    def test_directory_and_symlink_do_not_pass(self):
        (self.delivery / "Color.1001.png").mkdir()
        self.make("Normal.1001.exr")
        try:
            (self.delivery / "Color.1011.png").symlink_to(self.manifest)
        except OSError:
            (self.delivery / "Color.1011.png").mkdir()
        self.assertEqual(self.kinds(), ["not_regular_file", "not_regular_file"])

    def test_file_matching_two_patterns_cannot_count_twice(self):
        self.manifest.write_text('{"maps":{"A.<UDIM>.1002.png":[1001],"A.1001.<UDIM>.png":[1002]}}')
        self.make("A.1001.1002.png")
        self.assertEqual(self.kinds(), ["ambiguous_file", "missing_tile", "missing_tile"])

    def test_invalid_manifests(self):
        for payload in ("{", '{"maps":{}}', '{"maps":{"x.<UDIM>.png":[true]}}',
                        '{"maps":{"x.<UDIM>.png":[1001,1001]}}',
                        '{"maps":{"x.<UDIM>.png":[1001],"x.<UDIM>.png":[1002]}}',
                        '{"maps":{"../x.<UDIM>.png":[1001]}}',
                        '{"maps":{"x.<UDIM>.png":[1000]}}'):
            with self.subTest(payload=payload):
                self.manifest.write_text(payload)
                self.assertEqual(self.invoke()[0], 2)

    def test_missing_directory(self):
        self.assertEqual(self.invoke(self.root / "missing")[0], 2)


if __name__ == "__main__":
    unittest.main()
