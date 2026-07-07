"""
Unit tests for the Smart File Organizer & Auto-Backup Tool.

Run with:
    python -m pytest tests/ -v

All tests use temporary directories (via tempfile) so they never touch
real user files and always run in a clean, isolated environment.
"""

import os
import sys
import json
import tempfile
import shutil
import unittest
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from file_organizer.organizer import FileOrganizer
from file_organizer.backup import BackupManager
from file_organizer.dedupe import DuplicateFinder
from file_organizer.config import load_rules, build_extension_lookup
from file_organizer.exceptions import InvalidPathError, UndoError


def make_file(path: Path, content: str = "test content") -> None:
    """Helper: create a file with the given content, creating parent dirs as needed."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)


class TestConfig(unittest.TestCase):
    """Tests for rules loading and extension lookup building."""

    def test_build_extension_lookup_flips_mapping_correctly(self):
        rules = {"Images": ["jpg", "png"], "Documents": ["pdf"]}
        lookup = build_extension_lookup(rules)
        self.assertEqual(lookup["jpg"], "Images")
        self.assertEqual(lookup["png"], "Images")
        self.assertEqual(lookup["pdf"], "Documents")

    def test_load_rules_returns_fallback_when_file_missing(self):
        rules = load_rules(Path("/nonexistent/path/rules.json"))
        self.assertIn("Images", rules)
        self.assertIn("Documents", rules)


class TestFileOrganizer(unittest.TestCase):
    """Tests for organize() and undo() in organizer.py."""

    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.undo_log = os.path.join(self.tmp_dir, "undo.json")
        self.organizer = FileOrganizer(undo_log_path=self.undo_log)

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_organize_raises_on_missing_source(self):
        with self.assertRaises(InvalidPathError):
            self.organizer.organize(os.path.join(self.tmp_dir, "does_not_exist"))

    def test_organize_moves_files_into_category_folders(self):
        source = Path(self.tmp_dir) / "messy"
        make_file(source / "photo.jpg")
        make_file(source / "report.pdf")

        moves = self.organizer.organize(str(source))

        self.assertEqual(len(moves), 2)
        self.assertTrue((source / "Images" / "photo.jpg").exists())
        self.assertTrue((source / "Documents" / "report.pdf").exists())
        self.assertFalse((source / "photo.jpg").exists())

    def test_organize_dry_run_does_not_move_files(self):
        source = Path(self.tmp_dir) / "messy2"
        make_file(source / "photo.jpg")

        moves = self.organizer.organize(str(source), dry_run=True)

        self.assertEqual(len(moves), 1)
        # File should still be in its original location
        self.assertTrue((source / "photo.jpg").exists())
        self.assertFalse((source / "Images" / "photo.jpg").exists())

    def test_organize_unknown_extension_goes_to_other(self):
        source = Path(self.tmp_dir) / "messy3"
        make_file(source / "weirdfile.xyz123")

        self.organizer.organize(str(source))
        self.assertTrue((source / "Other" / "weirdfile.xyz123").exists())

    def test_organize_handles_name_collision(self):
        source = Path(self.tmp_dir) / "messy4"
        make_file(source / "a.jpg", "first")
        # Pre-create a colliding file already in the destination
        make_file(source / "Images" / "a.jpg", "already there")

        self.organizer.organize(str(source))

        # Original file should be renamed to avoid overwriting
        self.assertTrue((source / "Images" / "a_1.jpg").exists())
        self.assertTrue((source / "Images" / "a.jpg").exists())

    def test_undo_restores_files_to_original_location(self):
        source = Path(self.tmp_dir) / "messy5"
        make_file(source / "photo.jpg")

        self.organizer.organize(str(source))
        self.assertTrue((source / "Images" / "photo.jpg").exists())

        restored = self.organizer.undo()

        self.assertEqual(restored, 1)
        self.assertTrue((source / "photo.jpg").exists())
        self.assertFalse((source / "Images" / "photo.jpg").exists())

    def test_undo_raises_when_no_log_exists(self):
        with self.assertRaises(UndoError):
            self.organizer.undo()

    def test_organize_by_date_creates_year_month_folders(self):
        source = Path(self.tmp_dir) / "messy6"
        make_file(source / "photo.jpg")

        from datetime import datetime
        now = datetime.now()

        self.organizer.organize(str(source), by_date=True)

        expected_path = source / "Images" / f"{now.year:04d}" / f"{now.month:02d}" / "photo.jpg"
        self.assertTrue(expected_path.exists())


class TestBackupManager(unittest.TestCase):
    """Tests for backup creation, listing, pruning, and restore."""

    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.source_dir = Path(self.tmp_dir) / "source"
        self.backup_dir = Path(self.tmp_dir) / "backups"
        make_file(self.source_dir / "file1.txt", "hello")
        make_file(self.source_dir / "subdir" / "file2.txt", "world")
        self.manager = BackupManager(str(self.backup_dir))

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_create_backup_produces_zip_file(self):
        archive = self.manager.create_backup(str(self.source_dir))
        self.assertTrue(archive.exists())
        self.assertTrue(archive.suffix == ".zip")

    def test_create_backup_raises_on_missing_source(self):
        with self.assertRaises(InvalidPathError):
            self.manager.create_backup(str(Path(self.tmp_dir) / "nope"))

    def test_list_backups_returns_created_backups(self):
        self.manager.create_backup(str(self.source_dir))
        backups = self.manager.list_backups()
        self.assertEqual(len(backups), 1)

    def test_prune_old_backups_keeps_only_n_most_recent(self):
        import time
        for _ in range(3):
            self.manager.create_backup(str(self.source_dir))
            time.sleep(1.1)  # ensure distinct timestamps in filenames

        self.assertEqual(len(self.manager.list_backups()), 3)
        deleted = self.manager.prune_old_backups(keep=1)
        self.assertEqual(len(deleted), 2)
        self.assertEqual(len(self.manager.list_backups()), 1)

    def test_restore_backup_extracts_files(self):
        archive = self.manager.create_backup(str(self.source_dir))
        restore_dir = Path(self.tmp_dir) / "restored"
        self.manager.restore_backup(str(archive), str(restore_dir))

        self.assertTrue((restore_dir / "file1.txt").exists())
        self.assertTrue((restore_dir / "subdir" / "file2.txt").exists())


class TestDuplicateFinder(unittest.TestCase):
    """Tests for content-hash-based duplicate detection."""

    def setUp(self):
        self.tmp_dir = tempfile.mkdtemp()
        self.finder = DuplicateFinder()

    def tearDown(self):
        shutil.rmtree(self.tmp_dir, ignore_errors=True)

    def test_finds_exact_duplicate_content(self):
        source = Path(self.tmp_dir)
        make_file(source / "a.txt", "identical content")
        make_file(source / "b.txt", "identical content")
        make_file(source / "c.txt", "different content")

        duplicates = self.finder.find_duplicates(str(source))

        self.assertEqual(len(duplicates), 1)
        group = list(duplicates.values())[0]
        self.assertEqual(len(group), 2)

    def test_no_duplicates_when_all_files_unique(self):
        source = Path(self.tmp_dir)
        make_file(source / "a.txt", "content A")
        make_file(source / "b.txt", "content B")

        duplicates = self.finder.find_duplicates(str(source))
        self.assertEqual(len(duplicates), 0)

    def test_raises_on_missing_source(self):
        with self.assertRaises(InvalidPathError):
            self.finder.find_duplicates(str(Path(self.tmp_dir) / "nope"))

    def test_delete_duplicates_keeps_one_copy(self):
        source = Path(self.tmp_dir)
        make_file(source / "a.txt", "same")
        make_file(source / "b.txt", "same")
        make_file(source / "c.txt", "same")

        duplicates = self.finder.find_duplicates(str(source))
        deleted = self.finder.delete_duplicates(duplicates)

        self.assertEqual(len(deleted), 2)  # keeps 1 of the 3
        remaining = list(source.glob("*.txt"))
        self.assertEqual(len(remaining), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
