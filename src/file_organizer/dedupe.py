"""
Duplicate file detection using content hashing (SHA-256).

Two files are considered duplicates only if their full content hash
matches — not just their name or size — so this is safe and accurate,
unlike naive name-based duplicate detection.
"""

import logging
from pathlib import Path
from typing import Dict, List

from file_organizer.exceptions import InvalidPathError
from file_organizer.utils import compute_file_hash

logger = logging.getLogger("file_organizer")


class DuplicateFinder:
    """Scans a directory tree and groups files by content hash to find duplicates."""

    def find_duplicates(self, source_dir: str) -> Dict[str, List[Path]]:
        """
        Recursively scan `source_dir` and return a dict mapping each
        content hash that has 2+ files to the list of file paths sharing
        that hash. Hashes with only one file are not included (they're
        not duplicates).
        """
        source = Path(source_dir)
        if not source.exists() or not source.is_dir():
            raise InvalidPathError(f"Source directory does not exist: {source_dir}")

        # First group by file size (cheap) before hashing (expensive) —
        # files with a unique size can never be duplicates, so we skip
        # hashing them entirely. This is a significant optimization for
        # directories with many large, unique files.
        size_groups: Dict[int, List[Path]] = {}
        for filepath in source.rglob("*"):
            if filepath.is_file():
                size_groups.setdefault(filepath.stat().st_size, []).append(filepath)

        hash_groups: Dict[str, List[Path]] = {}
        for size, files in size_groups.items():
            if len(files) < 2:
                continue  # Unique size -> cannot be a duplicate, skip hashing.
            for filepath in files:
                file_hash = compute_file_hash(filepath)
                hash_groups.setdefault(file_hash, []).append(filepath)

        duplicates = {h: paths for h, paths in hash_groups.items() if len(paths) > 1}
        logger.info("Found %d duplicate group(s) in %s", len(duplicates), source_dir)
        return duplicates

    @staticmethod
    def delete_duplicates(duplicates: Dict[str, List[Path]], keep_first: bool = True) -> List[Path]:
        """
        Delete duplicate files, keeping one copy per hash group.

        If `keep_first` is True, the first file found in each group (typically
        the oldest, since os.walk/rglob traversal order tends to reflect
        directory structure) is kept and the rest are deleted.

        Returns a list of deleted file paths.
        """
        deleted = []
        for file_hash, paths in duplicates.items():
            to_keep = paths[0] if keep_first else paths[-1]
            for filepath in paths:
                if filepath != to_keep:
                    filepath.unlink()
                    deleted.append(filepath)
                    logger.info("Deleted duplicate: %s (kept %s)", filepath, to_keep)
        return deleted
