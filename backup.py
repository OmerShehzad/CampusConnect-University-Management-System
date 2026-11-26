"""Offline backup and restore; stop the server before restoring."""
import argparse,sqlite3
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('action',choices=['backup','restore']);p.add_argument('file',type=Path);a=p.parse_args();db=Path(__file__).with_name('campus.db');src,dst=(db,a.file) if a.action=='backup' else (a.file,db)
if not src.is_file() or dst.exists(): p.error('Source must exist and destination must not exist. For restore, rename the existing campus.db first.')
with sqlite3.connect(src) as s,sqlite3.connect(dst) as d:
    if s.execute('PRAGMA integrity_check').fetchone()[0]!='ok': raise SystemExit('Invalid source database')
    s.backup(d)
print('Completed:',dst)
