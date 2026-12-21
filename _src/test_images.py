"""Каждая иллюстрация статьи отдаётся как <picture> с WebP, файл WebP существует и не больше JPG."""
import glob, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bad = []
for page in glob.glob(os.path.join(ROOT, "**/index.html"), recursive=True):
    html = open(page, encoding="utf-8").read()
    for fig in re.findall(r'<figure class="shot">(.*?)</figure>', html, re.S):
        m = re.search(r'<source type="image/webp" srcset="([^"]+)">', fig)
        jpg = re.search(r'<img src="([^"]+\.jpg)"', fig)
        if not (m and jpg):
            bad.append((page, "no webp source")); continue
        w, j = os.path.join(ROOT, m.group(1).lstrip("/")), os.path.join(ROOT, jpg.group(1).lstrip("/"))
        if not os.path.exists(w) or os.path.getsize(w) > os.path.getsize(j):
            bad.append((page, "webp missing or larger"))
print(f"{len(bad)} problems"); [print(*b) for b in bad[:5]]
sys.exit(1 if bad else 0)
