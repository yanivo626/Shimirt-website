"""Builds data/page-triage.csv: a proposed decision for every page of the old site.

The decisions come from what we know without traffic data: URL, page type and Google's index
(titles, duplicates). Where a decision depends on traffic (Search Console) or on page text, the row says so
in `needs`, and `confidence` is "low". Re-run after the crawl and the Search Console export to tighten it.

    python3 scripts/build_page_triage.py
"""
import csv
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
rows = list(csv.DictReader((ROOT / "data/url-inventory.csv").open(encoding="utf-8-sig")))

# found in Google's index, not in the sitemap
extra = [
    ("/lp1", "landing", "דף נחיתה: פגישת ייעוץ ממוקדת"),
    ("/contractor-apartment-design", "landing", "דף נחיתה: שדרוג דירת קבלן"),
    ("/home-design", "landing", "דף נחיתה: הום סטיילינג, יש בו שאלות נפוצות"),
]
duda_copies = {
    "/my-postc7d3d541": "/איך-להפוך-חלל-סטנדרטי-לבית-חלומות",
    "/my-posteb8611b1": "/עיצוב-פנים-סינרגי",
    "/my-post1d3c0cff": "/סגנונות-עיצוב-פנים",
    "/my-postbff8312b": "/חומרים-טבעיים-לעיצוב-פנים",
    "/my-post1be5899b": "/עיצוב-חדרי-רחצה-יוקרתיים",
    "/my-post4a7dc8a4": "/מעצבת-פנים-במרכז",
    "/my-post655fe384": "/איך-עיצוב-סינרגי-משפיע-על-האווירה-בבית",
    "/my-postc194bc4a": "/renovation-interior-design-budget-planning",
}

SERVICE_KEEP = {  # the seven canonical service pages
    "/עיצוב-פנים-דירת-קבלן": "contractor", "/עיצוב-בתים-פרטיים": "renovation", "/תכנון-ושדרוג-מטבחים": "kitchens",
    "/עיצוב-חדרי-רחצה": "bathrooms", "/הום-סטיילינג": "styling", "/יעוץ-ממוקד": "consulting",
    "/עיצוב-משרדים-וחללי-מסחר": "commercial",
}
SERVICE_MERGE = {
    "/יעוץ-מקיף-דירת-קבלן": "/עיצוב-פנים-דירת-קבלן", "/שינויי-דיירים": "/עיצוב-פנים-דירת-קבלן",
    "/יעוץ-עיצוב-לבית-פרטי": "/עיצוב-בתים-פרטיים", "/עיצוב-מטבחים": "/תכנון-ושדרוג-מטבחים",
    "/פגישת-יעוץ-בזום": "/יעוץ-ממוקד", "/יעוץ-מקיף-style": "/יעוץ-ממוקד",
    "/חבילת-ייעוץ-לעיצוב-הבית-מותאם-מחשב": "/יעוץ-ממוקד", "/עיצוב-חללים-מסחריים": "/עיצוב-משרדים-וחללי-מסחר",
}
RANKED = {  # per the SEO report: do not change
    "/עיצוב-פנים-דירת-קבלן": "מקום 1 בגוגל (עיצוב דירת קבלן)",
    "/עיצוב-סלון-מודרני-יוקרתי": "מקום 2 בגוגל (עיצוב סלון מודרני)",
    "/interior-design-pricing-guide": "מקום 4 בגוגל (מעצבת פנים מחיר)",
    "/איך-להפוך-חלל-סטנדרטי-לבית-חלומות": "אולי מקום 5 (עיצוב פנים דירת קבלן), לאמת",
    "/עיצוב-דירה-אורבנית--מודיעין": "מקום 19 (מעצבת פנים מודיעין), ההזדמנות הגדולה",
}
# articles about the same topic as another article: candidates to merge, only with traffic data
OVERLAP = {
    "/post/luxury-apartment-design": "/איך-להפוך-את-הבית-לדירת-יוקרה",
    "/luxury-apartment-design-center-israel": "/איך-להפוך-את-הבית-לדירת-יוקרה",
    "/post/smart-home-renovation-tips": "/post/smart-home-design",
    "/post/standard-apartment-to-dream-home-design": "/איך-להפוך-חלל-סטנדרטי-לבית-חלומות",
    "/איך-להפוך-דירת-קבלן-לדירה-יחודית": "/איך-להפוך-חלל-סטנדרטי-לבית-חלומות",
    "/היתרונות-המרכזיים-בעיצוב-פנים": "/why-hire-interior-designer",
    "/interior-design-project-management": "/ליווי-ניהול-פרוייקטים-בעיצוב-פנים",
    "/עיצוב-פנים-מודרני": "/עיצוב-סלון-מודרני-יוקרתי",
    "/עיצוב-חללי-מסחר": "/עיצוב-משרדים-וחללי-מסחר",
    "/טיפים-של-מעצבת-פנים": "/תכנון-תאורה-לבית-המדריך-המלא",
}
PRIVACY = {"/משפחת-פלג", "/עיצוב-דירת-יוקרה-משפחת-בן-שבת"}  # family names in the URL
OUTSIDE_LIST_PROJECTS = {"/יהלום-תאורה", "/משרד-נוסטלגי-במודיעין", "/עיצוב-בר-קפה-במודיעין", "/וריסה-ובניה-מחדש-בשיפוץ-במודיעין"}

