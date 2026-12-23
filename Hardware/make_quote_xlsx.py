#!/usr/bin/env python3
"""Build FMCW-Radar-BOM-quote.xlsx: sheet '3 Boards', sheet '1 Board', sheet 'Summary'.

Sources: BOM.csv (refs/value/manufacturer/MPN/links/footprint/qty per board) and
LCSC-quote.csv (MOQ, order multiple, unit price, status, price source URL).
Quantities are recomputed for 1 and 3 boards: order_qty = max(MOQ, ceil(need/mult)*mult).
"""
import csv
import math
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HERE = os.path.dirname(os.path.abspath(__file__))
BOM = os.path.join(HERE, "BOM.csv")
QUOTE = os.path.join(HERE, "LCSC-quote.csv")
OUT = os.path.join(HERE, "FMCW-Radar-BOM-quote.xlsx")

HEAD = ["Refs", "Value", "Manufacturer", "MPN", "LCSC PN", "LCSC Link", "Digikey Link",
        "Qty / board", "Need (N boards)", "MOQ", "Order multiple", "Order qty",
        "Unit USD", "Line USD", "Status"]
WIDTHS = [30, 10, 20, 26, 12, 40, 40, 8, 10, 7, 10, 9, 10, 10, 46]
MONEY4 = '"$"#,##0.0000'
MONEY2 = '"$"#,##0.00'
HDR_FILL = PatternFill("solid", fgColor="1F3864")
HDR_FONT = Font(bold=True, color="FFFFFF", size=9)
TOT_FILL = PatternFill("solid", fgColor="D9E1F2")
THIN = Side(style="thin", color="BFBFBF")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def num(x, d=0):
    try:
        return float(x) if d else int(float(x))
    except Exception:
        return None


def load():
    bom = {}
    for r in csv.DictReader(open(BOM, encoding="utf-8")):
        k = frozenset(r["References"].split())
        bom[k] = r
    q = []
    for r in csv.DictReader(open(QUOTE, encoding="utf-8")):
        if r["Status"].upper().startswith("OOS"):
            continue                      # superseded by the drop-in row right below it
        k = frozenset(r["References"].split())
        b = bom.get(k, {})
        q.append(dict(r, _bom=b))
    return q


def line(r, boards):
    need3 = num(r["Need (3 boards)"]) or 0
    per_board = max(1, round(need3 / 3))
    need = per_board * boards
    moq = num(r["MOQ"]) or 1
    mult = num(r["Order Multiple"]) or 1
    stock = num(r["Stock"]) or 0
    unit = num(r["USD per piece"], 1) if r["USD per piece"].strip() else None
    ok = r["Status"].upper().startswith("OK")
    if ok:
        oq = max(moq, math.ceil(need / mult) * mult)
        total = oq * (unit or 0.0)
    else:                             # Digi-Key only (U1, U10, U12)
        oq, total = need, (unit or 0.0) * need
    b = r["_bom"]
    return {
        "refs": r["References"], "value": b.get("Value", ""), "mfr": b.get("Manufacturer", ""),
        "mpn": r["MPN"], "pn": r["LCSC Part Number"] or "", "lcsc": r["Source"] if ok else b.get("LCSC Link", ""),
        "digi": b.get("Digikey Link", ""), "per_board": per_board, "need": need, "moq": moq,
        "mult": mult, "oq": oq, "unit": unit, "total": total,
        "status": ("LCSC OK" if ok else "Digi-Key only (RFQ/qty-1)") +
                  ("" if ok or "Digikey" in r["Status"] or "Digikey" in r["Source"] else ""),
        "note": "", "ok": ok, "stock": stock,
        "dropin": ("drop-in" in r["Status"].lower() or "drop" in r["Status"].lower()),
    }


