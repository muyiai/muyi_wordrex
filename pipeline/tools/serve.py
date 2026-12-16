"""开发用静态服务器：提供发布目录（默认 pipeline/out/publish；可传第二参数指定目录，如 out/publish-local-preview）。

- 带 CORS 头：浏览器里的 weweb 页面在另一个端口，跨域
- 支持 JSONP：weweb 在浏览器里把 wx.request 实现成 JSONP（?callback=xxx），返回 xxx(<json>)

用法：python3 pipeline/tools/serve.py [端口，默认 8787] [目录，默认 pipeline/out/publish]
"""
import re
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

DEFAULT_BUILD = Path(__file__).resolve().parent.parent / "out" / "publish"
CALLBACK_RE = re.compile(r"^[A-Za-z_$][\w$.]*$")


class DevHandler(SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def do_GET(self):
        parts = urlsplit(self.path)
        callback = parse_qs(parts.query).get("callback", [""])[0]
        if not callback:
            return super().do_GET()
        if not CALLBACK_RE.match(callback):
            return self.send_error(400, "bad callback")
        root = Path(self.directory).resolve()
        file = (root / parts.path.lstrip("/")).resolve()
        if root not in file.parents or not file.is_file():
            return self.send_error(404)
        body = f"{callback}({file.read_text(encoding='utf-8')})".encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/javascript; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8787
    root = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else DEFAULT_BUILD
    server = ThreadingHTTPServer(("0.0.0.0", port), partial(DevHandler, directory=str(root)))
    print(f"数据服务：http://localhost:{port}  （{root}）")
    server.serve_forever()
