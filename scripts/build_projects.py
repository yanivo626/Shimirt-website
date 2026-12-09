"""Builds shimrit-design/src/content/old-projects.json (+ public/images/old-projects) from fetched old project pages.
Usage: python3 -I scripts/build_projects.py <html_dir> <repo>"""
import sys, os, re, json, csv, hashlib, urllib.parse, urllib.request
from bs4 import BeautifulSoup
from PIL import Image
hd, repo = sys.argv[1], sys.argv[2]
rows = [r for r in csv.DictReader(open("data/page-triage.csv", encoding="utf-8-sig")) if r["type"] == "project"]
SLUGS = ["tel-aviv-rooftop-babli","petah-tikva-duplex-roof","modiin-duplex-darzi","modiin-modern-5rooms","modiin-urban-apartment","mevaseret-garden-triplex","yehud-contractor-makeover","petah-tikva-sale-staging","rishon-luxury-5rooms","modiin-nostalgic-office","rehovot-contractor-classic-modern","modiin-classic-penthouse","modiin-eclectic-semi-detached","rishon-private-house","modiin-warm-apartment","modiin-contractor-upgrade","yahalom-lighting-showroom","modiin-coffee-bar","center-berkovitz-house","modiin-luxury-penthouse-4kids","rehovot-contractor-levi","center-luxury-ben-shabat"]
def kind(t):
    if re.search(r"משרד|אולם|בר קפה|תצוגה", t): return "commercial", "חלל מסחרי"
    if re.search(r"בית פרטי|טריפלקס|דו משפחתי|דו-משפחתי", t): return "houses", "בית פרטי"
    return "apartments", "דירה"
out = []
for n, r in enumerate(rows):
    s = BeautifulSoup(open(os.path.join(hd, f"p{n+1}.html"), encoding="utf-8").read(), "html.parser")
    for t in s(["script", "style", "noscript", "nav", "footer", "form", "button"]): t.decompose()
    h1 = s.find("h1"); title = re.sub(r"^[▉\s]*(פרוייקט\s+)?", "", h1.get_text(" ", strip=True)).strip()
    desc = (s.find("meta", attrs={"name": "description"}) or {}).get("content", "")
    paras = []
    for p in h1.find_all_next("p"):
        t = re.sub(r"\s+", " ", p.get_text(" ", strip=True))
        if len(t) < 3 or "כל הזכויות שמורות" in t or "WebWeCan" in t: continue
        if t not in paras: paras.append(t)
    imgs, seen = [], set()
    slug = SLUGS[n]
    d = os.path.join(repo, "public", "images", "old-projects", slug); os.makedirs(d, exist_ok=True)
    for im in h1.find_all_next("img"):
        u = im.get("data-src") or im.get("src") or ""
        if "cdn-website" not in u or "c3ece780" in u or u in seen: continue
        seen.add(u)
        fp = os.path.join(d, f"{len(imgs)+1:02d}{os.path.splitext(urllib.parse.urlparse(u).path)[1].lower() or '.jpg'}")
        try:
            if not os.path.exists(fp):
                data = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read(); open(fp, "wb").write(data)
            w, h = Image.open(fp).size
        except Exception as e:
            print("  skip", u[-40:], e); continue
        imgs.append({"src": "/" + os.path.relpath(fp, os.path.join(repo, "public")), "alt": im.get("alt") or title, "width": w, "height": h})
    ty, label = kind(title + " " + r["path"])
    out.append({"slug": slug, "path": r["path"], "title": title, "seoTitle": re.sub(r"\s*\|\s*שמרית אוחיון\s*$", "", s.title.string or ""),
                "summary": desc, "story": paras, "spaceLabel": label, "type": ty, "visual": "photo",
                "cover": imgs[0] if imgs else {"src": None, "alt": title}, "gallery": imgs[1:], "published": True})
    print(slug, len(paras), "paras", len(imgs), "imgs")
json.dump(out, open(os.path.join(repo, "src/content/old-projects.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
