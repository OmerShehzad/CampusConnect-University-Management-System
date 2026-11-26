from flask import Flask, render_template, request, redirect, url_for, session, abort, Response
from seed import EXTRA_SCHEMA, populate
import sqlite3, os, secrets, csv, io
from validation import validate
from upgrade import install
from contextlib import closing
from flask import send_file
from pathlib import Path
from werkzeug.security import generate_password_hash, check_password_hash
app=Flask(__name__)
secret_path=Path(__file__).with_name('.session-key')
if not secret_path.exists():
    try:
        with secret_path.open('x') as f: f.write(secrets.token_hex(32))
        os.chmod(secret_path,0o600)
    except FileExistsError: pass
app.secret_key=os.environ.get('CAMPUS_SECRET') or secret_path.read_text().strip()
app.config.update(SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax',MAX_CONTENT_LENGTH=128*1024)
DB=Path(__file__).with_name('campus.db')
SCHEMA='''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS students(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, department TEXT NOT NULL, registration TEXT UNIQUE NOT NULL, semester INTEGER NOT NULL CHECK(semester BETWEEN 1 AND 8), user_id INTEGER UNIQUE REFERENCES users(id));
CREATE TABLE IF NOT EXISTS faculty(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, user_id INTEGER UNIQUE REFERENCES users(id));
CREATE TABLE IF NOT EXISTS courses(id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, title TEXT NOT NULL, faculty_id INTEGER REFERENCES faculty(id));
CREATE TABLE IF NOT EXISTS enrolments(id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id), course_id INTEGER NOT NULL REFERENCES courses(id), UNIQUE(student_id,course_id));
CREATE TABLE IF NOT EXISTS attendance(id INTEGER PRIMARY KEY, enrolment_id INTEGER NOT NULL REFERENCES enrolments(id), day TEXT NOT NULL, status TEXT CHECK(status IN ('Present','Absent')), UNIQUE(enrolment_id,day));
CREATE TABLE IF NOT EXISTS results(id INTEGER PRIMARY KEY, enrolment_id INTEGER NOT NULL REFERENCES enrolments(id), assessment TEXT NOT NULL, marks REAL CHECK(marks BETWEEN 0 AND 100), UNIQUE(enrolment_id,assessment));
CREATE TABLE IF NOT EXISTS notices(id INTEGER PRIMARY KEY, title TEXT NOT NULL, body TEXT NOT NULL);'''
def connect():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); return c
def init():
    with connect() as c:
        c.executescript(SCHEMA+EXTRA_SCHEMA)
        if not c.execute('SELECT 1 FROM users').fetchone():
            populate(c,generate_password_hash('Demo123!'))
        install(c)
MODULES={'students':['name','email','department','registration','semester','user_id'],'faculty':['name','email','user_id'],'courses':['code','title','faculty_id'],'enrolments':['student_id','course_id'],'attendance':['enrolment_id','day','status'],'results':['enrolment_id','assessment','marks'],'notices':['title','body']}
MODULES.update(departments=['code','name'], programmes=['department_id','name'], fees=['student_id','semester','amount','paid'], books=['title','author','isbn'], loans=['student_id','book_id','borrowed','due','returned'], timetable=['course_id','weekday','slot','room'])
def csrf():
    if 'csrf' not in session: session['csrf']=secrets.token_hex(24)
    return session['csrf']
app.jinja_env.globals['csrf']=csrf
@app.before_request
def protect():
    if request.method=='POST' and not secrets.compare_digest(request.form.get('csrf',''),session.get('csrf','missing')): abort(400)
    if request.endpoint not in ('login','static'):
        if not session.get('uid'): return redirect(url_for('login'))
        with connect() as c: u=c.execute('SELECT role,username FROM users WHERE id=?',(session['uid'],)).fetchone()
        if not u or u['role']!=session.get('role'): session.clear(); return redirect(url_for('login'))
@app.route('/login',methods=['GET','POST'])
def login():
    error=None
    if request.method=='POST':
        with connect() as c: u=c.execute('SELECT * FROM users WHERE username=?',(request.form.get('username'),)).fetchone()
        if u and check_password_hash(u['password'],request.form.get('password','')):
            session.clear(); session.update(uid=u['id'],role=u['role'],username=u['username']); return redirect('/')
        error='Invalid credentials'
    return render_template('login.html',error=error)
