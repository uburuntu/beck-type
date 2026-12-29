"""Serve one last-good, self-contained proof on loopback. No server dependencies."""
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import import_module
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread
from time import perf_counter, sleep
from types import SimpleNamespace


ROOT = Path(__file__).resolve().parents[1]
TREES = ("toolkit", "families", "vendor", "examples")
CORE = ("pyproject.toml", "uv.lock", "becktype.py", "toolkit/dev.py", "toolkit/__init__.py")
VERSION = [1, sys.implementation.cache_tag]


def _allowed(path):
    return (not path.is_absolute() and ".." not in path.parts and "__pycache__" not in path.parts
            and (path.as_posix() in CORE or (bool(path.parts) and path.parts[0] in TREES)))


def _digest(path):
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


RENDERER = _digest(ROOT / "toolkit/outputs.py")


def _build(family_id, folder):
    """Run only in the fresh worker. Record project files opened by trusted packages."""
    reads = {key: _digest(ROOT / key) for key in CORE}

    def track(event, args):
        if event != "open" or not isinstance(args[0], str):
            return
        path = Path(args[0]).absolute()
        if path.is_relative_to(ROOT):
            relative = path.relative_to(ROOT)
            key = relative.as_posix()
            if _allowed(relative) and key not in reads:
                reads[key] = None  # Guard the digest's own open event.
                reads[key] = _digest(path)

    sys.addaudithook(track)
    from families import collection
    from .outputs import Outputs, Specimen

    family = next(f for f in collection() if f.id == family_id)
    out = Outputs(folder)
    manifest = {}

    class Page(Specimen):
        def render(self, template, payload, *, parts=()):
            before = set(reads)
            result = super().render(template, payload, parts=parts)
            # Only files first consulted by render() can skip font compilation.
            manifest.update(template=str(template.relative_to(ROOT)), payload=payload,
                            parts=[{"file": str(p.relative_to(ROOT))} if isinstance(p, Path) else p
                                   for p in parts], view=sorted(set(reads) - before))
            return result

    page = Page(out, family, False)
    import_module(family.module).matrix(page)
    html = out.files[page.path]
    manifest.update(version=VERSION, inputs=reads, proof=hashlib.sha256(html).hexdigest())
    (folder / "proof.html").write_bytes(html)
    (folder / "state.json").write_text(json.dumps(manifest), encoding="utf8")


class Preview:
    """Publish a complete snapshot or leave the previous successful one in place."""
    def __init__(self, family, root=ROOT):
        self.family = family
        self.root = root
        self.folder = root / "dist/dev" / family
        self.cache = self.folder / "state.json"
        self.inputs = {}
        self.view = set()
        self.html = b""
        self.status = {"revision": "", "message": "Building the first proof…"}
        self.last = None
        try:
            cached = json.loads(self.cache.read_bytes())
            html = (self.folder / "proof.html").read_bytes()
            paths = [cached["template"], *cached["inputs"],
                     *(p["file"] if isinstance(p, dict) else Path("toolkit") / p for p in cached["parts"])]
            if (cached["version"] == VERSION and isinstance(cached["inputs"], dict)
                    and set(CORE).issubset(cached["inputs"]) and set(cached["view"]) <= cached["inputs"].keys()
                    and all(_allowed(Path(k)) for k in paths)
                    and cached["proof"] == hashlib.sha256(html).hexdigest()):
                self._adopt(cached, html)
        except (OSError, ValueError, KeyError, TypeError):
            pass  # Absent or incomplete cache.

    def _adopt(self, manifest, html):
        self.manifest = manifest
        self.inputs = manifest["inputs"]
        self.view = set(manifest["view"])
        self.html = html
        self.status = {"revision": manifest["proof"], "message": ""}

    def _retry_inputs(self):
        # A missing import may have failed before the worker could open it.
        names = {*CORE, *self.inputs}
        for folder in TREES:
            names.update(p.relative_to(self.root).as_posix() for p in (self.root / folder).rglob("*")
                         if "__pycache__" not in p.parts and p.is_file())
        return names

    def refresh(self):
        from .fonts import Fault

        start = perf_counter()
        watch = self._retry_inputs() if not self.inputs or self.status.get("error") else self.inputs
        snapshot = {key: _digest(self.root / key) for key in watch}
        if self.last == snapshot:
            return None
        changed = {k for k, v in self.inputs.items() if snapshot.get(k) != v}
        mode = "cache"
        if changed or not self.inputs:
            can_render = changed and changed <= self.view and self.inputs.get("toolkit/outputs.py") == RENDERER
            mode = "render" if can_render else "build"
        self.status = {"revision": self.status["revision"], "message": "Updating proof…"}
        if mode == "cache":
            self.status = {"revision": self.status["revision"], "message": ""}
        else:
            try:
                if mode == "render":
                    self._render(snapshot)
                else:
                    self._update()
            except (Fault, OSError, ValueError, subprocess.SubprocessError) as exc:
                prefix = "Showing the last good proof." if self.html else "Waiting for a valid proof."
                reason = json.dumps(exc.detail) if isinstance(exc, Fault) else str(exc)
                self.status = {"revision": self.status["revision"], "error": True,
                               "message": f"Build failed. {prefix}\n{reason}"}
        # If the user repaired a broken input during the build, retry on the next poll.
        if self.status.get("error"):
            self.last = {k: _digest(self.root / k) for k in self._retry_inputs()}
            if any(self.last.get(k) != v for k, v in snapshot.items()):
                self.last = None
        else:
            self.last = self.inputs
        return {**self.status, "mode": mode, "family": self.family,
                "ms": round((perf_counter() - start) * 1000, 2)}

    def _render(self, snapshot):
        from .outputs import Outputs, Specimen

        state = self.manifest
        out = Outputs(self.folder)
        page = Specimen(out, SimpleNamespace(id="proof"), False)
        parts = [self.root / p["file"] if isinstance(p, dict) else p for p in state["parts"]]
        page.render(self.root / state["template"], state["payload"], parts=parts)
        html = out.files[page.path]
        inputs = {k: snapshot[k] for k in self.inputs}
        manifest = {**state, "inputs": inputs, "proof": hashlib.sha256(html).hexdigest()}
        out.add("state.json", json.dumps(manifest).encode())
        out.publish()
        self._adopt(manifest, html)

    def _update(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=self.folder) as tmp:
            # Ignore old bytecode even for equal-length edits in the same second.
            cmd = [sys.executable, "-B", "-X", f"pycache_prefix={tmp}", "-m", "toolkit.dev", self.family, tmp]
            job = subprocess.run(cmd, cwd=self.root, capture_output=True, text=True)
            if job.returncode:
                raise ValueError(job.stderr.strip()[-1200:] or f"Worker exited {job.returncode}")
            manifest = json.loads((Path(tmp) / "state.json").read_bytes())
            html = (Path(tmp) / "proof.html").read_bytes()
            for name in ("proof.html", "state.json"):
                os.replace(Path(tmp) / name, self.folder / name)
            self._adopt(manifest, html)


