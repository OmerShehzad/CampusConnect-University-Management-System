import sqlite3,sys,ast,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from seed import EXTRA_SCHEMA,populate
class SeedTest(unittest.TestCase):
 def test_integrity(self):
  tree=ast.parse((ROOT/'app.py').read_text()); schema=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='SCHEMA' for t in n.targets))
  c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON');c.executescript(schema+EXTRA_SCHEMA);populate(c,'test-only')
  for table,count in {'students':1000,'faculty':80,'courses':120,'departments':6,'programmes':12,'books':500,'enrolments':4000,'attendance':32000,'results':12000,'fees':1000,'loans':200,'timetable':120}.items(): self.assertEqual(c.execute(f'SELECT count(*) FROM {table}').fetchone()[0],count,table)
  self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(),[])
  self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0],'ok')
  with self.assertRaises(sqlite3.IntegrityError): c.execute('UPDATE fees SET paid=amount+1 WHERE id=1')
if __name__=='__main__': unittest.main()
