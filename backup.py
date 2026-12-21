"""
Nverse Scheduling — Automated Database Backup
==============================================
Run this script manually or via Windows Task Scheduler to create a
timestamped backup of the SQLite database.

Keeps the most recent KEEP_BACKUPS copies and deletes older ones automatically.

Usage:
    python backup.py

Task Scheduler setup:
    Action:  Start a program
    Program: C:/path/to/venv/Scripts/python.exe   (or just python if on PATH)
    Args:    C:/Users/wilsones3/nverse-scheduling-system/backup.py
    Start in: C:/Users/wilsones3/nverse-scheduling-system
"""

import os
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

# ── Configuration ─────────────────────────────────────────────────────────────

# Source database (relative to this script's directory)
DB_PATH = Path(__file__).parent / "instance" / "nverse.db"

# Where backups are saved — change to a OneDrive/Google Drive folder for offsite
BACKUP_DIR = Path(__file__).parent / "backups"

# Number of backup files to keep; older ones are auto-deleted
KEEP_BACKUPS = 14

# ── Backup logic ──────────────────────────────────────────────────────────────

def run_backup():
    if not DB_PATH.exists():
        print(f"ERROR: Database not found at {DB_PATH}", file=sys.stderr)
        sys.exit(1)

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = BACKUP_DIR / f"nverse_backup_{timestamp}.db"

    # SQLite online backup API — consistent snapshot even if app is running
    src = sqlite3.connect(str(DB_PATH))
    dst = sqlite3.connect(str(dest))
    src.backup(dst)
    src.close()
    dst.close()

    size_kb = dest.stat().st_size // 1024
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Backup saved: {dest.name} ({size_kb} KB)")

    # Prune old backups
    backups = sorted(BACKUP_DIR.glob("nverse_backup_*.db"))
    to_delete = backups[:-KEEP_BACKUPS] if len(backups) > KEEP_BACKUPS else []
    for old in to_delete:
        old.unlink()
        print(f"  Deleted old backup: {old.name}")

    print(f"  {len(backups) - len(to_delete)} backup(s) retained.")


if __name__ == "__main__":
    run_backup()
