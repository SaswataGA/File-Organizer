"""
Core file organization logic.

Moves files from a flat source directory into category subfolders
(optionally further split by year/month), while recording every move in
a JSON "undo log" so the operation can be safely reversed.
"""

import json
import logging
import shutil
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from file_organizer.config import load_rules, build_extension_lookup
from file_organizer.exceptions import InvalidPathError, UndoError

logger = logging.getLogger("file_organizer")

UNCATEGORIZED = "Other"


class FileOrganizer:
    """Organizes files in a directory into category (and optionally date) subfolders."""

    def __init__(self, undo_log_path: str, rules_path: Optional[Path] = None):
        self.undo_log_path = Path(undo_log_path)
        rules = load_rules(rules_path) if rules_path else load_rules()
        self.extension_lookup = build_extension_lookup(rules)

    def _category_for(self, filepath: Path) -> str:
        """Determine which category a file belongs to based on its extension."""
        ext = filepath.suffix.lower().lstrip(".")
        return self.extension_lookup.get(ext, UNCATEGORIZED)

    def organize(
        self,
        source_dir: str,
        by_date: bool = False,
        dry_run: bool = False,
    ) -> List[Dict[str, str]]:
        """
        Organize all files directly inside `source_dir` into category
        subfolders (e.g. source_dir/Images/photo.jpg).

        If `by_date` is True, an additional year/month layer is added:
        source_dir/Images/2026/07/photo.jpg

        If `dry_run` is True, no files are actually moved — the planned
        moves are only printed/returned, which lets the user preview
        the operation safely first.

        Returns a list of move records: [{"from": ..., "to": ...}, ...]
        """
        source = Path(source_dir)
        if not source.exists() or not source.is_dir():
            raise InvalidPathError(f"Source directory does not exist: {source_dir}")

        moves = []
        # Only organize files directly in source_dir, not in subfolders we just created,
        # to avoid accidentally re-organizing already-organized files.
        files = [f for f in source.iterdir() if f.is_file()]

        for filepath in files:
            category = self._category_for(filepath)
            dest_dir = source / category

            if by_date:
                mtime = datetime.fromtimestamp(filepath.stat().st_mtime)
                dest_dir = dest_dir / f"{mtime.year:04d}" / f"{mtime.month:02d}"

            dest_path = dest_dir / filepath.name

            # Avoid overwriting a file with the same name in the destination
            dest_path = self._resolve_name_collision(dest_path)

            moves.append({"from": str(filepath), "to": str(dest_path)})

            if not dry_run:
                dest_dir.mkdir(parents=True, exist_ok=True)
                shutil.move(str(filepath), str(dest_path))
                logger.info("Moved %s -> %s", filepath, dest_path)

        if not dry_run and moves:
            self._write_undo_log(moves)

        return moves

    @staticmethod
    def _resolve_name_collision(dest_path: Path) -> Path:
        """
        If a file with the same name already exists at the destination,
        append a numeric suffix, e.g. photo.jpg -> photo_1.jpg -> photo_2.jpg
        """
        if not dest_path.exists():
            return dest_path

        stem, suffix = dest_path.stem, dest_path.suffix
        counter = 1
        candidate = dest_path.with_name(f"{stem}_{counter}{suffix}")
        while candidate.exists():
            counter += 1
            candidate = dest_path.with_name(f"{stem}_{counter}{suffix}")
        return candidate

    def _write_undo_log(self, moves: List[Dict[str, str]]) -> None:
        """Persist the list of moves so `undo()` can reverse them later."""
        self.undo_log_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.undo_log_path, "w", encoding="utf-8") as f:
            json.dump({"timestamp": datetime.now().isoformat(), "moves": moves}, f, indent=2)
        logger.info("Undo log written to %s (%d moves)", self.undo_log_path, len(moves))

    def undo(self) -> int:
        """
        Reverse the most recent organize() operation by moving every file
        back to its original location, using the undo log.

        Returns the number of files successfully restored.
        Raises UndoError if there is no log or it's corrupted.
        """
        if not self.undo_log_path.exists():
            raise UndoError("No undo log found. Nothing to undo.")

        try:
            with open(self.undo_log_path, "r", encoding="utf-8") as f:
                log_data = json.load(f)
            moves = log_data["moves"]
        except (json.JSONDecodeError, KeyError) as exc:
            raise UndoError(f"Undo log is corrupted: {exc}") from exc

        restored = 0
        for move in reversed(moves):
            src = Path(move["to"])
            dest = Path(move["from"])
            if src.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(src), str(dest))
                restored += 1
                logger.info("Restored %s -> %s", src, dest)
            else:
                logger.warning("Could not restore %s (file no longer exists there)", src)

        # Clear the log after a successful undo so it can't be applied twice.
        self.undo_log_path.unlink()
        return restored
