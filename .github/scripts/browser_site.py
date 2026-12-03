"""Browser regression on the checked-out public site via local HTTP."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import shutil

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
WIDTHS = (320, 393, 430, 1440)


class Handler(SimpleHTTPRequestHandler):
    def send_error(self, code, message=None, explain=None):
        if code != 404:
            return super().send_error(code, message, explain)
        body = (ROOT / "404.html").read_bytes()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def log_message(self, *_):
        pass


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(ROOT)))
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    origin = f"http://127.0.0.1:{server.server_port}"
    paths = ["/", "/preface/", "/birthday/22/", "/__missing_page_for_test__/"]
    paths += [f"/writing/{p.parent.name}/" for p in sorted((ROOT / "writing").glob("*/index.html"))]
    paths += [f"/art/{p.parent.name}/" for p in sorted((ROOT / "art").glob("*/index.html"))]
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    if not chrome:
        raise RuntimeError("Chrome or Chromium is required")
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=chrome, headless=True, args=["--no-sandbox"])
            count = 0
            for width in WIDTHS:
                ctx = browser.new_context(viewport={"width": width, "height": 900}, reduced_motion="reduce")
                ctx.route("**/*", lambda route: route.continue_() if route.request.url.startswith(origin + "/") else route.abort())
                for path in paths:
                    page = ctx.new_page()
                    issues = []
                    page.on("pageerror", lambda exc: issues.append(str(exc)))
                    page.on("requestfailed", lambda req: issues.append(f"Request failed: {req.url}"))
                    page.on("response", lambda res: issues.append(f"{res.status}: {res.url}") if res.status >= 400 and not (path.startswith("/__missing") and res.url == origin + path and res.status == 404) else None)
                    try:
                        response = page.goto(origin + path, wait_until="load")
                        assert response and response.status == (404 if path.startswith("/__missing") else 200), (width, path)
                        page.evaluate("document.fonts.ready")
                        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"Overflow {width} {path}"
                        assert page.locator("h1").count() == 1, (width, path, "h1")
                        if path == "/":
                            for canvas in page.locator("canvas").all():
                                assert canvas.evaluate("(c) => c.width > 0 && c.height > 0"), "Canvas has no dimensions"
                            assert page.locator(".work").count() >= 2
                        if path == "/preface/":
                            poster = page.locator("#poster")
                            poster.wait_for(state="visible")
                            assert poster.evaluate("(el) => el.complete && el.naturalWidth > 0"), "Poster failed"
                        for img in page.locator("img").all():
                            assert img.evaluate("(el) => el.complete && el.naturalWidth > 0"), f"Image failed {path}"
                        assert not issues, (width, path, issues)
                        if path != "/":
                            page.locator("a[href='/']").first.click()
                            page.wait_for_url(origin + "/")
                            assert page.locator("#works").count() == 1
                        else:
                            page.locator("a.work[href='/preface/']").click()
                            page.wait_for_url(origin + "/preface/")
                        assert not issues, (width, path, issues)
                        count += 1
                        print(f"PASS {width}px {path}")
                    finally:
                        page.close()
                ctx.close()
            # Test actual artwork drawing and reduced motion on the real homepage.
            for reduced in ("no-preference", "reduce"):
                page = browser.new_page(viewport={"width": 393, "height": 900}, reduced_motion=reduced)
                page.goto(origin + "/", wait_until="load")
                canvas = page.locator(".artcanvas")
                page.wait_for_function("document.querySelector('.artcanvas').width > 300")
                first = canvas.evaluate("(c) => c.toDataURL()")
                page.wait_for_timeout(450)
                second = canvas.evaluate("(c) => c.toDataURL()")
                assert (first != second) == (reduced == "no-preference"), f"Unexpected animation behavior: {reduced}"
                page.close()
            browser.close()
            print(f"PASS {count} page/width checks and 2 animation checks")
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


if __name__ == "__main__":
    main()
