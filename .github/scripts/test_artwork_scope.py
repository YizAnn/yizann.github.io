"""Run existing public regression tools with a synthetic artwork in a temporary checkout."""
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path
from verify_site import allowed_art_path

ROOT = Path(__file__).resolve().parents[2]
GOOD = ["art/line-test/index.html", "art/line-test/style.css", "art/line-test/assets/line.svg", "art/line-test/motion.js", "art/line-test/font.woff2"]
BAD = ["art/line-test/.env", "art/../index.html", "art/line-test/private/photo.jpg", "art/line-test/other.html", "art/line-test/users/x.png", "art/con/index.html", "art/line-test/assets/aux.txt"]
assert all(map(allowed_art_path, GOOD))
assert not any(map(allowed_art_path, BAD))
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp) / "public"
    shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    slug = "ci-art-" + uuid.uuid4().hex
    art = root / "art" / slug
    assert not art.exists()
    (art / "assets").mkdir(parents=True)
    url = f"https://yizann.github.io/art/{slug}/"
    (art / "index.html").write_text(f'''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Test art</title><meta name="description" content="Synthetic fixture"><link rel="canonical" href="{url}"><meta property="og:url" content="{url}"><meta property="og:title" content="Test art"><meta property="og:type" content="article"><meta property="og:description" content="Synthetic fixture"><meta property="og:image" content="https://yizann.github.io/_cdn/static/yizann-icon-v2.png"><link rel="stylesheet" href="style.css"><script src="motion.js" defer></script></head><body><main><a href="/">Home</a><h1>Test art</h1><img src="assets/line.svg" alt="Line"></main></body></html>''', encoding="utf-8")
    (art / "style.css").write_text("body{margin:0}img{width:100%;max-width:300px;height:auto}", encoding="utf-8")
    (art / "motion.js").write_text("document.documentElement.dataset.fixture='ready';", encoding="utf-8")
    (art / "assets/line.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="50"><path d="M0 0L100 50" stroke="black"/></svg>', encoding="utf-8")
    home = root / "index.html"
    original = home.read_bytes()
    marker = b'<footer class="foot">'
    assert original.count(marker) == 1
    home.write_bytes(original.replace(marker, f'<section id="art-regression-fixture" class="index"><a class="work" href="/art/{slug}/">Test art</a></section>'.encode() + marker, 1))
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    for script in ("verify_site.py", "browser_site.py"):
        subprocess.run([sys.executable, str(root / ".github/scripts" / script)], cwd=root, check=True)
    # Negative fixture: unapproved type must fail before publication.
    (art / "secret.json").write_text("{}", encoding="utf-8")
    subprocess.run(["git", "add", f"art/{slug}/secret.json"], cwd=root, check=True)
    result = subprocess.run([sys.executable, str(root / ".github/scripts/verify_site.py")], cwd=root, capture_output=True, text=True)
    assert result.returncode != 0 and f"Unexpected tracked path: art/{slug}/secret.json" in result.stderr
    print("PASS artwork allowlist, synthetic artwork full browser regression and forbidden file rejection")
