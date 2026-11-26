# CampusConnect V4 — Final Edition candidate
Independent, AI-assisted reconstruction and enhancement of an undergraduate student portal. Fictional data only; not an official university system.

## Windows setup
Extract to a new folder, open it in VS Code, and run:
```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```
Open http://127.0.0.1:5000. Demo accounts admin, faculty, student use `Demo123!`. Change passwords for non-demo use. The database is generated on first start; V3 data is not automatically imported. Do not expose this development server to the internet.

## V4 changes
Retains all 13 management modules. Adds related-record selection lists, server validation, database triggers, profile account creation, password change, persistent local session key, printable assessment summaries, and offline backup/restore. Assessment averages are equal-weight, not official grades or GPA/CGPA; the source schema has no credits or semester-specific course history. Timetable validation checks identical start slots, not duration overlap. Dropdowns are native HTML, not custom searchable widgets.

## Tests
Run `python -m unittest discover -s tests -v` after installing dependencies. Database and validation tests were executed during packaging; HTTP tests require Flask, unavailable in packaging environment. See docs/test-results.txt. Browser acceptance and regression testing are required before publication. 

## Backup
`python backup.py backup campus-backup.db`. Stop the server before restoring; rename existing campus.db and run `python backup.py restore campus-backup.db`. Keep backups private. Do not publish database files, session keys, or real records.
