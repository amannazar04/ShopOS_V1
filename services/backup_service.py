"""
ShopOS — Backup Service
Copies shop.db to a backup folder with a timestamped filename.
"""

import shutil
from datetime import datetime
from pathlib import Path
from config import DB_PATH


def auto_backup(backup_folder: str) -> str | None:
    """
    Copy shop.db → backup_folder/shop_YYYYMMDD_HHMMSS.db
    Returns the path of the backup file, or None on failure.
    """
    dest_dir = Path(backup_folder)
    if not dest_dir.exists():
        try:
            dest_dir.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            print(f"Backup folder creation failed: {e}")
            return None

    if not DB_PATH.exists():
        return None

    timestamp   = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_name = f"shop_{timestamp}.db"
    dest_path   = dest_dir / backup_name

    try:
        shutil.copy2(DB_PATH, dest_path)
        print(f"Backup saved: {dest_path}")
        return str(dest_path)
    except Exception as e:
        print(f"Backup failed: {e}")
        return None


def manual_backup(dest_path: str) -> bool:
    """Copy shop.db to a specific file path chosen by the user."""
    try:
        shutil.copy2(DB_PATH, dest_path)
        return True
    except Exception:
        return False


def restore_backup(source_path: str) -> bool:
    """Replace current shop.db with a backup file."""
    try:
        shutil.copy2(source_path, DB_PATH)
        return True
    except Exception:
        return False


def list_backups(backup_folder: str) -> list:
    """Return list of backup files sorted newest first."""
    folder = Path(backup_folder)
    if not folder.exists():
        return []
    files = sorted(folder.glob("shop_*.db"), reverse=True)
    return [str(f) for f in files]
