"""Lokaler Test-Server für Filament-Bestand.

Liefert die App aus und spielt die zwei GitHub-API-Aufrufe nach, die sie braucht
(Repo prüfen, bestand.json lesen und schreiben). Die echten Daten auf GitHub werden
dabei nie berührt: Läuft die App auf localhost oder 127.0.0.1, spricht sie nur mit /api hier.

Aufruf:  py tests/mock_api.py [port] [--leer] [--verzoegerung SEK]
  http://localhost:8768 und http://127.0.0.1:8768 haben getrennte Speicher,
  also zwei „Geräte“ (z. B. Laptop und Handy) mit demselben Repo.
  Schlüssel: beliebiger Text, außer „falsch“ (dann kommt 401 wie bei einem abgelaufenen Schlüssel).
  --leer          ohne Beispieldaten starten (sonst tests/beispiel.json)
  --verzoegerung  nach dem Speichern liefert GET so lange noch den alten Stand (wie GitHub manchmal)
Daten liegen nur im Arbeitsspeicher. Server beenden = alles weg.
"""
import base64, hashlib, json, sys, threading, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, unquote

ROOT = Path(__file__).resolve().parent.parent
OWNER, REPO = "bastimueller213-png", "filament-bestand-daten"
LOCK = threading.Lock()
FILES = {}       # Pfad -> Inhalt (bytes)
ALT = {}         # Pfad -> (alter Inhalt, bis Zeitpunkt) für --verzoegerung
args = sys.argv[1:]
PORT = int(next((a for a in args if a.isdigit()), 8768))
LAG = float(args[args.index("--verzoegerung") + 1]) if "--verzoegerung" in args else 0.0
if "--leer" not in args and (ROOT / "tests" / "beispiel.json").exists():
    FILES["bestand.json"] = (ROOT / "tests" / "beispiel.json").read_bytes()


def blob_sha(b):
    return hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(ROOT), **k)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *a):
        if self.path.startswith("/api/") and self.command == "PUT":
            sys.stderr.write("%s %s\n" % (self.command, fmt % a))

    def antwort(self, code, obj=None, kopf=None):
        b = json.dumps(obj).encode() if obj is not None else b""
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        for k, v in (kopf or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def api(self, methode):
        n = int(self.headers.get("Content-Length") or 0)
        rumpf = json.loads(self.rfile.read(n) or b"{}") if n else {}
        teile = [unquote(p) for p in urlparse(self.path).path.split("/")[2:]]
        auth = self.headers.get("Authorization", "")
        if not auth.startswith("Bearer ") or auth[7:].strip() in ("", "falsch"):
            return self.antwort(401, {"message": "Bad credentials"})
        if len(teile) < 3 or teile[0] != "repos" or teile[1] != OWNER or teile[2] != REPO:
            return self.antwort(404, {"message": "Not Found"})
        if len(teile) == 3 and methode == "GET":
            return self.antwort(200, {"full_name": f"{OWNER}/{REPO}", "private": True})
        if len(teile) < 5 or teile[3] != "contents":
            return self.antwort(404, {"message": "Not Found"})
        pfad = "/".join(teile[4:])
        with LOCK:
            akt = FILES.get(pfad)
            if methode == "GET":
                alt = ALT.get(pfad)
                if alt and time.time() < alt[1]:
                    akt = alt[0]
                if akt is None:
                    return self.antwort(404, {"message": "Not Found"})
                sha = blob_sha(akt)
                etag = f'"{sha}"'
                if self.headers.get("If-None-Match") == etag:
                    self.send_response(304)
                    self.send_header("ETag", etag)
                    self.end_headers()
                    return
                return self.antwort(200, {"name": pfad, "path": pfad, "sha": sha, "encoding": "base64",
                                          "content": base64.encodebytes(akt).decode()}, {"ETag": etag})
            if methode == "PUT":
                if akt is not None and not rumpf.get("sha"):
                    return self.antwort(422, {"message": "Invalid request.\n\n\"sha\" wasn't supplied."})
                if akt is not None and rumpf["sha"] != blob_sha(akt):
                    return self.antwort(409, {"message": f"{pfad} does not match {rumpf['sha']}"})
                neu = base64.b64decode(rumpf["content"])
                if LAG and akt is not None:
                    ALT[pfad] = (akt, time.time() + LAG)
                FILES[pfad] = neu
                print(f"  Commit: {rumpf.get('message')}", flush=True)
                return self.antwort(201 if akt is None else 200,
                                    {"content": {"path": pfad, "sha": blob_sha(neu)}, "commit": {"message": rumpf.get("message")}})
        return self.antwort(405, {"message": "Method not allowed"})

    def do_GET(self):
        if self.path.startswith("/api/"):
            return self.api("GET")
        return super().do_GET()

    def do_PUT(self):
        if self.path.startswith("/api/"):
            return self.api("PUT")
        self.send_error(405)


if __name__ == "__main__":
    print(f"Test-Server: http://localhost:{PORT} und http://127.0.0.1:{PORT} (zwei Geräte), Verzögerung {LAG} s", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
