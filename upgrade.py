# Database-level safeguards, including on existing V3-shaped databases.
def install(c):
    for table,condition in {
        'students':"NOT EXISTS(SELECT 1 FROM departments WHERE name=NEW.department) OR (NEW.user_id IS NOT NULL AND NOT EXISTS(SELECT 1 FROM users WHERE id=NEW.user_id AND role='student'))",
        'faculty':"NEW.user_id IS NOT NULL AND NOT EXISTS(SELECT 1 FROM users WHERE id=NEW.user_id AND role='faculty')",
        'attendance':"NEW.status IS NULL OR NEW.day IS NULL OR date(NEW.day,'+0 days') IS NULL OR date(NEW.day,'+0 days')!=NEW.day",
        'results':"NEW.marks IS NULL",
        'loans':"date(NEW.borrowed,'+0 days') IS NULL OR date(NEW.due,'+0 days') IS NULL OR date(NEW.borrowed,'+0 days')!=NEW.borrowed OR date(NEW.due,'+0 days')!=NEW.due OR (NEW.returned IS NOT NULL AND (date(NEW.returned,'+0 days') IS NULL OR date(NEW.returned,'+0 days')!=NEW.returned OR NEW.returned<NEW.borrowed))",
    }.items():
        for event in ('INSERT','UPDATE'):
            c.execute(f"CREATE TRIGGER IF NOT EXISTS v4_{table}_{event.lower()} BEFORE {event} ON {table} WHEN {condition} BEGIN SELECT RAISE(ABORT,'Invalid {table} record'); END")
    c.execute("CREATE TRIGGER IF NOT EXISTS v4_department_delete BEFORE DELETE ON departments WHEN EXISTS(SELECT 1 FROM students WHERE department=OLD.name) BEGIN SELECT RAISE(ABORT,'Department in use'); END")
    c.execute("CREATE TRIGGER IF NOT EXISTS v4_department_rename BEFORE UPDATE OF name ON departments WHEN NEW.name!=OLD.name AND EXISTS(SELECT 1 FROM students WHERE department=OLD.name) BEGIN SELECT RAISE(ABORT,'Department in use'); END")
