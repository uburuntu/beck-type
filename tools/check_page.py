"""Check initial loads of a trusted Glyphry web kit. This executes the page's scripts."""

import argparse
import json
import mimetypes
from pathlib import Path
from urllib.parse import unquote

try:
    from playwright.sync_api import Error, sync_playwright
except ImportError as exc:
    raise SystemExit("Use Python with Playwright >= 1.48 and Chromium installed") from exc

ORIGIN = "https://glyphry.invalid/"
PUBLIC = {"index.html", "font.css", "font.woff2", "OFL.txt"}
RESERVED = {s.lower() for s in PUBLIC} | {"base.ttf", "recipe.json", "report.json"}


def read_file(root, name):
    path = root
    for part in name.split("/"):
        if part in ("", ".", "..") or "\\" in part or ":" in part:
            raise ValueError(f"Invalid preview path: {name!r}")
        path /= part
        if path.is_symlink():
            raise ValueError(f"Unexpected symlink: {name!r}")
    if not path.is_file():
        raise ValueError(f"Missing or irregular file: {name!r}")
    return path.read_bytes()


def snapshot(root):
    # Use the manifest as an allowlist even if the page was edited since export.
    if any(p.is_symlink() for p in (*reversed(root.parents), root)):
        raise ValueError("Use a kit directory without symlinks")
    report = json.loads(read_file(root, "report.json"))
    listed = report.get("preview_sha256", {}) if isinstance(report, dict) else None
    if not isinstance(listed, dict):
        raise TypeError("Expected a web report with an optional preview_sha256 object")
    for name in listed:
        if name != "index.html" and name.split("/")[0].lower() in RESERVED:
            raise ValueError(f"Reserved preview path: {name!r}")
    return {name: read_file(root, name) for name in sorted(PUBLIC | listed.keys())}


def drawn_fonts(page):
    # Chromium reports fonts for nearby text nodes. Names may recur across nodes.
    cdp = page.context.new_cdp_session(page)
    cdp.send("DOM.enable")
    cdp.send("CSS.enable")
    root = cdp.send("DOM.getDocument")["root"]["nodeId"]
    ids = cdp.send("DOM.querySelectorAll", {"nodeId": root, "selector": "body, body *"})
    fonts = {"web": set(), "system": set()}
    for node in ids["nodeIds"]:
        for face in cdp.send("CSS.getPlatformFontsForNode", {"nodeId": node})["fonts"]:
            kind = "web" if face["isCustomFont"] else "system"
            fonts[kind].add(face.get("postScriptName") or face["familyName"])
    return {kind: sorted(names) for kind, names in fonts.items()}


def check(browser, files, width, height, mobile):
    loaded, blocked, errors = set(), set(), set()

    def serve(route):
        url = route.request.url
        name = unquote(url.removeprefix(ORIGIN).partition("?")[0]) or "index.html"
        if url.startswith(ORIGIN) and name in files and route.request.method == "GET":
            loaded.add(name)
            mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
            route.fulfill(content_type=mime, body=files[name])
        else:
            blocked.add(url)
            route.abort()

    def console(message):
        if message.type == "error":
            errors.add(message.text)

    viewport = {"width": width, "height": height}
    fonts = {}
    with browser.new_context(
        viewport=viewport,
        is_mobile=mobile,
        has_touch=mobile,
        offline=True,
        service_workers="block",
    ) as context:
        if not hasattr(context, "route_web_socket"):
            raise ValueError("Playwright >= 1.48 is required for WebSocket interception")
        context.route("**/*", serve)
        # A routed socket stays mocked unless the handler calls connect_to_server.
        context.route_web_socket("**/*", lambda socket: blocked.add(socket.url))
        context.on("console", console)
        context.on("weberror", lambda event: errors.add(str(event.error)))
        page = context.new_page()
        try:
            page.goto(ORIGIN + "index.html", wait_until="networkidle", timeout=15000)
            page.evaluate("document.fonts.ready")
            fonts = drawn_fonts(page)
        except Error as exc:
            errors.add(str(exc))
    return {
        "viewport": viewport,
        "loaded": sorted(loaded),
        "fonts": fonts,
        "blocked": sorted(blocked),
        "errors": sorted(errors),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kit", type=Path)
    parser.add_argument("--chromium", help="Chromium executable (default: Playwright's Chromium)")
    args = parser.parse_args()
    try:
        files = snapshot(args.kit.absolute())
        with (
            sync_playwright() as pw,
            pw.chromium.launch(
                executable_path=args.chromium, args=["--host-resolver-rules=MAP * ~NOTFOUND"]
            ) as browser,
        ):
            results = {
                "desktop": check(browser, files, 1440, 900, False),
                "phone": check(browser, files, 390, 844, True),
            }
    except (TypeError, ValueError, OSError, Error) as exc:
        parser.error(str(exc))
    print(json.dumps(results, indent=2))
    return int(any(r["errors"] or r["blocked"] for r in results.values()))


if __name__ == "__main__":
    raise SystemExit(main())
