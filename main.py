#!/usr/bin/env python3
"""
Entry point for the Smart File Organizer & Auto-Backup Tool.

Run with:
    python main.py organize --source ~/Downloads --dry-run
    python main.py organize --source ~/Downloads
    python main.py undo
    python main.py backup --source ~/Documents --destination ~/Backups --keep 5
    python main.py dedupe --source ~/Downloads
    python main.py --help
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from file_organizer.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
