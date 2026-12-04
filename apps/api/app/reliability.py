"""Consistent SQLite snapshots, including committed WAL data."""
import os
import re
import sqlite3
import tempfile
from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing

_PATTERN = re.compile(r'orion_\d{8}_\d{6}(?:_\d{6})?\.db')

def snapshot(source, directory):
    source = Path(source).resolve(strict=True)
    directory = Path(directory)
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    name = datetime.now(timezone.utc).strftime('orion_%Y%m%d_%H%M%S_%f.db')
    dest = directory / name
    fd, temp = tempfile.mkstemp(prefix='.snapshot-', dir=directory)
    os.close(fd)
    try:
        with closing(sqlite3.connect(source.as_uri()+'?mode=ro', uri=True, timeout=5)) as src, closing(sqlite3.connect(temp)) as dst:
            src.backup(dst)
            if dst.execute('PRAGMA quick_check').fetchall() != [('ok',)]:
                raise ValueError('SQLite snapshot failed integrity check')
        os.replace(temp, dest)
        return dest
    finally:
        Path(temp).unlink(missing_ok=True)

def prune(directory, cutoff):
    count = 0
    for path in Path(directory).iterdir():
        if _PATTERN.fullmatch(path.name) and not path.is_symlink() and path.is_file() and path.stat().st_mtime < cutoff:
            path.unlink()
            count += 1
    return count

def backup_file(directory, name):
    if not _PATTERN.fullmatch(name):
        raise ValueError('Invalid backup filename')
    path = Path(directory) / name
    if path.is_symlink() or not path.is_file():
        raise FileNotFoundError(name)
    return path


def list_snapshots(directory):
    directory = Path(directory)
    if not directory.is_dir():
        return []
    return sorted((p.name for p in directory.iterdir() if _PATTERN.fullmatch(p.name) and not p.is_symlink() and p.is_file()), reverse=True)


def restore_to_new_file(directory, name, destination):
    """Recover into a NEW file only; never overwrite a running database."""
    source = backup_file(directory, name)
    destination = Path(destination)
    fd = os.open(destination, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)
    try:
        with closing(sqlite3.connect(source.resolve().as_uri()+'?mode=ro', uri=True)) as src, closing(sqlite3.connect(destination)) as dst:
            src.backup(dst)
            if dst.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
                raise ValueError('Restored database failed integrity check')
        return destination
    except BaseException:
        destination.unlink(missing_ok=True)
        raise
