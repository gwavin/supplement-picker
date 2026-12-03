#!/usr/bin/env python3
"""Fetch the 'Clinical Nutritional Products' list (category 5) from the HSE PCRS
Reimbursable Items portal (https://www.sspcrs.ie/druglist/pub).

It does exactly what the portal's own Search + Download buttons do: loads the
search page (cookie + CSRF token), submits category=5, then requests the
portal's own .json and .csv endpoints once each. Standard library only.

Outputs (in data/ next to this script): raw_category5.json, raw_category5.csv,
extract_meta.json. Writes nothing if the data is unchanged or fails validation (>300 rows,
required fields present, unique codes). Then run build_picker.py.
"""
import json, re, sys, time, datetime, urllib.request, urllib.parse, http.cookiejar
from pathlib import Path

BASE = "https://www.sspcrs.ie/druglist"
CATEGORY = 5          # "Clinical Nutritional Products" in the portal's category list
UA = "Mozilla/5.0 (supplement-picker extraction script; low-volume, 4 requests)"
OUT = Path(__file__).resolve().parent / "data"
MIN_ROWS = 300        # refuse to publish anything smaller (a broken/empty response)
REQUIRED = {"code": str, "drugName": str, "reimbursementPrice": (int, float), "pkSize": (int, float),
            "name": str, "codingInstruction": (str, type(None)), "inn": (str, type(None)),
            "strengthMeasure": (str, type(None)), "dental": str, "referencePriced": str}

jar = http.cookiejar.CookieJar()
op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
op.addheaders = [("User-Agent", UA)]

def get(url, headers=None, data=None):
    for attempt in (1, 2, 3):
        try:
            req = urllib.request.Request(url, data=data, headers=headers or {})
            with op.open(req, timeout=60) as r:
                return r.read(), r.geturl(), r.headers
        except Exception as e:           # network blip / 5xx: wait and retry politely
            print("request failed (%s), attempt %d/3" % (e, attempt), file=sys.stderr)
            if attempt == 3: raise
            time.sleep(10 * attempt)

def validate(products):
    """Raise SystemExit unless the data looks like the real list (schema + size)."""
    if not isinstance(products, list) or len(products) <= MIN_ROWS:
        sys.exit("Only %s rows (need > %d) - refusing to update" % (len(products) if isinstance(products, list) else "?", MIN_ROWS))
    codes = set()
    for p in products:
        for k, t in REQUIRED.items():
            if k not in p or not isinstance(p[k], t) or isinstance(p[k], bool):
                sys.exit("Schema check failed on %r: field %r" % (p.get("code"), k))
        if not p["code"].strip() or p["code"] in codes or p["reimbursementPrice"] < 0:
            sys.exit("Bad or duplicate code/price: %r" % p.get("code"))
        codes.add(p["code"])

def main():
    page, _, _ = get(BASE + "/pub")
    html = page.decode("utf-8", "replace")
    m = re.search(r'name="_csrf" value="([^"]+)"', html)
    if not m:
        sys.exit("No CSRF token found on search page - portal layout changed?")
    cats = dict(re.findall(r'<option value="(\d+)">([^<]+)</option>', html))
    if "Nutritional" not in cats.get(str(CATEGORY), ""):
        sys.exit("Category %s is now %r - check the portal's category list" % (CATEGORY, cats.get(str(CATEGORY))))
    time.sleep(1)
    body = urllib.parse.urlencode({"_csrf": m.group(1), "category": CATEGORY, "code": "",
                                   "priceOperator": "", "price": "", "drugName": "",
                                   "inn": "", "search": "Search"}).encode()
    results, final_url, _ = get(BASE + "/search", data=body)   # redirects to /search/category/5
    results_html = results.decode("utf-8", "replace")
    lu = re.search(r"Last updated:\s*([^<\n]+)", results_html)
    time.sleep(1)
    xhr = {"X-Requested-With": "XMLHttpRequest"}
    j, _, _ = get(final_url + ".json", xhr)
    time.sleep(1)
    c, _, _ = get(final_url + ".csv", dict(xhr, Accept="text/csv"))
    products = json.loads(j)["products"]
    validate(products)
    if len(c.decode("utf-8-sig").strip().splitlines()) - 1 != len(products):
        sys.exit("CSV and JSON row counts disagree - refusing to update")
    OUT.mkdir(exist_ok=True)
    old = OUT / "raw_category5.json"
    if old.exists() and old.read_bytes() == j:
        print("Portal data unchanged (%d items, portal last updated %s) - nothing to do" %
              (len(products), lu.group(1).strip() if lu else "?"))
        return
    (OUT / "raw_category5.json").write_bytes(j)
    (OUT / "raw_category5.csv").write_bytes(c)
    meta = {"source_url": "https://www.sspcrs.ie/druglist/pub",
            "data_url": final_url + ".json",
            "category": cats[str(CATEGORY)],
            "portal_last_updated": lu.group(1).strip() if lu else None,
            "extracted_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "item_count": len(products)}
    (OUT / "extract_meta.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2))

if __name__ == "__main__":
    main()
