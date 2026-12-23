"""Commit identity and the source-only input consumed by the macOS flasher."""
import ast
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import build_flasher_source as source
from tools.build_device_image import stamp_commit


class FlasherSourceTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name)
        self.root = self.out / "checkout"
        self.root.mkdir()
        self.git("init", "-q")
        for name in (".gitattributes", ".gitignore", "code.py", "boot.py", "assets/splash.bmp",
                     "knowco2/version.py", "knowco2/usb_api.py", "knowco2/ota_trust.py",
                     "LICENSE", "THIRD_PARTY_NOTICES.md"):
            dest = self.root / name
            dest.parent.mkdir(exist_ok=True)
            shutil.copyfile(ROOT / name, dest)
        (self.root / "settings.json").write_text('{"secret":"not-for-device"}')
        self.commit()

    def git(self, *args):
        return subprocess.check_output(["git", "-c", "user.name=Test",
                                        "-c", "user.email=test@example.com", *args],
                                       cwd=self.root, text=True).strip()

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "fixture")
        self.sha = self.git("rev-parse", "HEAD")

    def test_clean_commit_reproducible_and_matches_usb_version_literal(self):
        first = source.build(self.root, self.out)
        second = source.build(self.root, self.out / "again")
        self.assertEqual(first.read_bytes(), second.read_bytes())
        self.assertEqual(first.name, "KnowCO2-bench-" + self.sha[:12] + ".zip")
        with zipfile.ZipFile(first) as archive:
            names = archive.namelist()
            self.assertEqual(names.count("code.py"), 1)
            self.assertIn("boot.py", names)
            self.assertIn("assets/legal/LICENSE", names)
            for name in names:
                self.assertTrue(name in ("code.py", "boot.py") or name.startswith(("assets/", "knowco2/")))
                self.assertFalse(name.endswith((".mpy", ".pyc", ".pem", ".json")))
            tree = ast.parse(archive.read(source.VERSION))
            fields = {n.targets[0].id: n.value.value for n in tree.body
                      if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant)}
            self.assertEqual(fields["FIRMWARE_COMMIT"], self.sha)
            self.assertTrue(fields["FIRMWARE_VERSION"].endswith("+" + self.sha[:12]))
        self.assertEqual(self.git("status", "--porcelain"), "")
        (self.root / "code.py").write_text("pass\n")
        with self.assertRaisesRegex(ValueError, "clean Git"):
            source.build(self.root, self.out)
        self.commit()
        self.assertNotEqual(first.name, source.build(self.root, self.out).name)

    def test_no_key_or_compiled_input(self):
        secret = self.root / "knowco2/ota_trust.py"
        original = secret.read_text()
        secret.write_text(original.replace('KEY_ID = "unprovisioned"', 'KEY_ID = "other"'))
        self.commit()
        with self.assertRaisesRegex(ValueError, "no OTA trust"):
            source.build(self.root, self.out)
        secret.write_text(original)
        (self.root / "knowco2/stale.mpy").write_bytes(b"stale")
        self.commit()
        with self.assertRaisesRegex(ValueError, "Unexpected device input"):
            source.build(self.root, self.out)

    def test_unstamped_and_invalid_revisions_cannot_masquerade_as_builds(self):
        path = self.root / source.VERSION
        original = path.read_text()
        for token in ("$Format:%H$", self.sha[:12], "z" * 40):
            ns = {}
            exec(original.replace("$Format:%H$", token), ns)
            self.assertEqual(ns["FIRMWARE_COMMIT"], "")
        stamp_commit(path, self.sha)
        ns = {}
        exec(path.read_text(), ns)
        self.assertEqual(ns["FIRMWARE_COMMIT"], self.sha)
        with self.assertRaisesRegex(ValueError, "placeholder"):
            stamp_commit(path, "1" * 40)


if __name__ == "__main__":
    unittest.main()
