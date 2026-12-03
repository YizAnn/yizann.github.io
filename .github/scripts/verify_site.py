"""Check public site only. No network, secrets, or deployment permissions."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
ORIGIN = "https://yizann.github.io"
BASE = ("index.html", "preface/index.html", "birthday/22/index.html", "404.html")
errors = []


def check(ok, message):
    if not ok:
        errors.append(message)


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.path = path
        self.meta = {}
        self.canon = []
        self.links = []
        self.ids = set()
        self.title = 0
        self.viewport = 0
        self.lang = False
        self.home = False
        self.works = set()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = bool(a.get("lang"))
        if tag == "title":
            self.title += 1
        if a.get("id"):
            check(a["id"] not in self.ids, f"{self.path}: duplicate id {a['id']}")
            self.ids.add(a["id"])
        if tag == "meta":
            key = a.get("property") or a.get("name")
            if key:
                check(key not in self.meta, f"{self.path}: duplicate meta {key}")
                self.meta[key] = a.get("content", "")
        if tag == "link" and a.get("rel") == "canonical":
            self.canon.append(a.get("href"))
        if tag == "a":
            self.home |= a.get("href") == "/"
            if "work" in (a.get("class") or "").split():
                self.works.add(a.get("href"))
        for attr in ("href", "src", "poster"):
            if a.get(attr):
                self.links.append(a[attr])


def resolve_local(raw, source):
    u = urlsplit(raw)
    if u.scheme or u.netloc:
        if u.scheme == "https" and u.netloc == "yizann.github.io":
            pass
        else:
            return None, None
    path = unquote(u.path)
    if not path:
        return source, u.fragment
    p = (ROOT / path.lstrip("/") if path.startswith("/") else source.parent / path).resolve()
    if not p.is_relative_to(ROOT):
        errors.append(f"{source.relative_to(ROOT)}: link outside site {raw}")
        return None, None
    if p.is_dir() or path.endswith("/"):
        p = p / "index.html"
    return p, u.fragment


def allowed_art_path(name):
    parts = name.split("/")
    if len(parts) < 3 or parts[0] != "art" or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", parts[1]) or len(parts[1]) > 80 or len(name) > 330:
        return False
    reserved = {"con", "prn", "aux", "nul"} | {f"{p}{i}" for p in ("com", "lpt") for i in range(1, 10)}
    for part in parts[1:]:
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,95}", part) or part.endswith(".") or part.split(".")[0].lower() in reserved or part.lower() in {"node_modules", "private", "drafts", "history", "secrets", "users"}:
            return False
    return parts[2:] == ["index.html"] or Path(parts[-1]).suffix.lower() in {".css", ".js", ".svg", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".woff2", ".txt"}


def main():
    # Restrict tracked public files to explicit site paths and maintenance code.
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0")
    allowed = re.compile(r"(?:\.nojekyll|README\.md|404\.html|index\.html|preface/index\.html|birthday/22/index\.html|writing/[a-z0-9]+(?:-[a-z0-9]+)*/index\.html|styles/[a-zA-Z0-9_-]+\.css|scripts/[a-zA-Z0-9_-]+\.js|_cdn/static/[a-zA-Z0-9_.-]+\.(?:svg|png|webp|jpe?g|woff2|txt)|\.github/(?:workflows/[a-zA-Z0-9_-]+\.yml|scripts/[a-zA-Z0-9_-]+\.py))\Z")
    for name in filter(None, tracked):
        check(bool(allowed.fullmatch(name)) or allowed_art_path(name), f"Unexpected tracked path: {name}")
        check(not (ROOT / name).is_symlink(), f"Symlink: {name}")
    check((ROOT / ".nojekyll").is_file(), "Missing .nojekyll")
    art_paths = [n for n in tracked if n.startswith("art/") and allowed_art_path(n)]
    for name in art_paths:
        check("/".join(name.split("/")[:2]) + "/index.html" in tracked, f"Orphan artwork asset: {name}")
    paths = list(BASE) + sorted(n for n in tracked if n.startswith("writing/") and n.endswith("/index.html")) + sorted(n for n in art_paths if n.count("/") == 2 and n.endswith("/index.html"))
    pages = {}
    for name in paths:
        p = ROOT / name
        if not p.is_file():
            errors.append(f"Missing page: {name}")
            continue
        page = Page(name)
        page.feed(p.read_text(encoding="utf-8"))
        page.close()
        pages[p] = page
        check(page.lang and page.title == 1 and "width=device-width" in page.meta.get("viewport", ""), f"{name}: language/title/viewport")
        check(page.home, f"{name}: missing home navigation")
        if name == "404.html":
            check("noindex" in page.meta.get("robots", "").lower(), "404 must be noindex")
        else:
            route = "/" + name.removesuffix("index.html")
            url = ORIGIN + route
            check(page.canon == [url], f"{name}: wrong canonical")
            check(page.meta.get("og:url") == url, f"{name}: wrong og:url")
            for key in ("description", "og:title", "og:type", "og:description", "og:image"):
                check(bool(page.meta.get(key)), f"{name}: missing {key}")
            if page.meta.get("og:image"):
                page.links.append(page.meta["og:image"])
    home = pages.get(ROOT / "index.html")
    if home:
        required = {"/preface/", "/birthday/22/"} | {"/" + n.removesuffix("index.html") for n in paths if n.startswith(("writing/", "art/"))}
        check("works" in home.ids and required <= home.works, "Homepage missing work links")
    for p, page in pages.items():
        for raw in page.links:
            dest, frag = resolve_local(raw, p)
            if dest:
                check(dest.is_file(), f"{page.path}: missing local target {raw}")
                if frag and dest in pages:
                    check(unquote(frag) in pages[dest].ids, f"{page.path}: missing anchor {raw}")
    for p in list((ROOT / "styles").glob("*.css")) + [ROOT / n for n in art_paths if n.lower().endswith(".css")]:
        for match in re.finditer(r"url\(\s*(['\"]?)(.*?)\1\s*\)", p.read_text(encoding="utf-8"), re.S):
            dest, _ = resolve_local(match.group(2), p)
            if dest:
                check(dest.is_file(), f"{p.name}: missing asset {match.group(2)}")
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"OK: {len(pages)} HTML pages, local references and tracked paths")


if __name__ == "__main__":
    main()
