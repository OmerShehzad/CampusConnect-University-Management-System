from datetime import date, time
import re

def validate(c,m,fields,vals,rid=None):
    d=dict(zip(fields,vals))
    for k,v in d.items():
        if v is None and k not in ('user_id','faculty_id','returned'): raise ValueError(f'{k.replace("_"," ").title()} is required.')
        if v is not None and len(v)>4000: raise ValueError('Input is too long.')
        if v is not None and k.endswith('_id') and (not v.isdecimal() or int(v)<1): raise ValueError('Select a valid related record.')
    if 'email' in d and not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',d['email']): raise ValueError('Enter a valid email address.')
    for k in ('day','borrowed','due','returned'):
        if d.get(k):
            try:
                if date.fromisoformat(d[k]).isoformat()!=d[k]: raise ValueError()
            except ValueError: raise ValueError(f'{k.title()} must be a valid YYYY-MM-DD date.')
    if m=='loans' and (d['due']<d['borrowed'] or (d['returned'] and d['returned']<d['borrowed'])): raise ValueError('Loan dates are inconsistent.')
    if m=='attendance' and d['status'] not in ('Present','Absent'): raise ValueError('Select Present or Absent.')
    if m=='students' and not c.execute('SELECT 1 FROM departments WHERE name=?',(d['department'],)).fetchone(): raise ValueError('Select an existing department.')
    if m in ('students','faculty') and d.get('user_id'):
        if not c.execute('SELECT 1 FROM users WHERE id=? AND role=?',(d['user_id'],'student' if m=='students' else 'faculty')).fetchone(): raise ValueError('Account role does not match profile.')
    if m=='timetable':
        if d['weekday'] not in ('Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'): raise ValueError('Select a weekday.')
        try:
            if time.fromisoformat(d['slot']).strftime('%H:%M')!=d['slot']: raise ValueError()
        except ValueError: raise ValueError('Use HH:MM for the time slot.')
        if c.execute('SELECT 1 FROM timetable t JOIN courses a ON a.id=t.course_id JOIN courses b ON b.id=? WHERE t.weekday=? AND t.slot=? AND (a.id=b.id OR a.faculty_id=b.faculty_id) AND t.id!=?',(d['course_id'],d['weekday'],d['slot'],rid or -1)).fetchone(): raise ValueError('Course or faculty already scheduled in this slot.')
    for k,lo,hi in [('semester',1,8),('marks',0,100),('amount',0,10**9),('paid',0,10**9)]:
        if k not in d or (k=='semester' and m!='students'): continue
        try: n=float(d[k]) if k=='marks' else int(d[k]); assert lo<=n<=hi
        except (ValueError,TypeError,AssertionError): raise ValueError(f'{k.title()} must be between {lo} and {hi}.')
    if m=='fees' and int(d['paid'])>int(d['amount']): raise ValueError('Paid amount cannot exceed total fees.')
