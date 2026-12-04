"""Offline recovery: create a separate SQLite file for inspection."""
import argparse
from app.reliability import restore_to_new_file
if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('backup_directory'); p.add_argument('filename'); p.add_argument('new_database')
    a = p.parse_args()
    print(restore_to_new_file(a.backup_directory, a.filename, a.new_database))
