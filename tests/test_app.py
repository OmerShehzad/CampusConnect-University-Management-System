import unittest,tempfile,re
from pathlib import Path
import app as module
class CampusTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.old=module.DB; module.DB=Path(self.tmp.name)/'test.db'; module.init(); self.client=module.app.test_client()
    def tearDown(self):
        module.DB=self.old; self.tmp.cleanup()
    def login(self,user):
        self.client.get('/login')
        with self.client.session_transaction() as s: token=s['csrf']
        return self.client.post('/login',data={'csrf':token,'username':user,'password':'Demo123!'})
    def test_admin(self):
        self.assertEqual(self.login('admin').status_code,302); self.assertEqual(self.client.get('/records/students').status_code,200)
    def test_student(self):
        self.login('student'); self.assertEqual(self.client.get('/records/students').status_code,403); self.assertIn(b'Midterm',self.client.get('/records/results').data)
    def test_csrf(self):
        self.login('admin'); self.assertEqual(self.client.post('/records/notices',data={}).status_code,400)
    def test_faculty(self):
        self.login('faculty'); self.assertEqual(self.client.get('/records/attendance').status_code,200); self.assertEqual(self.client.get('/records/faculty').status_code,403)
