import json
import tempfile
import threading
import unittest
from datetime import datetime, timezone, timedelta
from http.client import HTTPConnection
from pathlib import Path

from liveview import make_server, read_state, OFF


class Widget(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'now-playing.json'
        self.now = datetime.now(timezone.utc)
        self.song = dict(status='playing', track='Cloud Nine', artists=['Artist'], durationMs=81000,
                         progressMs=2000, observedAt=self.now.isoformat(), device='omit-me')

    def test_station_stream(self):
        self.song = dict(status='playing', title='Evening programme', artist='Studio A',
                         observedAt=self.now.isoformat(), extra='omit-me')
        result = self.read()
        self.assertEqual(result['durationMs'], 0)
        self.assertEqual(result['artists'], ['Studio A'])
        self.assertNotIn('extra', result)

    def read(self, **changes):
        self.path.write_text(json.dumps(self.song | changes), encoding='utf-8')
        return read_state(self.path, self.now)

    def test_clock(self):
        stamp = (self.now - timedelta(seconds=7)).isoformat()
        self.assertEqual(self.read(observedAt=stamp)['progressMs'], 9000)
        self.assertEqual(self.read(observedAt=stamp,status='paused')['progressMs'], 2000)
        self.assertNotIn('omit-me',json.dumps(self.read()))

    def test_withdraw(self):
        for status in ['hidden','private','idle','offline']:
            self.assertEqual(self.read(status=status), {'status':status})

    def test_time_limits(self):
        for seconds in [-35, 6]:
            self.assertEqual(self.read(observedAt=(self.now+timedelta(seconds=seconds)).isoformat()), OFF)

    def test_file_limits(self):
        for value in ['', '[]', ' '*65537, '{']:
            self.path.write_text(value)
            self.assertEqual(read_state(self.path, self.now), OFF)
        self.path.unlink()
        self.assertEqual(read_state(self.path, self.now), OFF)
        self.assertEqual(self.read()['track'], 'Cloud Nine')

    def test_validation(self):
        for change in [dict(progressMs=2.5), dict(progressMs=-1),
                       dict(durationMs=True),dict(artists=None),dict(track='')]:
            self.assertEqual(self.read(**change), OFF)

    def test_http(self):
        self.read()
        with make_server(self.path, 0) as server:
            thread = threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                for path, method, expected in [('/', 'GET', 200),('/state','GET',200),
                                                ('/liveview.py','GET',404),('/state','POST',501)]:
                    with self.subTest(path=path,method=method):
                        conn = HTTPConnection(*server.server_address,timeout=3)
                        conn.request(method,path)
                        res = conn.getresponse()
                        self.assertEqual(res.status,expected)
                        self.assertEqual(res.getheader('Cache-Control'),'no-store')
                        self.assertNotIn(b'omit-me',res.read())
                        conn.close()
            finally:
                server.shutdown()
                thread.join()


if __name__ == '__main__':
    unittest.main()