def _script(revision):
    return ('''<script>(() => {
const revision = "''' + revision + '''";
const notice = document.createElement("div");
notice.id = "beck-dev";
notice.setAttribute("role", "status");
notice.style.cssText = "position:fixed;bottom:0;inset-inline:0;z-index:2147483647;padding:12px 18px;"
  + "color:white;background:#1c201e;font:14px/1.5 monospace;white-space:pre-wrap;"
  + "overflow-wrap:anywhere;overflow:auto;max-height:35vh";
document.body.append(notice);
async function update() {
  try {
    const response = await fetch("/__beck/status", {cache:"no-store"});
    const status = await response.json();
    if (status.revision !== revision) return location.reload();
    notice.style.background = status.error ? "#972708" : "#1c201e";
    notice.textContent = status.message;
  } catch { notice.textContent = "Lost connection to the local proof server. Retrying…"; }
  notice.hidden = !notice.textContent;
  setTimeout(update, 500);
}
update();
})();</script>''').encode()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        preview = self.server.preview
        port = self.server.server_port
        suffix = "" if port == 80 else f":{port}"
        if self.headers.get("Host") not in ("127.0.0.1" + suffix, "localhost" + suffix):
            return self.send_error(403)
        path = self.path.partition("?")[0]
        if path == "/__beck/status":
            data = json.dumps(preview.status).encode()
            kind = "application/json"
        elif path == "/":
            html = preview.html
            revision = hashlib.sha256(html).hexdigest() if html else ""
            data = (html or b'<!doctype html><meta charset="utf-8"><title>Beck Type</title><body>') + _script(revision)
            kind = "text/html"
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass  # Reloading a page can close a previous request.


def serve(family, port):
    from .fonts import Fault

    if not 0 <= port <= 65535:
        raise Fault("DEV_PORT", expected="0..65535")
    preview = Preview(family)
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        server.preview = preview
        url = f"http://127.0.0.1:{server.server_port}/"
        print(json.dumps({"url": url, "family": family}), flush=True)
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            while True:
                update = preview.refresh()
                if update:
                    print(json.dumps(update), flush=True)
                sleep(.4)
        except KeyboardInterrupt:
            try:
                server.shutdown()
            except KeyboardInterrupt:
                pass  # Some launchers relay a second interrupt during shutdown.
    return {"family": family, "stopped": True}


if __name__ == "__main__":
    try:
        _build(sys.argv[1], Path(sys.argv[2]))
    except Exception as exc:
        if not hasattr(exc, "detail"):
            raise
        sys.exit(json.dumps(exc.detail, ensure_ascii=False))