out = []


def add(path, kind, decision, reason, needs="", conf="high", target=""):
    out.append({"path": path, "type": kind, "decision": decision, "target": target, "reason": reason, "needs": needs, "confidence": conf})


for r in rows:
    p, t = r["path"], r["type"]
    rank = RANKED.get(p)
    if p == "/":
        add(p, "home", "מעבירים", "דף הבית: נבנה מחדש, אותה כתובת")
    elif p == "/blog":
        add(p, "blog-index", "הפניה", "כפילות של עמוד המאמרים", target="/מאמרים")
    elif p == "/copy-of-בית":
        add(p, "junk", "הפניה", "עותק של דף הבית שנשאר באינדקס של גוגל", target="/")
    elif p in SERVICE_KEEP:
        add(p, t, "מעבירים (עמוד שירות)", rank or "אחד משבעת עמודי השירות המאוחדים", "תוכן העמוד הקיים, ושאלות נפוצות", "high" if rank else "medium")
    elif p in SERVICE_MERGE:
        add(p, t, "מאחדים והפניה", "שירות או ייעוץ שמתחרה בעמוד שירות אחר", "נתוני Search Console: איזה עמוד חזק יותר", "medium", SERVICE_MERGE[p])
    elif t == "service":
        if p in ("/סטיילינג-לחדר-שינה", "/סטיילינג-והלבשה-לדירת-קבלן"):
            add(p, t, "להחליט", "אולי עמוד פרויקט ולא שירות, ובאפיון הוא מאוחד להלבשת הבית", "הטקסט של העמוד", "low")
        elif p in ("/עיצוב-סינרגי", "/מפת-עיצוב-סינרגי"):
            add(p, t, "מעבירים", "הבידול של שמרית: עמוד העוגן של עיצוב סינרגי" if p == "/עיצוב-סינרגי" else "תומך בעמוד העוגן של עיצוב סינרגי", "", "high" if p == "/עיצוב-סינרגי" else "medium")
        elif p in ("/עיצוב-סינרגי-תל-אביב", "/עיצוב-פנים-סינרגי-בתל-אביב"):
            add(p, t, "להחליט", "כמעט אותו עמוד: שני עמודים לאותה מילת מפתח, צריך להשאיר אחד", "נתוני Search Console, והטקסט של שני העמודים", "low", "/עיצוב-סינרגי-תל-אביב")
        elif p in ("/עיצוב-פנים-בית-פרטי", "/עיצוב-פנים-במודיעין", "/מעצבת-פנים-במרכז"):
            add(p, t, "מעבירים", "עמוד עיר/ריכוז פרויקטים עם ערך SEO מקומי" if p != "/עיצוב-פנים-בית-פרטי" else "משמש בפועל כעמוד ריכוז הפרויקטים", "", "high")
        else:
            add(p, t, "מעבירים", "עמוד שירות או תוכן קיים", "הטקסט של העמוד", "medium")
    elif t == "service-local" and p in ("/עיצוב-סינרגי-תל-אביב", "/עיצוב-פנים-סינרגי-בתל-אביב"):
        add(p, t, "להחליט", "כמעט אותו עמוד: שני עמודים לאותה מילת מפתח, צריך להשאיר אחד", "נתוני Search Console, והטקסט של שני העמודים", "low", "/עיצוב-סינרגי-תל-אביב")
    elif t == "service-local":
        add(p, t, "מעבירים", rank or "עמוד אזורי עם ערך SEO מקומי: מודיעין או המרכז", "הטקסט של העמוד", "high")
    elif t == "service-hub":
        add(p, t, "מעבירים", "עמוד ריכוז השירותים")
    elif t in ("about", "about-variant"):
        if t == "about":
            add(p, t, "מעבירים", "עמוד האודות")
        else:
            add(p, t, "להחליט", "וריאציה של 'שמרית אוחיון' שמתחרה בעמוד האודות", "נתוני Search Console: האם מקבלת תנועה", "low", "/שמרית-אוחיון")
    elif t == "project":
        if p in PRIVACY:
            add(p, t, "מעבירים (בכפוף לאישור)", "שם משפחה בכתובת. באפיון נקבע: בלי שמות משפחה בלי אישור לקוח", "אישור הלקוחות, ואולי כתובת חלופית עם הפניה", "low")
        elif p == "/בית-פרטי-בראשון-לציון":
            add(p, t, "בדיקה", "הכתובת אומרת בית פרטי בראשון לציון, אבל בגוגל הכותרת היא 'דופלקס בפתח תקווה'", "הטקסט והתמונות של העמוד", "low")
        elif p in OUTSIDE_LIST_PROJECTS:
            add(p, t, "מעבירים", "פרויקט שלא מופיע בעמוד הפרויקטים, ועדיין אין לו עמוד באתר החדש", "הטקסט והתמונות", "medium")
        else:
            add(p, t, "מעבירים", rank or "פרויקט", "תמונות איכותיות ואישור לפרסום", "high" if rank else "medium")
    elif t == "article":
        if p in duda_copies:
            continue
        if p in OVERLAP:
            add(p, t, "בדיקה: אולי לאחד", "נושא קרוב מאוד למאמר אחר", "נתוני Search Console: איזה מהשניים מדורג", "low", OVERLAP[p])
        elif p.startswith("/my-post"):
            add(p, t, "מעבירים", "מאמר אמיתי בכתובת אוטומטית של Duda. הכתובת נשמרת כדי לא לאבד קידום", "הטקסט", "medium")
        else:
            add(p, t, "מעבירים", rank or "מאמר עם תוכן מקורי", "הטקסט המלא, מילה במילה", "high" if rank else "medium")
    elif t == "blog-index":
        add(p, t, "מעבירים", "עמוד המאמרים")
    elif t in ("testimonials", "press", "faq", "contact", "legal"):
        add(p, t, "מעבירים", "עמוד חשוב לאמון ולפנייה" if t != "legal" else "נדרש בחוק: נכתב מחדש")
    elif t == "landing":
        add(p, t, "בדיקה", "דף נחיתה לקמפיין. כנראה חסום לגוגל", "האם קמפיין פעיל שולח אליו", "low")
    elif t == "utility":
        add(p, t, "מעבירים", "עמוד תודה: מודד המרות, חסום לגוגל")
    else:
        add(p, t, "להחליט", "סוג לא מסווג", conf="low")

for p, k, note in extra:
    add(p, k, "בדיקה", note + ". לא במפת האתר אבל נמצא באינדקס של גוגל", "האם קמפיין פעיל שולח אליו", "low")
for p, to in duda_copies.items():
    add(p, "duplicate", "הפניה", "עותק אוטומטי של Duda שמתחרה במאמר המקורי", target=to)

order = {"מעבירים": 0, "מעבירים (עמוד שירות)": 0, "מעבירים (בכפוף לאישור)": 1, "מאחדים והפניה": 2, "הפניה": 3, "בדיקה: אולי לאחד": 4, "בדיקה": 5, "להחליט": 6}
out.sort(key=lambda r: (order.get(r["decision"], 9), r["type"], r["path"]))

dest = ROOT / "data/page-triage.csv"
with dest.open("w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["path", "type", "decision", "target", "reason", "needs", "confidence"])
    w.writeheader()
    w.writerows(out)

c = Counter(r["decision"] for r in out)
print(len(out), "rows")
for k, v in c.most_common():
    print(f"  {k}: {v}")
low = sum(1 for r in out if r["confidence"] == "low")
print("low confidence:", low)
