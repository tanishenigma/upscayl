#!/usr/bin/env python3
"""Loopback stand-in for Upscayl Cloud and Firebase, for tests only.
Usage: fake_cloud.py TMPDIR. Writes fake `secret-tool` and browser scripts
there, prints the port, exits after 120 s."""
import base64, hashlib, json, os, sys, threading, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

tmp = sys.argv[1]
PNG = bytes.fromhex("89504e470d0a1a0a") + b"fake-result"
state = {"polls": 0, "challenge": "", "status": "active", "uploads": []}
CODE = "c" * 43


def b64(data):
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


TOKEN = "h." + b64(json.dumps({"user_id": "u1", "desktopSessionId": "d1"}).encode()) + ".s"


def s(v):
    return {"stringValue": v}


def task_doc(n, base):
    files = [{"mapValue": {"fields": {"originalFileName": s("../pho to.png"),
              "downloadLink": s(base + "/files/o%2Fr.png?alt=media"),
              "thumbnailLink": s("http://example.invalid/t.png")}}}]
    return {"name": f"projects/fake-project/databases/(default)/documents/users/u1/tasks/t{n:02}",
            "fields": {"status": s("PROCESSED"), "model": s("upscayl-standard-4x"), "scale": s("4"),
                       "createdAt": {"timestampValue": f"2026-01-{28 - n:02}T00:00:00Z"},
                       "files": {"arrayValue": {"values": files}}}}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, body, headers=()):
        data = body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body)).encode()
        self.send_response(status)
        for k, v in headers:
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def body(self):
        return self.rfile.read(int(self.headers.get("Content-Length", 0)))

    def authed(self):
        return self.headers.get("Authorization") == "Bearer " + TOKEN

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        q = dict(urllib.parse.parse_qsl(url.query))
        base = f"http://127.0.0.1:{self.server.server_port}"
        if url.path == "/desktop/connect":
            state["challenge"] = q["code_challenge"]
            assert q["code_challenge_method"] == "S256"
            back = q["redirect_uri"]
            # A forged callback first: the app must reject it and keep waiting.
            try:
                urllib.request.urlopen(back + "?state=wrong&code=" + CODE, timeout=5)
                return self.reply(500, "forged callback accepted")
            except urllib.error.HTTPError as e:
                assert e.code == 400
            return self.reply(302, "", [("Location", f"{back}?state={q['state']}&code={CODE}")])
        if url.path == "/redirect.png":
            return self.reply(302, "", [("Location", base + "/files/o%2Fr.png")])
        if url.path == "/html.png":
            return self.reply(200, b"<html>nope</html>")
        if url.path.startswith("/files/"):
            return self.reply(200, PNG)
        if url.path == "/revoke":
            state["status"] = "revoked"
            return self.reply(200, "ok")
        if url.path == "/log":
            return self.reply(200, state)
        if not self.authed():
            return self.reply(401, "no token")
        doc = url.path.split("/documents/", 1)[-1]
        if doc == "users/u1":
            return self.reply(200, {"fields": {"credits": {"integerValue": "7"}, "extraCredits": {"integerValue": "3"},
                                    "subscribed": {"booleanValue": True},
                                    "payment_dodo": {"mapValue": {"fields": {"subscriptionStatus": s("Active")}}}}})
        if doc == "desktopSessions/d1":
            return self.reply(200, {"fields": {"status": s(state["status"])}})
        if doc == "users/u1/tasks/t00":
            return self.reply(200, task_doc(0, base))
        self.reply(404, "missing")

    def do_PATCH(self):
        state["status"] = json.loads(self.body())["fields"]["status"]["stringValue"]
        self.reply(200, {})

    def do_POST(self):
        url = urllib.parse.urlsplit(self.path)
        base = f"http://127.0.0.1:{self.server.server_port}"
        raw = self.body()
        if url.path == "/functions/desktopExchange":
            d = json.loads(raw)["data"]
            ok = d["code"] == CODE and b64(hashlib.sha256(d["code_verifier"].encode()).digest()) == state["challenge"]
            return self.reply(200 if ok else 400, {"result": {"customToken": "custom"}} if ok else "bad code")
        if url.path.endswith("accounts:signInWithCustomToken"):
            assert json.loads(raw)["token"] == "custom"
            return self.reply(200, {"idToken": TOKEN, "refreshToken": "r+1/=", "expiresIn": "3600"})
        if url.path.endswith("accounts:lookup"):
            return self.reply(200, {"users": [{"email": "test@example.invalid", "displayName": "Test"}]})
        if url.path == "/securetoken/v1/token":
            form = dict(urllib.parse.parse_qsl(raw.decode()))
            if form.get("refresh_token") != "r+1/=":
                return self.reply(400, "bad refresh")
            return self.reply(200, {"id_token": TOKEN, "refresh_token": "r+1/=", "expires_in": "3600"})
        if not self.authed():
            return self.reply(401, "no token")
        if url.path == "/functions/startTask":
            text = raw.decode("latin1")
            fields = {}
            boundary = "--" + self.headers["Content-Type"].split("boundary=")[1]
            for part in text.split(boundary)[1:-1]:
                head, _, value = part.partition("\r\n\r\n")
                name = head.split('name="')[1].split('"')[0]
                fields[name] = head if name == "file" else value[:-2]
            state["uploads"].append(fields)
            state["polls"] = 0
            if fields["model"] == "upscayl-lite-4x":
                return self.reply(402, "Not enough credits")
            return self.reply(200, {"status": "success", "data": {"taskId": fields["model"]}})
        if url.path == "/functions/getTaskStatus":
            task = json.loads(raw)["data"]["taskId"]
            state["polls"] += 1
            if task == "upscayl-natural-max-4x" or state["polls"] < 2:
                data = {"status": "PROCESSING", "progress": "42.4"}
            elif task == "upscayl-clear-boost-4x":
                data = {"status": "PROCESS_FAILED", "error": "GPU fell over"}
            else:
                data = {"status": "PROCESSED", "files": [{"downloadLink": base + "/files/o%2Fr.png"}]}
            return self.reply(200, {"status": "success", "data": data})
        if url.path.endswith("/users/u1:runQuery"):
            q = json.loads(raw)["structuredQuery"]
            first = 0
            if "startAt" in q:
                assert q["startAt"]["before"] is False
                first = int(q["startAt"]["values"][1]["referenceValue"][-2:]) + 1
            rows = [{"document": task_doc(n, base)} for n in range(first, 15)][: q["limit"]]
            return self.reply(200, rows or [{"readTime": "x"}])
        self.reply(404, "missing")


def script(name, text):
    path = os.path.join(tmp, name)
    with open(path, "w") as f:
        f.write(text)
    os.chmod(path, 0o755)


store = os.path.join(tmp, "keyring")
script("secret-tool", f"""#!/bin/sh
case "$1" in
  store) cat > '{store}' ;;
  lookup) cat '{store}' 2>/dev/null ;;
  clear) rm -f '{store}' ;;
esac
""")
script("browser", """#!/bin/sh
exec curl -q -s -L --noproxy '*' -o /dev/null "$1"
""")
server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
threading.Timer(120, lambda: os._exit(0)).start()
print(server.server_port, flush=True)
server.serve_forever()
