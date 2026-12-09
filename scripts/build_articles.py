"""Builds shimrit-design/src/content/articles.json + public/blog images from extracted JSON.
Usage: python3 -I scripts/build_articles.py <extracted_dir> <shimrit-design repo>"""
import sys, json, os, re, urllib.parse, urllib.request, hashlib
from PIL import Image
ex, repo = sys.argv[1], sys.argv[2]
SITE = "https://www.shimrit-design.co.il"
META = {  # slug -> (path or None, keywords from Search Console)
 "a1": ("עיצוב-סלון-מודרני-יוקרתי", None, ["עיצוב סלון מודרני יוקרתי", "עיצוב סלון מודרני", "סלון יוקרתי", "עיצוב קיר סלון מודרני", "סלון מעוצב מודרני"]),
 "a2": ("interior-design-pricing-guide", None, ["כמה עולה מעצבת פנים", "מעצבת פנים מחיר", "מחיר מעצבת פנים", "כמה עולה עיצוב פנים"]),
 "a3": ("interior-design-trends-2026", "/post/interior-design-trends-2026", ["טרנדים בעיצוב פנים 2026", "מגמות עיצוב פנים"]),
 "a4": ("תכנון-תאורה-לבית-המדריך-המלא", None, ["תכנון תאורה לבית", "עיצוב תאורה לבית", "תכנון תאורה"]),
 "a5": ("עיצוב-חדרי-רחצה-יוקרתיים", None, ["עיצוב חדרי רחצה", "עיצוב מקלחת הורים", "חדר רחצה יוקרתי"]),
 "a6": ("איך-להפוך-דירת-קבלן-לדירה-יחודית", None, ["עיצוב דירת קבלן", "עיצוב דירות קבלן", "עיצוב פנים דירת קבלן"]),
 "a7": ("המדריך-המלא-למטבח-מושלם", None, ["עיצוב מטבח", "תכנון מטבח", "עיצוב פנים מטבח"]),
 "a8": ("סגנונות-עיצוב-פנים", None, ["סגנונות עיצוב פנים", "סגנון עיצוב לבית"]),
 "a9": ("interior-design-mood-board-2025", None, ["לוח השראה בעיצוב פנים", "מוד בורד עיצוב פנים"]),
 "a10": ("renovation-interior-design-budget-planning", None, ["כמה עולה שיפוץ דירה", "תקציב שיפוץ"]),
 "a11": ("smart-home-design", "/post/smart-home-design", ["תכנון בית חכם", "בית חכם"]),
 "a12": ("עיצוב-חדר-שינה-הורים", None, ["עיצוב חדר שינה הורים", "חדר שינה הורים"]),
 "a13": ("איך-להפוך-את-הבית-לדירת-יוקרה", None, ["עיצוב דירות יוקרה", "עיצוב פנים יוקרתי", "עיצוב בית יוקרתי"]),
 "a14": ("טיפים-של-מעצבת-פנים", None, ["טיפים של מעצבת פנים", "טיפים לעיצוב פנים"]),
 "a15": ("חומרים-טבעיים-לעיצוב-פנים", None, ["חומרים טבעיים לעיצוב פנים"]),
}
def rel(t):  # absolute old-site links -> relative, decoded
    return re.sub(r"\]\((https?://(?:www\.)?shimrit-design\.co\.il)?(/[^)]*)\)",
                  lambda m: "](" + urllib.parse.unquote(m.group(2)) + ")", t)
def fetch(url, slug, n):
    slug = DIRS[slug]
    url = url.replace("%2B", "+") if False else url
    ext = os.path.splitext(urllib.parse.urlparse(url).path)[1].lower() or ".jpg"
    d = os.path.join(repo, "public", "blog", slug); os.makedirs(d, exist_ok=True)
    name = f"{n:02d}-{hashlib.md5(url.encode()).hexdigest()[:6]}{ext}"
    fp = os.path.join(d, name)
    if not os.path.exists(fp):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        data = urllib.request.urlopen(req, timeout=60).read(); open(fp, "wb").write(data)
    w, h = Image.open(fp).size
    return f"/blog/{slug}/{name}", w, h
import glob
for f in sorted(glob.glob(os.path.join(ex, "a*.json")), key=lambda x: int(re.search(r"a(\d+)", x).group(1))):
    k = os.path.basename(f)[:-5]
    if k in META: continue
    cp = urllib.parse.unquote(json.load(open(f, encoding="utf-8"))["canonical"].replace(SITE, "")).lstrip("/")
    META[k] = (cp.split("/")[-1], ("/" + cp) if "/" in cp else None, [])
DIRS = {m[0]: k for k, m in META.items()}
posts = []
for key, (slug, path, kw) in META.items():
    d = json.load(open(os.path.join(ex, key + ".json"), encoding="utf-8"))
    cache, n, body = {}, 0, []
    def image(src, alt, cap=None):
        global n
        if src not in cache:
            n += 1
            try: cache[src] = fetch(src, slug, n)
            except Exception as e: print("  skip image", src[-50:], e); cache[src] = None
        if cache[src] is None: return None
        p, w, h = cache[src]
        return {"src": p, "alt": alt or d["h1"], "width": w, "height": h, **({"caption": cap} if cap else {})}
    for b in d["blocks"]:
        t = b["type"]
        if t == "img":
            im = image(b["src"], b["alt"], b.get("caption"))
            if im: body.append({"type": "img", "image": im})
        elif t in ("p", "h2", "h3", "quote"): body.append({"type": t, "text": rel(b["text"])})
        elif t in ("ul", "ol"): body.append({"type": "ul", "items": [rel(x) for x in b["items"]]})
        elif t == "faq": body.append({"type": "faq", "q": b["q"], "a": rel(b["a"])})
        elif t == "table": body.append({"type": "table", "rows": [[rel(c) for c in r] for r in b["rows"]]})
        elif t == "cards": body.append({"type": "cards", "items": b["items"]})
    # cover = og image
    cover = (image(d["ogImage"], d["h1"]) if d.get("ogImage") else None) or next(x["image"] for x in body if x["type"] == "img")
    first_p = next(x["text"] for x in body if x["type"] == "p")
    posts.append({
        "slug": slug, **({"path": path} if path else {}),
        "title": d["h1"], "seoTitle": re.sub(r"\s*\|\s*שמרית אוחיון\s*$", "", d["metaTitle"]), "description": d["description"],
        "excerpt": re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", first_p)[:180],
        "date": (d["published"] or "2026-01-01")[:10], **({"updated": d["modified"][:10]} if d.get("modified") else {}),
        "keywords": kw or [d["h1"]], "cover": cover, "body": body, "published": True,
    })
    print(slug, len(body), "blocks", n, "images")
json.dump(posts, open(os.path.join(repo, "src/content/articles.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