@app.post('/logout')
def logout(): session.clear(); return redirect('/login')
def visible(c,m):
    role=session['role']; uid=session['uid']
    if role=='admin' or m in ('notices','departments','programmes','books'): return c.execute(f'SELECT * FROM {m} ORDER BY id').fetchall()
    if m in ('fees','loans') and role=='student':
        return c.execute(f'SELECT * FROM {m} WHERE student_id IN (SELECT id FROM students WHERE user_id=?)',(uid,)).fetchall()
    if m=='timetable':
        ids=[r['id'] for r in visible(c,'courses')]
        return c.execute('SELECT * FROM timetable WHERE course_id IN ('+','.join('?' for _ in ids)+')',ids).fetchall()
    if m=='courses':
        return c.execute('SELECT * FROM courses WHERE faculty_id IN (SELECT id FROM faculty WHERE user_id=?)' if role=='faculty' else 'SELECT * FROM courses WHERE id IN (SELECT course_id FROM enrolments WHERE student_id IN (SELECT id FROM students WHERE user_id=?))',(uid,)).fetchall()
    if m in ('attendance','results','enrolments'):
        ids='SELECT e.id FROM enrolments e JOIN courses c ON c.id=e.course_id JOIN faculty f ON f.id=c.faculty_id WHERE f.user_id=?' if role=='faculty' else 'SELECT e.id FROM enrolments e JOIN students s ON s.id=e.student_id WHERE s.user_id=?'
        key='id' if m=='enrolments' else 'enrolment_id'
        return c.execute(f'SELECT * FROM {m} WHERE {key} IN ({ids})',(uid,)).fetchall()
    abort(403)
def allowed(): return list(MODULES) if session['role']=='admin' else ['courses','enrolments','attendance','results','notices','departments','programmes','books','timetable']+(['fees','loans'] if session['role']=='student' else [])
def writable(m): return session['role']=='admin' or (session['role']=='faculty' and m in ('attendance','results'))
@app.get('/')
def home():
    with connect() as c: counts={m:len(visible(c,m)) for m in allowed()}; notices=visible(c,'notices')
    return render_template('home.html',modules=allowed(),counts=counts,notices=notices)
@app.route('/records/<m>',methods=['GET','POST'])
def records(m):
    if m not in allowed(): abort(403)
    fields=MODULES[m]; error=None
    with connect() as c:
        rows=visible(c,m)
        if request.method=='POST':
            if not writable(m): abort(403)
            action=request.form.get('action'); rid=request.form.get('id'); vals=[request.form.get(f,'').strip() or None for f in fields]
            if action in ('edit','delete') and not any(str(r['id'])==rid for r in rows): abort(403)
            if session['role']=='faculty' and action!='delete' and not any(str(r['id'])==vals[0] for r in visible(c,'enrolments')): abort(403)
            try:
                if action in ('add','edit'): validate(c,m,fields,vals,rid if action=='edit' else None)
                if action=='delete': c.execute(f'DELETE FROM {m} WHERE id=?',(rid,))
                elif action=='edit': c.execute(f'UPDATE {m} SET '+','.join(f+'=?' for f in fields)+' WHERE id=?',(*vals,rid))
                elif action=='add': c.execute(f'INSERT INTO {m}('+','.join(fields)+') VALUES('+','.join('?' for _ in fields)+')',vals)
                else: abort(400)
                c.commit(); return redirect(url_for('records',m=m))
            except ValueError as e: error=str(e)
            except sqlite3.IntegrityError: error='Record rejected: duplicate value, invalid reference or record in use.'
        q=request.args.get('q','').lower(); rows=[r for r in rows if any(q in str(v).lower() for v in r)]; total=len(rows); page=max(1,request.args.get('page',1,type=int)); rows=rows[(page-1)*50:page*50]
    return render_template('records.html',choices=choices(m) if writable(m) else {},modules=allowed(),m=m,fields=fields,rows=rows,write=writable(m),error=error,total=total,page=page)
