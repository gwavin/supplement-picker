# Supplement picker

A single-page tool that helps dietitians pick nutritional supplements from the HSE PCRS
"Clinical Nutritional Products" reimbursable list, build a list with quantities, and copy it
(tab-separated: Code, Product, Pack, Qty) or download it as CSV.

**Use it:** https://gwavin.github.io/supplement-picker/ - or use "Download offline copy" on that page
to get one self-contained HTML file that works from disk with no internet.

## Where the data comes from

The list is read from the HSE PCRS "Reimbursable Items" portal (https://www.sspcrs.ie/druglist/pub),
category *Clinical Nutritional Products*, using the same JSON/CSV endpoints the portal's own search and
download buttons use. A GitHub Action runs every Monday at 06:00 UTC (and on demand), fetches the list
politely (4 requests), and rebuilds `index.html` only if the data changed. It refuses to publish
anything that fails validation (more than 300 rows, required fields present, unique codes); in that case
the job fails and the previous page stays live. The "extracted" date shown on the page is when the data
last changed, not when it was last checked.

The portal provides no manufacturer or flavour fields. Its category is a free-text field with spelling
variants; the picker tidies these for display and groups them into broader categories (the original text
is kept in the data).

## Important

- This is an **internal clinical convenience tool**, not an official HSE or PCRS product, and is **not affiliated with the HSE or PCRS**.
- **Always check codes, availability and prices against the live PCRS portal** before ordering.
- The PCRS portal states its information may not be used for any commercial purpose without PCRS's written consent. Do not use this commercially.
- No patient information is entered, sent or stored anywhere. The selected list is kept only in your browser's local storage.

## Files

| File | Purpose |
|---|---|
| `index.html` | The generated picker (self-contained, no network calls) |
| `data/raw_category5.json`, `.csv`, `extract_meta.json` | Raw portal data and extraction metadata |
| `extract_pcrs.py` | Fetches + validates data from the portal (standard-library Python) |
| `build_picker.py`, `template.html` | Build `index.html` from the data |
| `.github/workflows/refresh.yml` | Weekly refresh |

Refresh locally: `python3 extract_pcrs.py && python3 build_picker.py`

## Licence

MIT (code). The data belongs to the HSE/PCRS; see the note above.
