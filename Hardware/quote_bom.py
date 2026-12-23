"""Build the 3-prototype LCSC quote from BOM.csv using live LCSC pricing.

Usage: python quote_bom.py
Writes LCSC-quote.csv (every bought line, MOQ-rounded) and LCSC-order.csv (upload list).
Stock comes from the LCSC detail API; JLCPCB's SMT parts API is the fallback when LCSC
reports 0 for basic parts. Out-of-stock lines with a verified drop-in in ALTERNATES are
quoted under the drop-in; the rest go to the Digikey pending list.
"""
import csv
import json
import math
import tempfile
import time
import urllib.request
from pathlib import Path

BOARDS = 3
root = Path(__file__).resolve().parent
cache_path = Path(tempfile.gettempdir()) / "lcsc_detail_cache.json"
cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
# out-of-stock LCSC number -> verified in-stock drop-in (same value/voltage/footprint)
ALTERNATES = {
    "C1881587": "C42400405",  # EEE-FT1C221AL  -> Ymin V3MC0581C221MVTM  220uF 16V D6.3x5.8
    "C464981": "C380302",     # GRM155C80J475MEAAD -> CCTC TCC0402X5R475M6R3AT 4.7uF 6.3V 0402
}


def _get(url, payload=None):
    headers = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode()
    return json.loads(urllib.request.urlopen(urllib.request.Request(url, data=data, headers=headers), timeout=30).read())


def detail(code):
    if code in cache:
        return cache[code]
    r = _get(f"https://wmsc.lcsc.com/ftps/wm/product/detail?productCode={code}").get("result") or {}
    d = {k: r.get(k) for k in ("productModel", "productNameEn", "stockNumber", "minBuyNumber", "split", "productPriceList")}
    if not d["stockNumber"]:  # LCSC detail reports 0 for some basic parts; ask JLCPCB
        j = _get("https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList",
                 {"currentPage": 1, "pageSize": 5, "keyword": code, "componentLibraryType": "", "searchSource": "search"})
        for x in (j.get("data") or {}).get("componentPageInfo", {}).get("list", []):
            if x.get("componentCode") == code:
                d["stockNumber"] = x.get("stockCount") or 0
    cache[code] = d
    cache_path.write_text(json.dumps(cache))
    time.sleep(0.3)
    return d


def unit_price(pl, qty):
    return float(next((p["usdPrice"] for p in reversed(pl) if qty >= p["ladder"]), pl[0]["usdPrice"]))


bom = [r for r in csv.DictReader(open(root / "BOM.csv", encoding="utf-8"))
       if r["DNP"] == "No" and r["Exclude From BOM"] == "No"]
rows, order, pending, subtotal = [], [], [], 0.0
for r in bom:
    need = int(r["BOM Qty (1 board)"]) * BOARDS
    sku, note = r["LCSC Part Number"], ""
    if not sku:
        pending.append((r["References"], r["MPN"], need, "", r["Digikey Link"], 0.0))
        continue
    d = detail(sku)
    if d["stockNumber"] < need and sku in ALTERNATES:
        a = detail(ALTERNATES[sku])
        rows.append([r["References"], r["MPN"], sku, need, d["stockNumber"], d["minBuyNumber"], d["split"], 0,
                     unit_price(d["productPriceList"], need), "", "OOS at LCSC -> drop-in quoted",
                     f"https://www.lcsc.com/product-detail/{sku}.html"])
        d, note, sku = a, f"drop-in for {r['MPN']}", ALTERNATES[sku]
    moq, mult = d["minBuyNumber"] or 1, d["split"] or 1
    qty = max(moq, math.ceil(need / mult) * mult)
    up = unit_price(d["productPriceList"], qty)
    in_stock = d["stockNumber"] >= qty
    total = qty * up if in_stock else 0.0
    status = "OK" if in_stock else ("Out of stock" if d["stockNumber"] == 0 else f"Short ({d['stockNumber']} in stock)")
    if in_stock:
        rows.append([r["References"], r["MPN"], sku, need, d["stockNumber"], moq, mult, qty,
                     up, f"{total:.2f}", f"{status} ({note})" if note else status,
                     f"https://www.lcsc.com/product-detail/{sku}.html"])
        subtotal += total
        order.append((sku, qty))
    else:
        pending.append((r["References"], r["MPN"], need, sku, r["Digikey Link"], up))

with (root / "LCSC-quote.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["References", "MPN", "LCSC Part Number", "Need (3 boards)", "Stock", "MOQ", "Order Multiple",
                "Order Qty", "USD per piece", "USD line total", "Status", "Source"])
    for row in rows:
        w.writerow([row[0], row[1], row[2], row[3], row[4], row[5], row[6], row[7],
                    f"{row[8]:.4f}", row[9], row[10], row[11]])
    for ref, mpn, need, sku, link, up in pending:
        w.writerow([ref, mpn, sku, need, 0, "", "", 0, f"{up:.4f}" if up else "", "",
                    "Not orderable at LCSC - buy at Digikey (price not scraped)", link])

with (root / "LCSC-order.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["LCSC Part Number", "Quantity"])
    w.writerows(order)

print(f"quoted_lines={len(rows)} lcsc_order_lines={len(order)} lcsc_pieces={sum(q for _, q in order)}")
print(f"LCSC subtotal (3 boards, MOQ-rounded, excl. shipping): ${subtotal:.2f}")
print("PENDING (Digikey):")
for ref, mpn, need, sku, link, up in pending:
    print(f"  {ref:4} {mpn:28} x{need}  list ${up:.2f}/pc  {link}")
