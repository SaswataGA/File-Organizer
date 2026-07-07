"""
Command-line interface for the Smart File Organizer & Auto-Backup Tool.
"""

import argparse
import sys
import logging
from pathlib import Path

from file_organizer.organizer import FileOrganizer
from file_organizer.backup import BackupManager
from file_organizer.dedupe import DuplicateFinder
from file_organizer.utils import setup_logging, human_readable_size
from file_organizer.exceptions import FileOrganizerError

APP_DATA_DIR = Path.home() / ".file_organizer"
UNDO_LOG_PATH = APP_DATA_DIR / "last_organize.json"
LOG_FILE_PATH = APP_DATA_DIR / "app.log"


def build_parser() -> argparse.ArgumentParser:
    """Construct the argparse CLI parser with all subcommands."""
    parser = argparse.ArgumentParser(
        prog="file-organizer",
        description="Organize messy directories, back them up, and find duplicate files.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # organize
    org_p = subparsers.add_parser("organize", help="Sort files in a directory into category folders")
    org_p.add_argument("--source", required=True, help="Directory to organize")
    org_p.add_argument("--by-date", action="store_true", help="Also split into year/month subfolders")
    org_p.add_argument("--dry-run", action="store_true", help="Preview moves without actually moving files")

    # undo
    subparsers.add_parser("undo", help="Undo the most recent organize operation")

    # backup
    backup_p = subparsers.add_parser("backup", help="Create a timestamped zip backup of a directory")
    backup_p.add_argument("--source", required=True, help="Directory to back up")
    backup_p.add_argument("--destination", required=True, help="Where to store the backup zip")
    backup_p.add_argument("--keep", type=int, default=5, help="Number of recent backups to retain (default: 5)")

    # list-backups
    list_backups_p = subparsers.add_parser("list-backups", help="List existing backups")
    list_backups_p.add_argument("--destination", required=True, help="Backup directory to inspect")

    # restore
    restore_p = subparsers.add_parser("restore", help="Restore a backup zip to a directory")
    restore_p.add_argument("--backup-file", required=True, help="Path to the backup zip file")
    restore_p.add_argument("--restore-to", required=True, help="Directory to restore files into")

    # dedupe
    dedupe_p = subparsers.add_parser("dedupe", help="Find (and optionally delete) duplicate files")
    dedupe_p.add_argument("--source", required=True, help="Directory to scan for duplicates")
    dedupe_p.add_argument("--delete", action="store_true", help="Delete duplicates, keeping one copy of each")

    return parser


def main(argv=None) -> int:
    """Main CLI entry point. Returns an exit code (0 = success, 1 = error)."""
    parser = build_parser()
    args = parser.parse_args(argv)

    APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
    logger = setup_logging(str(LOG_FILE_PATH))

    try:
        if args.command == "organize":
            organizer = FileOrganizer(undo_log_path=str(UNDO_LOG_PATH))
            moves = organizer.organize(args.source, by_date=args.by_date, dry_run=args.dry_run)

            if not moves:
                print("No files to organize — directory is already tidy (or empty).")
                return 0

            verb = "Would move" if args.dry_run else "Moved"
            for move in moves:
                print(f"{verb}: {move['from']} -> {move['to']}")

            print(f"\n{verb} {len(moves)} file(s) total.")
            if args.dry_run:
                print("(Dry run — no files were actually moved. Re-run without --dry-run to apply.)")
            else:
                print("Run `file-organizer undo` to reverse this operation if needed.")

        elif args.command == "undo":
            organizer = FileOrganizer(undo_log_path=str(UNDO_LOG_PATH))
            restored = organizer.undo()
            print(f"Restored {restored} file(s) to their original locations.")

        elif args.command == "backup":
            manager = BackupManager(args.destination)
            archive_path = manager.create_backup(args.source)
            size = human_readable_size(archive_path.stat().st_size)
            print(f"Backup created: {archive_path} ({size})")

            deleted = manager.prune_old_backups(keep=args.keep)
            if deleted:
                print(f"Pruned {len(deleted)} old backup(s), keeping the {args.keep} most recent.")

        elif args.command == "list-backups":
            manager = BackupManager(args.destination)
            backups = manager.list_backups()
            if not backups:
                print("No backups found.")
            else:
                print(f"{'Backup File':<50}{'Size':>10}")
                print("-" * 60)
                for b in backups:
                    size = human_readable_size(b.stat().st_size)
                    print(f"{b.name:<50}{size:>10}")

        elif args.command == "restore":
            manager = BackupManager(destination_dir=str(Path(args.backup_file).parent))
            manager.restore_backup(args.backup_file, args.restore_to)
            print(f"Restored backup to {args.restore_to}")

        elif args.command == "dedupe":
            finder = DuplicateFinder()
            duplicates = finder.find_duplicates(args.source)

            if not duplicates:
                print("No duplicate files found.")
                return 0

            total_dupes = sum(len(paths) - 1 for paths in duplicates.values())
            print(f"Found {len(duplicates)} group(s) of duplicates ({total_dupes} redundant file(s)):\n")
            for file_hash, paths in duplicates.items():
                print(f"Hash {file_hash[:12]}...")
                for p in paths:
                    print(f"    {p}")
                print()

            if args.delete:
                deleted = finder.delete_duplicates(duplicates)
                print(f"Deleted {len(deleted)} duplicate file(s), keeping one copy of each.")
            else:
                print("Run again with --delete to remove duplicates (keeping the first copy of each).")

        return 0

    except FileOrganizerError as exc:
        logger.error("Handled application error: %s", exc)
        print(f"Error: {exc}")
        return 1
    except Exception as exc:  # noqa: BLE001 - top-level safety net
        logger.exception("Unexpected error")
        print(f"Unexpected error: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
