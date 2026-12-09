"""Adds GSC clicks/impressions/position to data/page-triage.csv and lists GSC pages missing from it.
Usage: python3 -I scripts/add_gsc_to_triage.py data/gsc/performance-2026-12-09.xlsx"""
import sys, csv, urllib.parse, openpyxl
wb = openpyxl.load_workbook(sys.argv[1], data_only=True)
g = {}
for r in list(wb["דפים"].iter_rows(values_only=True))[1:]:
    p = urllib.parse.unquote(r[0]).replace("https://www.shimrit-design.co.il", "") or "/"
    g[p] = (int(r[1]), int(r[2]), round(r[4], 1))
f = "data/page-triage.csv"
rows = list(csv.DictReader(open(f, encoding="utf-8-sig")))
cols = [c for c in rows[0] if c not in ("gsc_clicks", "gsc_impressions", "gsc_position")]
known = {r["path"] for r in rows}
for r in rows:
    c, i, p = g.get(r["path"], (0, 0, ""))
    r["gsc_clicks"], r["gsc_impressions"], r["gsc_position"] = c, i, p
for p, (c, i, pos) in g.items():
    if p not in known:
        rows.append({"path": p, "type": "לא באתר-מפה", "decision": "בדיקה (נמצא ב-GSC, לא במפת האתר)",
                     "target": "", "reason": "מופיע בגוגל אך לא ב-sitemap", "needs": "להחליט: הפניה או שחזור",
                     "confidence": "נמוכה", "gsc_clicks": c, "gsc_impressions": i, "gsc_position": pos})
rows.sort(key=lambda r: -int(r["gsc_clicks"]))
with open(f, "w", encoding="utf-8-sig", newline="") as o:
    w = csv.DictWriter(o, fieldnames=cols + ["gsc_clicks", "gsc_impressions", "gsc_position"])
    w.writeheader(); w.writerows(rows)
print(len(rows), "rows")
