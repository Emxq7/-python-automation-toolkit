import csv
import tempfile
import unittest
from pathlib import Path

from main import extension_group, inventory, organize, safe_target, write_report


class AutomationTests(unittest.TestCase):
    def test_extension_group_normalizes_case_and_extensionless_files(self):
        self.assertEqual(extension_group(Path("photo.PNG")), "png")
        self.assertEqual(extension_group(Path("LICENSE")), "no_extension")
        self.assertEqual(extension_group(Path("archive.tar.gz")), "gz")

    def test_inventory_is_sorted_and_excludes_symlinks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "b.txt").write_text("b")
            (root / "a.PNG").write_text("a")
            (root / "LICENSE").write_text("license")
            nested = root / "nested"
            nested.mkdir()
            (nested / "c.csv").write_text("c")
            rows = inventory(root)
            self.assertEqual([r["name"] for r in rows], ["LICENSE", "a.PNG", "b.txt"])
            recursive = inventory(root, recursive=True)
            self.assertEqual(len(recursive), 4)
            try:
                (root / "linked.txt").symlink_to(root / "b.txt")
            except (OSError, NotImplementedError):
                pass
            else:
                self.assertNotIn("linked.txt", [r["name"] for r in inventory(root)])

    def test_inventory_rejects_missing_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(NotADirectoryError):
                inventory(Path(tmp) / "missing")

    def test_safe_target_avoids_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "report.csv").write_text("existing")
            (root / "report_1.csv").write_text("existing")
            self.assertEqual(safe_target(root, "report.csv").name, "report_2.csv")

    def test_write_report_is_valid_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "nested" / "inventory.csv"
            write_report([{"name": "a.txt", "extension": "txt", "size_bytes": 1, "path": "/a"}], target)
            with target.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(rows[0]["name"], "a.txt")

    def test_organize_moves_without_overwrite_and_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "report.txt").write_text("first")
            rows = inventory(root)
            moved = organize(rows, root)
            self.assertEqual(len(moved), 1)
            self.assertTrue((root / "txt" / "report.txt").exists())
            second_rows = inventory(root, recursive=True)
            self.assertEqual(organize(second_rows, root), [])


if __name__ == "__main__":
    unittest.main()
