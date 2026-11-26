"""Deterministic fictional Pakistani university demonstration records."""
import random
from datetime import date,timedelta
DEPARTMENTS=[('CS','Computer Science'),('SE','Software Engineering'),('MS','Management Sciences'),('DS','Data Science'),('EE','Electrical Engineering'),('MA','Mathematics')]
FIRST='Ahmed Ali Hamza Usman Bilal Hassan Zain Saad Abdullah Farhan Ayesha Fatima Maryam Hira Sana Iqra Mahnoor Zainab Amna Rabia'.split()
LAST='Khan Shah Malik Ahmed Raza Siddiqui Qureshi Abbasi Sheikh Butt Awan Chaudhry'.split()
TITLES=['Programming Fundamentals','Database Systems','Software Design','Applied Statistics','Research Methods','Professional Ethics','Project Management','Data Analysis','Communication Skills','Information Systems','Calculus','Academic Writing']
EXTRA_SCHEMA='''CREATE TABLE IF NOT EXISTS departments(id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, name TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS programmes(id INTEGER PRIMARY KEY, department_id INTEGER NOT NULL REFERENCES departments(id), name TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS fees(id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id), semester TEXT NOT NULL, amount INTEGER NOT NULL CHECK(amount>=0), paid INTEGER NOT NULL CHECK(paid>=0 AND paid<=amount), UNIQUE(student_id,semester));
CREATE TABLE IF NOT EXISTS books(id INTEGER PRIMARY KEY, title TEXT NOT NULL, author TEXT NOT NULL, isbn TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS loans(id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL REFERENCES students(id), book_id INTEGER NOT NULL REFERENCES books(id), borrowed TEXT NOT NULL, due TEXT NOT NULL, returned TEXT, CHECK(due>=borrowed));
CREATE UNIQUE INDEX IF NOT EXISTS active_book ON loans(book_id) WHERE returned IS NULL;
CREATE TABLE IF NOT EXISTS timetable(id INTEGER PRIMARY KEY, course_id INTEGER NOT NULL REFERENCES courses(id), weekday TEXT NOT NULL, slot TEXT NOT NULL, room TEXT NOT NULL, UNIQUE(weekday,slot,room));'''
def populate(c, password_hash):
    rng=random.Random(42)
    c.executemany('INSERT INTO users(username,password,role) VALUES(?,?,?)',[(r,password_hash,r) for r in ('admin','faculty','student')])
    for d,(code,name) in enumerate(DEPARTMENTS,1):
        c.execute('INSERT INTO departments VALUES(?,?,?)',(d,code,name))
        for degree in ('BS','MS'): c.execute('INSERT INTO programmes(department_id,name) VALUES(?,?)',(d,degree+' '+name))
    for i in range(1,81):
        c.execute('INSERT INTO faculty(name,email,user_id) VALUES(?,?,?)',('Dr. '+FIRST[(i-1)%20]+' '+LAST[(i//20+i)%12],f'faculty{i}@example.test',2 if i==1 else None))
    for i in range(1,121):
        d=(i-1)//20; code=DEPARTMENTS[d][0]
        c.execute('INSERT INTO courses(code,title,faculty_id) VALUES(?,?,?)',(f'{code}{101+(i-1)%20}',TITLES[(i-1)%12],1+(i-1)%80))
        c.execute('INSERT INTO timetable(course_id,weekday,slot,room) VALUES(?,?,?,?)',(i,['Monday','Tuesday','Wednesday','Thursday','Friday'][(i-1)%5],['09:00','11:00','14:00'][((i-1)//5)%3],f'Block {d+1} / {101+(i-1)//15}'))
    for i in range(1,1001):
        d=(i-1)%6; code,name=DEPARTMENTS[d]
        c.execute('INSERT INTO students(name,email,department,user_id,registration,semester) VALUES(?,?,?,?,?,?)',(rng.choice(FIRST)+' '+rng.choice(LAST),f'student{i}@example.test',name,3 if i==1 else None,f'FA24-{code}-{i:04}',5))
        c.execute('INSERT INTO fees(student_id,semester,amount,paid) VALUES(?,?,?,?)',(i,'Fall 2026',125000,rng.choice([62500,125000,125000,0])))
        for offset in range(4):
            cid=d*20+1+offset
            e=c.execute('INSERT INTO enrolments(student_id,course_id) VALUES(?,?)',(i,cid)).lastrowid
            for week in range(8): c.execute('INSERT INTO attendance(enrolment_id,day,status) VALUES(?,?,?)',(e,str(date(2026,9,7)+timedelta(days=7*week)),rng.choice(['Present']*8+['Absent'])))
            for assessment in ('Quiz','Midterm','Assignment'): c.execute('INSERT INTO results(enrolment_id,assessment,marks) VALUES(?,?,?)',(e,assessment,rng.randint(50,98)))
    for i in range(1,501):
        c.execute('INSERT INTO books(title,author,isbn) VALUES(?,?,?)',(TITLES[(i-1)%12]+f' — volume {1+(i-1)//12}',FIRST[i%20]+' '+LAST[i%12],f'DEMO-{i:05}'))
        if i<=200: c.execute('INSERT INTO loans(student_id,book_id,borrowed,due,returned) VALUES(?,?,?,?,?)',(i,i,'2026-11-01','2026-11-30',None if i%2 else '2026-11-15'))
    c.executemany('INSERT INTO notices(title,body) VALUES(?,?)',[('Fall semester 2026','Check your timetable and fee statement.'),('Library services','Return borrowed books before the due date.'),('Academic advising','Contact your department for course guidance.')])
