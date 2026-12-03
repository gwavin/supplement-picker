#!/usr/bin/env python3
"""Build index.html (the picker) from data/raw_category5.json + data/extract_meta.json
(produced by extract_pcrs.py) and template.html. Standard library only."""
import json, re
from pathlib import Path
D = Path(__file__).resolve().parent
DATA = D / "data"

# Display groups, in the order they appear in the picker.
GROUPS = ["Oral nutritional supplements (adult)", "Paediatric oral supplements & feeds",
          "Tube feeds (adult)", "Paediatric tube feeds", "Thickening agents",
          "Modular & other clinical nutritional products", "Ketogenic products",
          "Milk substitutes & infant formulas", "Inborn errors of metabolism",
          "Low-protein foods", "No category given by portal"]

# Portal category strings are free text with spelling/spacing variants; tidy them for display.
# (The untouched portal string is kept in each item as "portalCategory".)
TYPOS = [(r"\bINBORNS\b", "INBORN"), (r"\bCLINICIAL\b", "CLINICAL"), (r"\bALERGY\b", "ALLERGY"),
         (r"\bELECTROLITE\b", "ELECTROLYTE"), (r"\bFLAVOURINGS\b", "FLAVOURING"),
         (r"SEMI[- ]+(ELEMENTAL|SOLID)", r"SEMI \1"), (r"\bNUTRITIONAL SUPPLEMENTS\b", "NUTRITIONAL SUPPLEMENT"),
         (r"\bNUTRITIONAL PRODUCT\b", "NUTRITIONAL PRODUCTS"), (r"^CLINICAL NUTRITIONAL SUPPLEMENT", "ORAL NUTRITIONAL SUPPLEMENT"),
         (r"\bBISCUITS\b(?!/)", "BISCUITS/CRACKERS/WAFERS"), (r"\b1K CAL/ML\b", "1 KCAL/ML"),
         (r"FLAVOURING\s*[.,]?\s*SUPPLEMENT\s*[.,-]\s*AMINO", "FLAVOURING, SUPPLEMENT, AMINO"),
         (r"METABOLISM\s*,\s*FLAVOURING", "METABOLISM - FLAVOURING")]
ACRONYMS = {"ONS", "PKU", "MSUD", "HCU", "TYR", "GA", "IVA", "MNA/PA", "MCT", "IBD"}
LOWER = {"of", "and"}

def clean_cat(raw):
    if not raw: return ""
    s = re.sub(r"\s+", " ", raw).strip().upper()
    s = re.sub(r"\s*,\s*", ", ", s)
    s = re.sub(r"\s*(?<![A-Z])-\s*|\s+-\s*|\s*-\s+", " - ", s)      # hyphen used as separator
    for a, b in TYPOS: s = re.sub(a, b, s)
    s = re.sub(r"\s+", " ", s).strip()
    s = s.replace("KCAL/ML.", "kcal/mL").replace("(MINIMUM", "(minimum")
    def word(w):
        if w in ACRONYMS or w.startswith(("kcal", "(minimum")) or re.match(r"^[\d.]+$", w): return w
        if w.lower() in LOWER: return w.lower()
        return "/".join(p.capitalize() for p in w.split("/"))
    return " ".join(word(w) for w in s.split(" "))

def group_of(inn):
    s = re.sub(r"\s+", " ", inn or "").strip().upper()
    if not s: return GROUPS[-1]
    if s.startswith("INBORN") : return "Inborn errors of metabolism"
    if "THICKENING" in s: return "Thickening agents"
    if "KETO" in s: return "Ketogenic products"
    if s.startswith(("BISCUIT", "BREAD", "PASTA", "DESSERT")): return "Low-protein foods"
    if s.startswith("MILK SUBSTITUTE"): return "Milk substitutes & infant formulas"
    if s.startswith("PAEDIATRIC TUBE FEED"): return "Paediatric tube feeds"
    if s.startswith("PAEDIATRIC"): return "Paediatric oral supplements & feeds"
    if "TUBE FEED" in s: return "Tube feeds (adult)"
    if s.startswith(("ORAL NUTRITIONAL SUPPLEMENT", "CLINICAL NUTRITIONAL SUPPLEMENT")): return "Oral nutritional supplements (adult)"
    if s.startswith("CLINICAL NUTRITIONAL PRODUCT"): return "Modular & other clinical nutritional products"
    raise SystemExit("Unmapped portal category: %r - update group_of()" % inn)

def unit_of(ci):
    m = re.search(r"number of (.+?) dispensed", ci or "")
    return m.group(1) if m else ""

def main():
    raw = json.loads((DATA / "raw_category5.json").read_text(encoding="utf-8"))["products"]
    meta = json.loads((DATA / "extract_meta.json").read_text())
    items = []
    for p in raw:
        grp = group_of(p["inn"])
        items.append({"code": p["code"], "name": re.sub(r"\s+", " ", p["drugName"]).strip(),
                      "price": p["reimbursementPrice"], "pack": p["pkSize"], "unit": unit_of(p["codingInstruction"]),
                      "strength": p["strengthMeasure"] or "", "group": grp, "sub": clean_cat(p["inn"]),
                      "portalCategory": (p["inn"] or "").strip(), "instruction": p["codingInstruction"] or ""})
    items.sort(key=lambda i: (GROUPS.index(i["group"]), i["sub"], i["name"].lower(), i["code"]))
    data = {"meta": meta, "groups": GROUPS, "items": items}
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/").replace("<!--", "<\\!--")
    tpl = (D / "template.html").read_text(encoding="utf-8")
    (D / "index.html").write_text(tpl.replace("/*__DATA__*/", blob), encoding="utf-8")
    from collections import Counter
    c = Counter(i["group"] for i in items)
    print(len(items), "items")
    for g in GROUPS: print("%4d  %s" % (c[g], g))
    print(len({i["sub"] for i in items}), "cleaned sub-categories (from",
          len({i["portalCategory"] for i in items}), "raw strings)")

if __name__ == "__main__":
    main()