def write_sheet(ws, rows, boards):
    lbl = f"({boards} board)" if boards == 1 else f"({boards} boards)"
    head = [h.replace("(N boards)", lbl) for h in HEAD]
    ws.append(head)
    for i, w in enumerate(WIDTHS, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for c in ws[1]:
        c.fill = HDR_FILL; c.font = HDR_FONT
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    r0 = 2
    for r in rows:
        ws.append([r["refs"], r["value"], r["mfr"], r["mpn"], r["pn"], r["lcsc"], r["digi"],
                   r["per_board"], r["need"], r["moq"], r["mult"], r["oq"],
                   r["unit"], r["total"],
                   ("LCSC OK (drop-in)" if r["dropin"] else r["status"])])
        i = ws.max_row
        for col in (6, 7):
            c = ws.cell(row=i, column=col)
            if c.value:
                c.hyperlink = c.value
                c.value = "LCSC page" if col == 6 else "DigiKey page"
                c.font = Font(color="0563C1", underline="single", size=9)
        for col in (8, 9, 10, 11, 12):
            ws.cell(row=i, column=col).alignment = Alignment(horizontal="center")
        ws.cell(row=i, column=13).number_format = MONEY4
        ws.cell(row=i, column=14).number_format = MONEY2
        if not r["ok"]:
            for col in range(1, 16):
                ws.cell(row=i, column=col).fill = PatternFill("solid", fgColor="FFF2CC")
            ws.cell(row=i, column=15).value = "Digi-Key only (U1 RFQ, U10/U12 qty-1 price)"
    last = ws.max_row
    ws.auto_filter.ref = f"A1:O{last}"
    ws.freeze_panes = "B2"
    # totals block
    t = last + 2
    lcsc_ok = [r for r in rows if r["ok"]]
    digi = [r for r in rows if not r["ok"]]
    labels = [
        ("LCSC lines (MOQ applied)", sum(r["total"] for r in lcsc_ok)),
        ("Digi-Key-only parts (est.)", sum(r["total"] for r in digi)),
        ("Parts value actually on the boards", sum(r["per_board"] * boards * (r["unit"] or 0) for r in rows)),
    ]
    ws.cell(row=t, column=1, value=f"TOTALS — build of {boards} board(s)").font = Font(bold=True, size=10)
    for k, (lab, val) in enumerate(labels, 1):
        ws.cell(row=t + k, column=1, value=lab).font = Font(size=9)
        c = ws.cell(row=t + k, column=14, value=round(val, 2))
        c.number_format = MONEY2; c.font = Font(bold=True, size=9)
        if k <= 2:
            c.fill = TOT_FILL
    tot = sum(r["total"] for r in rows)
    ws.cell(row=t + 4, column=1, value="TOTAL parts (excl. shipping)").font = Font(bold=True, size=10)
    c = ws.cell(row=t + 4, column=14, value=round(tot, 2))
    c.number_format = MONEY2; c.font = Font(bold=True, size=10); c.fill = TOT_FILL
    ws.cell(row=t + 5, column=1, value="Cost per board").font = Font(size=9)
    c = ws.cell(row=t + 5, column=14, value=round(tot / boards, 2))
    c.number_format = MONEY2; c.font = Font(size=9)
    notes = [
        "Order qty = max(MOQ, ceil(Need / Order multiple) x Order multiple); unit prices are LCSC ladder prices scraped 19 Dec 2026.",
        "C33 and C58 were out of stock at the listed SKU; the quoted lines are verified LCSC drop-ins (C380302 for GRM155C80J475MEAAD, C42400405 for EEE-FT1C221AL).",
        "U1 (BGAP2S20AE6327XTSA1), U10 (SKY67183-396LF) and U12 (ADE-30+) are not orderable at LCSC — buy at Digi-Key; U1 has no public price (RFQ).",
        "Excludes shipping, JLCPCB fabrication and assembly; 'Parts value actually on the boards' ignores MOQ leftovers.",
    ]
    for k, n in enumerate(notes):
        ws.cell(row=t + 7 + k, column=1, value=n).font = Font(size=8, italic=True, color="595959")


def main():
    rows3 = [line(r, 3) for r in load()]
    rows1 = [line(r, 1) for r in load()]
    wb = Workbook()
    ws = wb.active
    ws.title = "3 Boards"
    write_sheet(ws, rows3, 3)
    write_sheet(wb.create_sheet("1 Board"), rows1, 1)

    s = wb.create_sheet("Summary")
    s.column_dimensions["A"].width = 40
    for col in "BCD":
        s.column_dimensions[col].width = 14
    s.append(["FMCW Radar — parts quote (LCSC + Digi-Key), no shipping", "", "", "", ""])
    s["A1"].font = Font(bold=True, size=12)
    s.append([])
    s.append(["Build", "LCSC", "Digi-Key", "Total", "Parts value in boards"])
    for c in s[3]:
        c.fill = HDR_FILL; c.font = HDR_FONT
    for rws, b, name in ((rows3, 3, "3 boards"), (rows1, 1, "1 board")):
        okl = sum(r["total"] for r in rws if r["ok"])
        dg = sum(r["total"] for r in rws if not r["ok"])
        val = sum(r["per_board"] * b * (r["unit"] or 0) for r in rws)
        s.append([name, round(okl, 2), round(dg, 2), round(okl + dg, 2), round(val, 2)])
        for col in "BCDE":
            s[f"{col}{s.max_row}"].number_format = MONEY2
    s.append([])
    s.append(["Notes", ""])
    s[f"A{s.max_row}"].font = Font(bold=True)
    for n in ["Quantities and MOQ logic as on each sheet (order qty = max(MOQ, ceil(need/mult)*mult)).",
              "Digi-Key column = U1 (RFQ, unpriced), U10 SKY67183-396LF, U12 ADE-30+, priced at LCSC list as a proxy.",
              "C33 / C58 lines use verified LCSC drop-ins (C380302, C42400405).",
              "3-board basket is the economical first buy: ~$25 marginal per extra board vs ~$42 of parts per board."]:
        s.append([n])
    wb.save(OUT)
    print("wrote", OUT)
    print("3 boards total %.2f | 1 board total %.2f" % (sum(r["total"] for r in rows3), sum(r["total"] for r in rows1)))
    print("rows:", len(rows3), len(rows1))


if __name__ == "__main__":
    main()