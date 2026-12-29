import io,json,os,unittest
from unittest.mock import patch
import cloud

class Tests(unittest.TestCase):
    @patch.dict(os.environ,FILM_KEY="x"*30)
    def test_flow(self):
        def request(url="https://vimeo.com/123",key="x"*30,origin=cloud.SITE,path="/save"):
            payload=json.dumps(dict(url=url,quality="720")).encode()
            e=dict(PATH_INFO=path,REQUEST_METHOD="POST",HTTP_ORIGIN=origin,HTTP_AUTHORIZATION="Bearer "+key,CONTENT_LENGTH=str(len(payload)))
            e["wsgi.input"]=io.BytesIO(payload)
            status=[]
            out=cloud.app(e,lambda s,h:status.append(s[:3]))
            return status[0],b"".join(out)
        self.assertEqual(request(path="/verify"),("200",b"verified"))
        self.assertEqual(request(path="/verify",key="wrong")[0],"403")
        self.assertEqual(request(key="wrong")[0],"403")
        self.assertEqual(request(origin="https://example.com")[0],"403")
        for u in ["https://localhost/1","https://vimeo.com@localhost/1","file:///x","https://www.youtube.com.evil/watch?v=abcdefghijk"]:
            self.assertEqual(request(u)[0],"400")
        def fake(folder,url,fmt):
            self.path=folder/"film-123.mp4"
            self.path.write_bytes(b"test")
            return self.path
        with patch.object(cloud,"fetch",fake):
            self.assertEqual(request(),("200",b"test"))
            self.assertFalse(self.path.exists())
            with patch.object(cloud,"LIMIT",2):
                self.assertEqual(request()[0],"422")
            with cloud.LOCK:
                self.assertEqual(request()[0],"409")
