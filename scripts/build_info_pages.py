"""Builds shimrit-design/src/content/info-pages.json from extracted core pages.
Usage: python3 -I scripts/build_info_pages.py <extracted_dir> <repo>"""
import sys, os, re, json, hashlib, urllib.parse, urllib.request
from PIL import Image
ex, repo = sys.argv[1], sys.argv[2]
PAGES = [("c2", "interior-designer-center", "/מעצבת-פנים-במרכז", True), ("c3", "client-testimonials", "/לקוחות-ממליצים", True),
         ("c4", "faq", "/שאלות-ותשובות", True), ("c5", "press", "/מהתקשורת", True), ("c6", "accessibility", "/הצהרת-נגישות", True),
         ("c7", "interior-design-modiin", "/עיצוב-פנים-במודיעין", True), ("c13", "synergy-design-tel-aviv", "/עיצוב-סינרגי-תל-אביב", True)]
rel = lambda t: re.sub(r"\]\((https?://(?:www\.)?shimrit-design\.co\.il)?(/[^)]*)\)", lambda m: "](" + urllib.parse.unquote(m.group(2)) + ")", t)
def fetch(url, slug, n):
    d = os.path.join(repo, "public", "images", "info", slug); os.makedirs(d, exist_ok=True)
    fp = os.path.join(d, f"{n:02d}{os.path.splitext(urllib.parse.urlparse(url).path)[1].lower() or '.jpg'}")
    if not os.path.exists(fp):
        data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read(); open(fp, "wb").write(data)
    w, h = Image.open(fp).size
    return "/" + os.path.relpath(fp, os.path.join(repo, "public")), w, h
out = []
for key, slug, path, idx in PAGES:
    d = json.load(open(os.path.join(ex, key + ".json"), encoding="utf-8"))
    blocks, n = [], 0
    for b in d["blocks"]:
        t = b["type"]
        if t == "p" and (b["text"] == d["h1"] or "=====" in b["text"] or b["text"].startswith("כרטיס המעבר")): continue
        if t == "img":
            n += 1
            try: p, w, h = fetch(b["src"], slug, n)
            except Exception as e: print("  skip image", e); continue
            blocks.append({"type": "img", "image": {"src": p, "alt": b["alt"] or d["h1"], "width": w, "height": h}})
        elif t in ("p", "h2", "h3", "quote"): blocks.append({"type": t, "text": rel(b["text"])})
        elif t in ("ul", "ol"): blocks.append({"type": "ul", "items": [rel(x) for x in b["items"]]})
        elif t == "faq": blocks.append({"type": "faq", "q": b["q"], "a": rel(b["a"])})
        elif t == "table": blocks.append({"type": "table", "rows": [[rel(c) for c in r] for r in b["rows"]]})
    over = {"synergy-design-tel-aviv": ("עיצוב פנים סינרגי בתל אביב", "עיצוב ותכנון דירות בתל אביב בגישה הסינרגית: דירה שנראית נכון ומרגישה נכון, עם ליווי מלא מהתכנון ועד המסירה. שמרית אוחיון, מעצבת פנים.")}
    out.append({"slug": slug, "path": path, "title": d["h1"], "seoTitle": over[slug][0] if slug in over else re.sub(r"\s*\|\s*שמרית אוחיון.*$", "", d["metaTitle"] or d["h1"]),
                "description": over[slug][1] if slug in over else (d["description"] or ""), "body": blocks, "indexable": idx})
    print(slug, len(blocks), "blocks")
json.dump(out, open(os.path.join(repo, "src/content/info-pages.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
