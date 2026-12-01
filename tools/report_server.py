# Local report pages plus the Telegram send button.
# Binds to 127.0.0.1 only. The shared bot is config/telegram.json. Do not print it.
import argparse
import json
import re
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

from send_report import deliver, repo_root

FILE_NAME = re.compile(r"report-[A-Za-z0-9._-]+\.pdf")


def report_dir():
    return repo_root() / ".tmp" / "daily-report"


class ReportHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(report_dir()), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_POST(self):
        if self.path.split("?", 1)[0] != "/api/send-telegram":
            self._json(404, {"ok": False, "error": "پیدا نشد."})
            return
        length = int(self.headers.get("Content-Length") or 0)
        if length > 2000:
            self._json(400, {"ok": False, "error": "درخواست نامعتبر است."})
            return
        raw = self.rfile.read(length) if length else b"{}"
        try:
            body = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            self._json(400, {"ok": False, "error": "درخواست نامعتبر است."})
            return
        name = Path(str(body.get("file") or "")).name
        if not FILE_NAME.fullmatch(name):
            self._json(400, {"ok": False, "error": "فایل گزارش مجاز نیست."})
            return
        pdf = report_dir() / name
        if not pdf.is_file():
            self._json(404, {"ok": False, "error": "PDF این گزارش هنوز ساخته نشده است."})
            return
        notices = []
        code = deliver(pdf, via="telegram", notices=notices)
        if code == 0:
            self._json(200, {"ok": True})
            return
        self._json(502, {"ok": False, "error": notices[0] if notices else "ارسال انجام نشد."})

    def _json(self, status, payload):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main(argv):
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8790)
    parser.add_argument("--bind", default="127.0.0.1")
    args = parser.parse_args(argv)
    report_dir().mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer((args.bind, args.port), ReportHandler)
    print("[server] http://%s:%s/" % (args.bind, args.port))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))
