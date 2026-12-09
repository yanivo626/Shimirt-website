"""Extracts article content verbatim from the old Duda pages into JSON blocks.
Block types: h2,h3,p,quote(callout),ul,ol,table{rows},faq{q,a},cards{items:[{tag,name,price,unit,list}]},img{src,alt,caption}
Usage: python3 -I scripts/extract_articles.py <html> <out.json>"""
import sys, json, re
from bs4 import BeautifulSoup, NavigableString, Tag
MODE = sys.argv[3] if len(sys.argv) > 3 else ""
raw = open(sys.argv[1], encoding="utf-8").read()
src = BeautifulSoup(raw, "html.parser")
meta = lambda **a: (src.find("meta", attrs=a) or {}).get("content")
ld = {}
for j in src.find_all("script", type="application/ld+json"):
    try:
        d = json.loads(j.string or "")
    except Exception: continue
    for e in (d.get("@graph", [d]) if isinstance(d, dict) else d):
        if isinstance(e, dict) and e.get("@type") in ("BlogPosting", "Article"): ld = e
canonical = (src.find("link", rel="canonical") or {}).get("href")
for t in src.find_all(["script", "style", "noscript", "nav", "footer", "form", "button"]): t.decompose()
def inline(el):
    out = ""
    for c in el.children:
        if isinstance(c, NavigableString): out += str(c)
        elif c.name == "br": out += " "
        elif c.name == "a" and c.get("href") and c.get_text(strip=True):
            out += "[%s](%s)" % (re.sub(r"\s+", " ", c.get_text(" ", strip=True)), c["href"])
        elif isinstance(c, Tag): out += inline(c)
    return re.sub(r"\s+", " ", out).strip()
BLOCK = {"article", "header", "main", "aside", "p", "ul", "ol", "table", "details", "figure", "img", "h1", "h2", "h3", "h4", "blockquote", "div", "section"}
cls = lambda e: " ".join(e.get("class", []))
blocks, seen = [], set()
def add(b):
    if not started: return
    key = json.dumps(b, ensure_ascii=False)
    if key not in seen: seen.add(key); blocks.append(b)
def img(e, caption=None):
    s = e.get("data-src") or e.get("src") or ""
    if "cdn-website" in s and "logo" not in s.lower():
        add({"type": "img", "src": s, "alt": e.get("alt", ""), **({"caption": caption} if caption else {})})
def walk(e):
    if not isinstance(e, Tag): return
    n, c = e.name, cls(e)
    global started
    if e is title_h1: started = True; return
    if n == "h1": return
    if n in ("h2", "h3", "h4"):
        t = inline(e)
        if t: add({"type": "h3" if n == "h4" else n, "text": t})
    elif n == "p":
        t = inline(e)
        if t: add({"type": "p", "text": t})
    elif n in ("ul", "ol"):
        items = [inline(li) for li in e.find_all("li") if inline(li)]
        if items: add({"type": n, "items": items})
    elif n == "table":
        add({"type": "table", "rows": [[inline(x) for x in r.find_all(["th", "td"])] for r in e.find_all("tr")]})
    elif n == "details":
        s, a = e.find("summary"), [x for x in e.children if isinstance(x, Tag) and x.name != "summary"]
        add({"type": "faq", "q": inline(s), "a": " ".join(inline(x) for x in a)})
    elif n == "figure":
        i = e.find("img"); cap = e.find("figcaption")
        if i: img(i, inline(cap) if cap else None)
    elif n == "img": img(e)
    elif n == "a" and MODE == "links" and e.get("href", "").startswith("http") and "webwecan" not in e["href"] and "wa.me" not in e["href"] and not e.find("img") and 3 <= len(inline(e)) <= 40:
        add({"type": "p", "text": "[%s](%s)" % (inline(e), e["href"])})
    elif "compare-table" in c:
        add({"type": "table", "rows": [[inline(x) for x in r.find_all("div", class_="cc")] for r in e.find_all("div", class_="compare-row")]})
    elif "price-grid" in c:
        items = []
        for card in e.find_all("div", class_="price-card"):
            g = lambda k: inline(card.find("div", class_=k)) if card.find("div", class_=k) else ""
            items.append({"tag": g("pc-tag"), "name": g("pc-name"), "price": g("pc-price"), "unit": g("pc-unit"),
                          "list": [inline(li) for li in card.find_all("li")]})
        add({"type": "cards", "items": items})
    elif n in ("div", "section", "article", "header", "main", "span", "a", "strong") or True:
        kids = [k for k in e.children if isinstance(k, Tag) and k.name in BLOCK]
        if not kids and not e.find("img"):
            t = inline(e)
            if t and n in ("div", "span") and len(t) > 25 and "meta" not in c: add({"type": "quote" if "highlight" in c or "callout" in c else "p", "text": t})
            return
        # mixed: leading text of container then children
        for k in e.children:
            if isinstance(k, Tag): walk(k)
            elif isinstance(k, NavigableString) and len(str(k).strip()) > 25: add({"type": "p", "text": re.sub(r"\s+", " ", str(k)).strip()})
h1s = src.find_all("h1")
title_h1 = next(h for h in h1s if not h.get_text(strip=True).startswith("מגזין עיצוב"))
started = False
if MODE == "lines":
    txt = [re.sub(r"\s+", " ", l).strip() for l in src.get_text("\n").split("\n")]
    txt = txt[txt.index(inline(title_h1)) + 1:] if inline(title_h1) in txt else txt
    for l in txt:
        if len(l) > 1 and l != "Button" and "כל הזכויות שמורות" not in l and "WebWeCan" not in l and "הקמת אתרים" not in l and l != "♥":
            blocks.append({"type": "p", "text": l})
else:
    walk(src.body)
for i, b in enumerate(blocks):
    if b.get("text") == "למאמר הקודם": blocks = blocks[:i]; break
# cut the "recent posts" widget: first img directly followed by an h3 that is only a link
for i in range(len(blocks) - 1):
    n1 = blocks[i + 1]
    if blocks[i]["type"] == "img" and n1["type"] == "h3" and re.fullmatch(r"\[[^\]]+\]\([^)]+\)", n1["text"]): blocks = blocks[:i]; break
blocks = [b for b in blocks if not (b["type"] == "p" and (b["text"].startswith("[למאמר הקודם]") or "כל הזכויות שמורות" in b["text"] or "webwecan" in b["text"]))]
json.dump({"h1": inline(title_h1), "metaTitle": meta(property="og:title"), "description": meta(name="description"),
           "canonical": canonical, "published": ld.get("datePublished"), "modified": ld.get("dateModified"),
           "ogImage": meta(property="og:image"), "blocks": blocks}, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
from collections import Counter
print(sys.argv[1].split("/")[-1], len(blocks), dict(Counter(b["type"] for b in blocks)))
