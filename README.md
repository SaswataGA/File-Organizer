# 🗂️ Smart File Organizer & Auto-Backup Tool

A command-line tool that tidies up messy directories, detects duplicate files by content, creates timestamped zip backups with automatic retention, and can safely undo the last organize operation — built with pure Python (no external dependencies).

![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![Tests](https://img.shields.io/badge/Tests-19%20passing-brightgreen)
![License](https://img.shields.io/badge/License-MIT-green)

## 📸 Example

```
$ python main.py organize --source ~/Downloads --dry-run

Would move: /Downloads/mystery.xyz -> /Downloads/Other/mystery.xyz
Would move: /Downloads/vacation.jpg -> /Downloads/Images/vacation.jpg
Would move: /Downloads/resume.pdf -> /Downloads/Documents/resume.pdf

Would move 3 file(s) total.
(Dry run — no files were actually moved. Re-run without --dry-run to apply.)

$ python main.py dedupe --source ~/Downloads

Found 1 group(s) of duplicates (1 redundant file(s)):

Hash e451271874a6...
    /Downloads/vacation_copy.jpg
    /Downloads/vacation.jpg

Run again with --delete to remove duplicates (keeping the first copy of each).
```

> *(Replace this section with a real terminal recording/GIF once you've used it on your own Downloads folder.)*

## ✨ Features

- **Organize by category** — sorts files into `Images/`, `Documents/`, `Videos/`, `Audio/`, `Code/`, `Archives/`, `Installers/`, `Other/` based on a fully configurable JSON rules file
- **Organize by date** — optional `--by-date` flag adds `Year/Month` subfolders for time-based archiving
- **Dry-run mode** — preview every move before committing to it
- **Safe undo** — every organize operation is logged, and can be fully reversed with one command
- **Duplicate detection** — SHA-256 content hashing (not just filename matching) finds true duplicates, with a size-based pre-filter for speed on large directories
- **Automated backups** — timestamped zip archives with a configurable retention policy (auto-prunes old backups)
- **Backup restore** — extract any past backup back to disk
- **Collision-safe** — never silently overwrites a file; automatically renames on conflict
- **Zero external dependencies**, fully logged, 19 automated unit tests

## 🛠️ Technologies

- **Python 3.8+** (standard library only: `os`, `shutil`, `pathlib`, `hashlib`, `zipfile`, `json`, `argparse`, `logging`)
- **pytest** for testing (dev dependency only)

## 📂 Folder Structure

```
file-organizer/
├── main.py                              # Entry point
├── requirements.txt
├── .gitignore
├── LICENSE
├── README.md
├── config/
│   └── rules.json                       # Extension -> category mapping (user-editable)
├── src/
│   └── file_organizer/
│       ├── __init__.py
│       ├── cli.py                       # Argparse CLI + command handlers
│       ├── config.py                    # Rules loading
│       ├── organizer.py                 # Core organize + undo logic
│       ├── backup.py                    # Zip backup creation, retention, restore
│       ├── dedupe.py                    # SHA-256 duplicate detection
│       ├── exceptions.py                # Custom exception hierarchy
│       └── utils.py                     # Logging, hashing, size formatting
└── tests/
    └── test_file_organizer.py           # 19 unit tests
```

Runtime data (undo log, app log) is stored in `~/.file_organizer/` so it works regardless of which directory you run the tool from.

## ⚙️ Installation

```bash
git clone https://github.com/<your-username>/file-organizer.git
cd file-organizer

python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

pip install -r requirements.txt   # only needed to run tests
```

## 🚀 Usage

```bash
# Preview an organize operation without moving anything
python main.py organize --source ~/Downloads --dry-run

# Actually organize the directory
python main.py organize --source ~/Downloads

# Organize with year/month subfolders too
python main.py organize --source ~/Downloads --by-date

# Made a mistake? Undo the last organize operation
python main.py undo

# Find duplicate files (report only)
python main.py dedupe --source ~/Downloads

# Find AND delete duplicates (keeps one copy of each)
python main.py dedupe --source ~/Downloads --delete

# Create a backup, keeping only the 5 most recent
python main.py backup --source ~/Documents --destination ~/Backups --keep 5

# List existing backups
python main.py list-backups --destination ~/Backups

# Restore a backup
python main.py restore --backup-file ~/Backups/backup_Documents_20260701_120000.zip --restore-to ~/Restored

python main.py --help
```

### Customizing organize rules

Edit `config/rules.json` to add your own categories/extensions:
```json
{
  "Images": ["jpg", "jpeg", "png"],
  "Design": ["psd", "ai", "fig", "sketch"]
}
```
No code changes needed — the tool reads this file at runtime.

## ✅ Running Tests

```bash
python -m pytest tests/ -v
```
All 19 tests should pass, covering organize/undo, backup creation/pruning/restore, and duplicate detection — all using temporary directories so your real files are never touched during testing.

## 📐 Requirements

- Python 3.8 or higher
- No external packages required to run the app (pytest only needed for running tests)

## 🔭 Future Improvements

- [ ] `--watch` mode using `watchdog` for real-time folder monitoring
- [ ] Cloud backup targets (S3, Google Drive API)
- [ ] Scheduled backups via cron/Task Scheduler integration guide
- [ ] GUI front-end using `tkinter` or a Django web dashboard
- [ ] Compression-level and encryption options for backups

## 📄 License

MIT License — see [LICENSE](LICENSE).

## 👤 Author

**Your Name** — [GitHub](https://github.com/<your-username>) · [LinkedIn](https://linkedin.com/in/<your-username>)

## 🙏 Acknowledgements

Project #2 of a self-directed software engineering portfolio roadmap covering Python, SQL, Java, and Django.
