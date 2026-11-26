import ast,sqlite3,unittest
from pathlib import Path
from seed import EXTRA_SCHEMA,populate
from upgrade import install
from validation import validate
class ValidationTests(unittest.TestCase):
 def setUp(self):
  tree=ast.parse(Path('app.py').read_text()); schema=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SCHEMA' for t in n.targets)); self.c=sqlite3.connect(':memory:'); self.c.execute('PRAGMA foreign_keys=ON'); self.c.executescript(schema+EXTRA_SCHEMA); populate(self.c,'test'); install(self.c)
 def tearDown(self): self.c.close()
 def test_department(self):
  with self.assertRaises(sqlite3.IntegrityError): self.c.execute("UPDATE students SET department='Invalid' WHERE id=1")
 def test_role(self):
  with self.assertRaises(sqlite3.IntegrityError): self.c.execute('UPDATE students SET user_id=1 WHERE id=1')
 def test_date(self):
  with self.assertRaises(sqlite3.IntegrityError): self.c.execute("UPDATE attendance SET day='2026-02-30' WHERE id=1")
 def test_status(self):
  with self.assertRaises(sqlite3.IntegrityError): self.c.execute('UPDATE attendance SET status=NULL WHERE id=1')
 def test_marks(self):
  with self.assertRaises(sqlite3.IntegrityError): self.c.execute('UPDATE results SET marks=NULL WHERE id=1')
 def test_email(self):
  with self.assertRaises(ValueError): validate(self.c,'faculty',['name','email','user_id'],['Test','bad',None])
 def test_valid(self): validate(self.c,'faculty',['name','email','user_id'],['Test','test@example.com',None])
 def test_fk(self):
  with self.assertRaises(sqlite3.IntegrityError): self.c.execute('UPDATE courses SET faculty_id=999999 WHERE id=1')
 def test_fees(self):
  with self.assertRaises(ValueError): validate(self.c,'fees',['student_id','semester','amount','paid'],['1','Fall','100','101'])
