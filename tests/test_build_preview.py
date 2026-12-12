from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile


SCRIPT = Path(__file__).resolve().parents[1] / "build_kit.py"


class BuildPreviewTest(unittest.TestCase):
    def run_builder(self, output, *options):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--output", str(output), *options],
            capture_output=True, text=True, timeout=15,
        )

    def test_preview_matches_zip_and_reports_existing_archive(self):
        with TemporaryDirectory() as workspace:
            output = Path(workspace) / "new" / "dist"
            target = output / "telosfold-kit.zip"
            before = self.run_builder(output, "--preview")
            self.assertEqual(before.returncode, 0, before.stderr)
            self.assertFalse(output.parent.exists())

            built = self.run_builder(output)
            self.assertEqual(built.returncode, 0, built.stderr)
            with ZipFile(target) as archive:
                members = archive.namelist()
            self.assertIn("telosfold-kit/START.md", members)
            self.assertEqual(before.stdout.splitlines(), [f"Would create {target}", *members])

            original = target.read_bytes()
            after = self.run_builder(output, "--preview")
            self.assertEqual(after.returncode, 0, after.stderr)
            self.assertEqual(after.stdout.splitlines(), [f"Would overwrite {target}", *members])
            self.assertEqual(target.read_bytes(), original)

    def test_same_named_directory_blocks_preview(self):
        with TemporaryDirectory() as workspace:
            output = Path(workspace)
            target = output / "telosfold-kit.zip"
            target.mkdir()
            marker = target / "keep.txt"
            marker.write_bytes(b"keep")

            preview = self.run_builder(output, "--preview")
            self.assertNotEqual(preview.returncode, 0)
            self.assertEqual(preview.stdout, "")
            self.assertIn("Archive target is not a regular file", preview.stderr)
            self.assertIn(target.name, preview.stderr)
            self.assertEqual(list(target.iterdir()), [marker])
            self.assertEqual(marker.read_bytes(), b"keep")


if __name__ == "__main__":
    unittest.main()
