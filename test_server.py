import tempfile
import unittest
from server import app

class AccountTest(unittest.TestCase):
    def test_isolation(self):
        with tempfile.TemporaryDirectory() as folder:
            app.config.update(TESTING=True,DATABASE=folder+'/test.db')
            a,b=app.test_client(),app.test_client()
            def send(client,action,data=None,status=200):
                res=client.post('/api/'+action,json=data or {},headers={'X-Wingspan':'1'})
                self.assertEqual(res.status_code,status)
                return res.get_json()
            self.assertEqual(a.post('/api/register',json={}).status_code,403)
            self.assertEqual(a.get('/server.py').status_code,404)
            send(a,'list',status=401)
            credentials=dict(name='alpha',password='sample-test-only')
            send(a,'register',credentials)
            send(b,'register',dict(credentials,name='beta'))
            flight=dict(date='2026-01-02',hours='1.2',aircraft='test',registration='test',pilot='test',route='TEST',account='alpha')
            send(a,'save',dict(flight,hours='-1'),400)
            send(b,'save',flight,403)
            item=send(a,'save',flight)['flights'][0]
            self.assertEqual(send(b,'list')['flights'],[])
            send(b,'delete',dict(id=item['id'],account='beta'),404)
            send(a,'logout')
            send(a,'list',status=401)
            send(a,'login',dict(credentials,password='incorrect-test'),401)
            self.assertEqual(send(a,'login',credentials)['flights'],[item])
            self.assertEqual(send(a,'delete',dict(id=item['id'],account='alpha'))['flights'],[])

    def test_recovery(self):
        from unittest.mock import patch
        import os
        import io
        with tempfile.TemporaryDirectory() as folder:
            app.config.update(TESTING=True,DATABASE=folder+'/test.db')
            a,b=app.test_client(),app.test_client()
            def send(c,action,status=200,**data):
                res=c.post('/api/'+action,json=data,headers={'X-Wingspan':'1'},environ_base={'REMOTE_ADDR':'127.0.0.3'})
                self.assertEqual(res.status_code,status)
                return res.get_json()
            creds=dict(name='student',password='long-example-123')
            send(a,'register',**creds)
            send(b,'login',**creds)
            with patch.dict(os.environ,OPENAI_API_KEY='mock'),patch('urllib.request.urlopen',return_value=io.BytesIO(b'{"status":"completed","output":[{"content":[{"type":"output_text","text":"study note"}]}]}')) as mock:
                self.assertEqual(send(a,'explain',id=1)['text'],'study note')
                self.assertNotIn(b'long-example-123',mock.call_args.args[0].data)
            code=send(a,'code',password=creds['password'])['code']
            new=dict(name='student',password='new-example-456')
            send(a,'reset',code=code,**new)
            send(b,'list',401)
            send(b,'reset',401,code=code,**new)
            send(a,'login',401,**creds)
            send(a,'login',**new)
            cookie=a.get_cookie('wing_account')
            send(a,'logout')
            a.set_cookie('wing_account',cookie.value)
            send(a,'list',401)

    def test_backup(self):
        from pathlib import Path
        import sqlite3
        from backup import backup
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder)/'test.sqlite'
            dest = Path(folder)/'snapshot.sqlite'
            with sqlite3.connect(source) as conn:
                conn.execute('PRAGMA journal_mode=WAL')
                conn.execute('CREATE TABLE sample(id INTEGER)')
                conn.execute('INSERT INTO sample VALUES (42)')
                conn.commit()
                backup(source,dest)
                with sqlite3.connect(dest) as restored:
                    self.assertEqual(restored.execute('SELECT id FROM sample').fetchone(),(42,))
                self.assertRaises(FileExistsError,backup,source,dest)
