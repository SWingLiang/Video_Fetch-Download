"""Single-user WSGI download endpoint. Run one threaded worker."""
import hmac
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import parse_qs, urlsplit

SITE = "https://nuo-fetch.netlify.app"
LIMIT = 100 * 1024**2
LOCK = threading.Lock()
FORMATS = {"best":"bv*+ba/b", "720":"bv*[height<=720]+ba/b[height<=720]", "audio":"ba"}


def canonical(url):
    if not isinstance(url, str) or len(url)>2048:
        raise ValueError
    u = urlsplit(url)
    if u.scheme != "https":
        raise ValueError
    host = u.netloc.lower()
    if host in ("youtube.com","www.youtube.com","m.youtube.com","youtu.be"):
        vid = (parse_qs(u.query).get("v", [""])[0] if u.path == "/watch"
               else u.path.removeprefix("/shorts/").removeprefix("/"))
        if re.fullmatch("[a-zA-Z0-9_-]{11}", vid):
            return "https://www.youtube.com/watch?v="+vid
    if host in ("www.bilibili.com","bilibili.com"):
        m = re.fullmatch("/video/(BV[a-zA-Z0-9]{10}|av[0-9]+)/?",u.path)
        if m:
            return "https://www.bilibili.com/video/"+m[1]
    if host in ("vimeo.com","www.vimeo.com") and re.fullmatch("/[0-9]+/?",u.path):
        return "https://vimeo.com"+u.path
    raise ValueError


def fetch(folder, url, fmt):
    args=[sys.executable,"-m","yt_dlp","--ignore-config","--no-playlist",
          "--playlist-items","1","--match-filter","!is_live","--socket-timeout","12",
          "--retries","1","--fragment-retries","1","--max-filesize",str(LIMIT),
          "--js-runtimes","node","-f",fmt,"-o","film-%(id)s.%(ext)s","--",url]
    with subprocess.Popen(args,cwd=folder,env={"PATH":os.environ["PATH"],"HOME":str(folder)},
                          start_new_session=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL) as p:
        end=time.monotonic()+180
        try:
            while p.poll() is None:
                if time.monotonic()>end:
                    raise TimeoutError
                if sum(x.stat().st_size for x in folder.glob("*") if x.is_file())>LIMIT*2:
                    raise OverflowError
                time.sleep(.3)
        finally:
            if p.poll() is None:
                os.killpg(p.pid,signal.SIGKILL)
        files=[f for f in folder.glob("film-*") if re.fullmatch(r"film-[\w-]+\.(mp4|webm|mkv|m4a|mp3|ogg|opus|mov)",f.name,re.ASCII)]
        if p.returncode or len(files)!=1 or not files[0].stat().st_size:
            raise ValueError
        return files[0]


def app(e,start):
    headers=[("Access-Control-Allow-Origin",SITE),("Access-Control-Allow-Headers","Authorization, Content-Type"),
             ("Access-Control-Allow-Methods","POST, OPTIONS"),("Access-Control-Expose-Headers","Content-Disposition"),
             ("Cache-Control","no-store"),("X-Content-Type-Options","nosniff")]
    def reply(status,msg):
        start(status,headers+[("Content-Type","text/plain; charset=utf-8")])
        return [msg.encode()]
    if e["PATH_INFO"]=="/health":
        return reply("200 OK","film-fetch")
    if e["PATH_INFO"] not in ("/save","/verify") or e.get("HTTP_ORIGIN")!=SITE:
        return reply("403 Forbidden","站点未授权")
    if e["REQUEST_METHOD"]=="OPTIONS":
        return reply("200 OK","")
    secret=os.getenv("FILM_KEY","")
    if len(secret)<24 or not hmac.compare_digest(e.get("HTTP_AUTHORIZATION","").encode(),("Bearer "+secret).encode()):
        return reply("403 Forbidden","请核对云端访问码")
    if e["PATH_INFO"]=="/verify":
        return reply("200 OK","verified") if e["REQUEST_METHOD"]=="POST" else reply("405 Method Not Allowed","")
    try:
        n=int(e.get("CONTENT_LENGTH") or 0)
        if e["REQUEST_METHOD"]!="POST" or not 0<n<=8192:
            raise ValueError
        data=json.loads(e["wsgi.input"].read(n))
        url=canonical(data["url"])
        fmt=FORMATS[data["quality"]]
    except (ValueError,TypeError,KeyError,RecursionError):
        return reply("400 Bad Request","请使用 YouTube、B站或 Vimeo 的单条视频完整链接")
    if not LOCK.acquire(False):
        return reply("409 Conflict","已有下载，请稍后再试")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            f=fetch(Path(tmp),url,fmt)
            if f.stat().st_size>LIMIT:
                raise OverflowError
            payload=f.read_bytes()
            start("200 OK",headers+[("Content-Type","application/octet-stream"),
                  ("Content-Disposition",'attachment; filename="'+f.name+'"'),("Content-Length",str(len(payload)))])
            return [payload]
    except (ValueError,OSError,OverflowError):
        return reply("422 Unprocessable Entity","下载失败。请检查视频权限、平台限制或改用 720p，单文件上限 100 MiB。")
    finally:
        LOCK.release()
