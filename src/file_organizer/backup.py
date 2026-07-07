"""
Backup module: creates timestamped zip archives of a directory and
enforces a retention policy (keep only the N most recent backups).
"""

import logging
import zipfile
from datetime import datetime
from pathlib import Path
from typing import List

from file_organizer.exceptions import BackupError, InvalidPathError

logger = logging.getLogger("file_organizer")

BACKUP_PREFIX = "backup_"
TIMESTAMP_FORMAT = "%Y%m%d_%H%M%S"


class BackupManager:
    """Handles creating, listing, and pruning zip backups of a source directory."""

    def __init__(self, destination_dir: str):
        self.destination_dir = Path(destination_dir)

    def create_backup(self, source_dir: str) -> Path:
        """
        Create a timestamped zip archive of `source_dir` inside
        `self.destination_dir`. Returns the path to the created zip file.
        """
        source = Path(source_dir)
        if not source.exists() or not source.is_dir():
            raise InvalidPathError(f"Source directory does not exist: {source_dir}")

        self.destination_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime(TIMESTAMP_FORMAT)
        archive_name = f"{BACKUP_PREFIX}{source.name}_{timestamp}.zip"
        archive_path = self.destination_dir / archive_name

        try:
            with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as zf:
                for file in source.rglob("*"):
                    if file.is_file():
                        zf.write(file, arcname=file.relative_to(source))
        except OSError as exc:
            raise BackupError(f"Failed to create backup: {exc}") from exc

        logger.info("Created backup: %s", archive_path)
        return archive_path

    def list_backups(self) -> List[Path]:
        """Return all backup zip files in the destination directory, oldest first."""
        if not self.destination_dir.exists():
            return []
        backups = sorted(
            self.destination_dir.glob(f"{BACKUP_PREFIX}*.zip"),
            key=lambda p: p.stat().st_mtime,
        )
        return backups

    def prune_old_backups(self, keep: int) -> List[Path]:
        """
        Delete all but the `keep` most recent backups.
        Returns the list of deleted file paths.
        """
        backups = self.list_backups()
        if keep < 0:
            raise ValueError("`keep` must be zero or a positive integer.")

        num_to_delete = max(0, len(backups) - keep)
        to_delete = backups[:num_to_delete]

        deleted = []
        for backup in to_delete:
            backup.unlink()
            deleted.append(backup)
            logger.info("Pruned old backup: %s", backup)

        return deleted

    def restore_backup(self, backup_path: str, restore_to: str) -> None:
        """Extract a backup zip file to a target directory."""
        archive = Path(backup_path)
        if not archive.exists():
            raise InvalidPathError(f"Backup file not found: {backup_path}")

        target = Path(restore_to)
        target.mkdir(parents=True, exist_ok=True)

        try:
            with zipfile.ZipFile(archive, "r") as zf:
                zf.extractall(target)
        except zipfile.BadZipFile as exc:
            raise BackupError(f"Backup file is corrupted: {exc}") from exc

        logger.info("Restored backup %s to %s", archive, target)
