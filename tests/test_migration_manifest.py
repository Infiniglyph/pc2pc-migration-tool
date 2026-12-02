"""Synthetic fixtures only: never inspect user data or require a network."""
import copy
import importlib.util
import json
from pathlib import Path
import shutil
import stat
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("inventory", Path(__file__).parents[1] / "tools" / "migration_manifest.py")
tool = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(tool)


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="pc2pc-synthetic-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source, self.destination = self.root / "source", self.root / "copy"
        (self.source / "nested").mkdir(parents=True)
        (self.source / "empty").mkdir()
        (self.source / "nested" / "data.bin").write_bytes(bytes(range(256)) * 2048)
        (self.source / "notes.txt").write_text("synthetic fixture\n", encoding="utf-8")
        self.mapping = self.root / "mapping.json"
        self.mapping.write_text(json.dumps({"schema_version": 1, "items": [{"id": "project", "source": "source", "destination": "copy"}]}))
        self.inventory = self.root / "inventory.json"

    def capture(self):
        return tool.create(self.mapping, self.inventory)

    def clone(self):
        shutil.copytree(self.source, self.destination)

    def altered_inventory(self, change):
        data = json.loads(self.inventory.read_text(encoding="utf-8"))
        change(data)
        self.inventory.write_text(json.dumps(data), encoding="utf-8")

    def test_copy_verified_and_no_absolute_source_exported(self):
        self.assertEqual(self.capture()["files"], 2)
        self.clone()
        self.assertEqual(tool.verify(self.mapping, self.inventory)["status"], "verified")
        self.assertNotIn(str(self.root), self.inventory.read_text(encoding="utf-8"))
        self.assertIn("empty", json.loads(self.inventory.read_text())["items"][0]["directories"])

    def test_deterministic_output_and_no_overwrite(self):
        self.capture()
        second = self.root / "second.json"
        tool.create(self.mapping, second)
        self.assertEqual(self.inventory.read_bytes(), second.read_bytes())
        original = self.inventory.read_bytes()
        with self.assertRaises(tool.InventoryError):
            self.capture()
        self.assertEqual(self.inventory.read_bytes(), original)

    def test_same_length_tampering_rejected(self):
        self.capture()
        self.clone()
        path = self.destination / "nested" / "data.bin"
        path.write_bytes(b"x" * path.stat().st_size)
        with self.assertRaises(tool.InventoryError):
            tool.verify(self.mapping, self.inventory)

    def test_extra_missing_and_missing_empty_directory_rejected(self):
        self.capture()
        self.clone()
        extra = self.destination / "extra.txt"
        extra.write_text("extra")
        with self.assertRaises(tool.InventoryError):
            tool.verify(self.mapping, self.inventory)
        extra.unlink()  # Removes only this synthetic fixture file.
        (self.destination / "empty").rmdir()
        with self.assertRaises(tool.InventoryError):
            tool.verify(self.mapping, self.inventory)

    def test_unsafe_manifest_paths_rejected(self):
        self.capture()
        self.clone()
        original = json.loads(self.inventory.read_text())
        for unsafe in ("../outside", "/absolute", "C:/absolute", "a\\..\\b", "x:y", "CON.txt", "a//b", "a/./b", "name. ", "a\nfile"):
            with self.subTest(path=unsafe):
                data = copy.deepcopy(original)
                data["items"][0]["files"][0]["path"] = unsafe
                self.inventory.write_text(json.dumps(data))
                with self.assertRaises(tool.InventoryError):
                    tool.verify(self.mapping, self.inventory)

    def test_duplicate_and_case_colliding_manifest_paths_rejected(self):
        self.capture()
        self.clone()
        for upper in (False, True):
            data = json.loads(self.inventory.read_text())
            duplicate = copy.deepcopy(data["items"][0]["files"][0])
            if upper:
                duplicate["path"] = duplicate["path"].upper()
            data["items"][0]["files"].append(duplicate)
            with self.assertRaises(tool.InventoryError):
                tool.validate_inventory(data)

    def test_output_inside_source_excluded_from_copy_inventory(self):
        inside = self.source / "snapshot.json"
        tool.create(self.mapping, inside)
        self.clone()
        self.assertEqual(tool.verify(self.mapping, inside)["status"], "verified")
        data = json.loads(inside.read_text())
        self.assertEqual(data["items"][0]["excluded_paths"], ["snapshot.json"])
        self.assertNotIn("snapshot.json", [entry["path"] for entry in data["items"][0]["files"]])

    def test_source_drift_detected_before_publication(self):
        original = tool.hash_stable
        changed = False

        def changing(path):
            nonlocal changed
            result = original(path)
            if not changed:
                (self.source / "new-during-capture.txt").write_text("new fixture file")
                changed = True
            return result

        with patch.object(tool, "hash_stable", side_effect=changing):
            with self.assertRaises(tool.InventoryError):
                self.capture()
        self.assertFalse(self.inventory.exists())

    def test_symlink_source_rejected(self):
        link = self.source / "link.txt"
        try:
            link.symlink_to(self.source / "notes.txt")
        except (OSError, NotImplementedError):
            self.skipTest("This Windows account cannot create symbolic links")
        with self.assertRaises(tool.InventoryError):
            self.capture()

    def test_overlapping_roots_and_duplicate_json_keys_rejected(self):
        self.mapping.write_text('{"schema_version":1,"items":[{"id":"one","source":"source","destination":"copy"},{"id":"two","source":"source/nested","destination":"copy-two"}]}')
        with self.assertRaises(tool.InventoryError):
            self.capture()
        self.mapping.write_text('{"schema_version":1,"schema_version":1,"items":[]}')
        with self.assertRaises(tool.InventoryError):
            self.capture()

    def test_source_and_copy_roots_must_not_overlap(self):
        for destination in ("source", "source/nested", "."):
            with self.subTest(destination=destination):
                self.mapping.write_text(json.dumps({"schema_version": 1, "items": [{"id": "project", "source": "source", "destination": destination}]}))
                with self.assertRaises(tool.InventoryError):
                    self.capture()
        self.assertFalse(self.inventory.exists())

    def test_earlier_item_drift_detected_while_later_item_hashes(self):
        second = self.root / "source-two"
        second.mkdir()
        (second / "later.txt").write_text("later fixture")
        self.mapping.write_text(json.dumps({"schema_version": 1, "items": [
            {"id": "a", "source": "source", "destination": "copy"},
            {"id": "b", "source": "source-two", "destination": "copy-two"}
        ]}))
        original = tool.hash_stable

        def changing(path):
            result = original(path)
            if path.parent == second:
                (self.source / "notes.txt").write_text("changed after first item was hashed")
            return result

        with patch.object(tool, "hash_stable", side_effect=changing):
            with self.assertRaises(tool.InventoryError):
                self.capture()
        self.assertFalse(self.inventory.exists())

    def test_windows_junction_tag_rejected_but_cloud_tag_not_a_link(self):
        self.assertTrue(tool.linked(SimpleNamespace(st_mode=stat.S_IFDIR, st_reparse_tag=0xA0000003)))
        self.assertFalse(tool.linked(SimpleNamespace(st_mode=stat.S_IFREG, st_reparse_tag=0x9000001A)))


if __name__ == "__main__":
    unittest.main()
