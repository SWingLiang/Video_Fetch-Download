import json, os, secrets, shutil, subprocess, sys, threading, webbrowser
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

base = Path(__file__).resolve().parent
src = Path.home() / "Desktop/yt-dlp-master"
dest = Path.home() / "Downloads/NuoFetch"
local = "http://127.0.0.1:18765"
origins = {local, "https://nuo-fetch.netlify.app", "https://6b33e2082c393d48e1e7fc7d--nuo-fetch.netlify.app", os.getenv("NUO_SITE", local)}
token = secrets.token_urlsafe(18)
lock = threading.Lock()

class Handler(BaseHTTPRequestHandler):
    def reply(self, n, msg):
        self.send_response(n)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        if self.headers.get("Origin") in origins:
            self.send_header("Access-Control-Allow-Origin", self.headers["Origin"])
            self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
            self.send_header("Access-Control-Allow-Methods", "POST")
            self.send_header("Access-Control-Allow-Private-Network", "true")
        self.end_headers()
        self.wfile.write(msg.encode())

    def do_OPTIONS(self):
        self.reply(200, "")

    def do_GET(self):
        if self.path != "/" or self.headers.get("Host") != "127.0.0.1:18765":
            return self.reply(404, "")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write((base / "public/index.html").read_bytes())

    def do_POST(self):
        if self.path != "/save" or self.headers.get("Origin") not in origins or self.headers.get("Authorization") != "Bearer " + token:
            return self.reply(403, "请核对连接码和站点地址")
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 8192:
                raise ValueError
            data = json.loads(self.rfile.read(size))
            url = data["url"]
            u = urlsplit(url)
            if u.scheme != "https" or not u.hostname or u.username or u.port not in (None,443):
                raise ValueError
            fmt = {"best":"bv*+ba/b" if shutil.which("ffmpeg") else "b",
                   "720":"bv*[height<=720]+ba/b[height<=720]" if shutil.which("ffmpeg") else "b[height<=720]",
                   "audio":"ba"}[data["quality"]]
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.reply(400, "请使用有效的 HTTPS 视频链接和保存规格")
        if not lock.acquire(False):
            return self.reply(409, "已有任务运行中")
        try:
            result = subprocess.run([sys.executable,"-B","-m","yt_dlp","--ignore-config","--no-playlist","--max-downloads","1","--windows-filenames","--no-overwrites","-P",str(dest),"-f",fmt,"--",url], cwd=src if (src/"yt_dlp").is_dir() else base)
            self.reply(200 if result.returncode in (0,101) else 422, "已保存或文件已存在，请查看 Downloads / NuoFetch" if result.returncode in (0,101) else "下载失败，请查看本机窗口中的错误或更换规格")
        finally:
            lock.release()

if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1",18765), Handler)
    print("Connection code:", token, flush=True)
    webbrowser.open(local + "/#" + token)
    server.serve_forever()