def choices(m):
    result={}
    with connect() as c:
        refs={'student_id':('students','name'),'faculty_id':('faculty','name'),'course_id':('courses','code'),'department_id':('departments','name'),'book_id':('books','title'),'enrolment_id':('enrolments','id')}
        for f,(table,label) in refs.items():
            if f in MODULES[m]:
                rows=visible(c,table) if session['role']!='admin' else c.execute(f'SELECT * FROM {table} ORDER BY id').fetchall()
                result[f]=[(str(r['id']),f"{r['id']} — {r[label]}") for r in rows]
        if m=='students': result['department']=[(r[0],r[0]) for r in c.execute('SELECT name FROM departments ORDER BY name')]
        if m in ('students','faculty'):
            result['user_id']=[(str(r[0]),r[1]) for r in c.execute('SELECT id,username FROM users WHERE role=?',('student' if m=='students' else 'faculty',))]
    if m=='attendance': result['status']=[(v,v) for v in ('Present','Absent')]
    if m=='timetable': result['weekday']=[(v,v) for v in ('Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday')]
    return result

@app.route('/accounts',methods=['GET','POST'])
def accounts():
    if session['role']!='admin': abort(403)
    error=None
    with connect() as c:
        if request.method=='POST':
            username=request.form.get('username','').strip(); password=request.form.get('password',''); role=request.form.get('role'); profile=request.form.get('profile_id','')
            try:
                if role not in ('student','faculty') or not username or len(username)>80 or len(password)<12: raise ValueError('Enter a username, valid role and password of at least 12 characters.')
                table='students' if role=='student' else 'faculty'
                row=c.execute(f'SELECT user_id FROM {table} WHERE id=?',(profile,)).fetchone()
                if not row or row[0] is not None: raise ValueError('Select an existing profile without an account.')
                uid=c.execute('INSERT INTO users(username,password,role) VALUES(?,?,?)',(username,generate_password_hash(password),role)).lastrowid
                c.execute(f'UPDATE {table} SET user_id=? WHERE id=?',(uid,profile)); c.commit(); return redirect(url_for('accounts'))
            except (ValueError,sqlite3.IntegrityError) as e: c.rollback(); error=str(e) if isinstance(e,ValueError) else 'Account could not be created; username may already exist.'
        profiles={t:c.execute(f'SELECT id,name FROM {t} WHERE user_id IS NULL ORDER BY id').fetchall() for t in ('students','faculty')}
    return render_template('accounts.html',modules=allowed(),profiles=profiles,error=error)

@app.route('/password',methods=['GET','POST'])
def password():
    error=None
    if request.method=='POST':
        with connect() as c:
            u=c.execute('SELECT password FROM users WHERE id=?',(session['uid'],)).fetchone()
            new=request.form.get('new','')
            if not check_password_hash(u[0],request.form.get('old','')) or len(new)<12: error='Check current password and use at least 12 characters.'
            else:
                c.execute('UPDATE users SET password=? WHERE id=?',(generate_password_hash(new),session['uid'])); session.clear(); return redirect(url_for('login'))
    return render_template('password.html',modules=allowed(),error=error)

@app.get('/transcript')
def transcript():
    if session['role'] not in ('student','admin'): abort(403)
    with connect() as c:
        student=c.execute('SELECT * FROM students WHERE '+('user_id=?' if session['role']=='student' else 'id=?'),(session['uid'] if session['role']=='student' else request.args.get('student_id',''),)).fetchone()
        if not student: abort(404)
        rows=c.execute('SELECT c.code,c.title,AVG(r.marks) AS average,COUNT(r.marks) AS assessments FROM enrolments e JOIN courses c ON c.id=e.course_id LEFT JOIN results r ON r.enrolment_id=e.id WHERE e.student_id=? GROUP BY e.id ORDER BY c.code',(student['id'],)).fetchall()
    return render_template('transcript.html',modules=allowed(),student=student,rows=rows)

@app.get('/export/<m>')
def export(m):
    if m not in allowed(): abort(403)
    with connect() as c: rows=visible(c,m)
    out=io.StringIO(); w=csv.writer(out); w.writerow(['id']+MODULES[m]); w.writerows([[("'"+v if isinstance(v,str) and v.startswith(('=','+','-','@')) else v) for v in [r['id']]+[r[f] for f in MODULES[m]]] for r in rows]); return Response(out.getvalue(),mimetype='text/csv',headers={'Content-Disposition':f'attachment; filename={m}.csv'})
if __name__=='__main__': init(); app.run(host='127.0.0.1',port=5000,debug=False)
