"""Generate BOM.csv from the active schematic. Usage: python generate_bom.py [kicad-cli path]

Every fitted row carries an LCSC product link (or a Digikey link where LCSC has no
listing); Qty for 3 boards is the per-board BOM quantity times PROTO_BOARDS.
"""
import csv
import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

PROTO_BOARDS = 3
root = Path(__file__).resolve().parent
cli = sys.argv[1] if len(sys.argv) > 1 else shutil.which("kicad-cli")
if not cli and os.name == "nt":
    cli = str(Path(os.environ["ProgramFiles"]) / "KiCad/10.0/bin/kicad-cli.exe")
with tempfile.TemporaryDirectory() as tmp:
    net = Path(tmp) / "active.xml"
    subprocess.run([cli or "kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
                    "-o", str(net), str(root / "FMCW Radar.kicad_sch")], check=True)
    parts = ET.parse(net).findall("./components/comp")

groups = {}
seen = set()
for c in parts:
    ref = c.attrib["ref"]
    flags = {p.get("name") for p in c.findall("property")}
    fields = {f.get("name"): f.text or "" for f in c.findall("fields/field")}
    dnp, excluded = "dnp" in flags, "exclude_from_bom" in flags
    fp, mpn = c.findtext("footprint"), fields.get("MPN", "")
    sku = fields.get("LCSC Part Number", "")
    link = f"https://www.lcsc.com/product-detail/{sku}.html" if sku else fields.get("LCSC", "")
    digi = fields.get("Digikey", "")
    if ref in seen or not fp or (not dnp and not excluded and not (mpn or sku)):
        raise ValueError(f"{ref}: duplicate reference, missing footprint or missing fitted MPN")
    if not dnp and not excluded and not link and not digi:
        raise ValueError(f"{ref}: no LCSC or Digikey link")
    seen.add(ref)
    key = (c.findtext("value"), fields.get("Manufacturer", ""), mpn, sku, link, digi, fp, dnp, excluded)
    groups.setdefault(key, []).append(ref)

with (root / "BOM.csv").open("w", newline="", encoding="utf-8") as f:
    out = csv.writer(f, lineterminator="\n")
    out.writerow(["References", "Value", "Manufacturer", "MPN", "LCSC Part Number", "LCSC Link",
                  "Digikey Link", "KiCad Footprint", "Design Qty", "Fitted Qty (1 board)",
                  "BOM Qty (1 board)", f"Qty for {PROTO_BOARDS} boards", "DNP", "Exclude From BOM"])
    for (value, mfr, mpn, sku, link, digi, fp, dnp, excluded), refs in groups.items():
        count = len(refs)
        bom_qty = 0 if dnp or excluded else count
        out.writerow([" ".join(refs), value, mfr, mpn, sku, link, digi, fp, count,
                      0 if dnp else count, bom_qty, bom_qty * PROTO_BOARDS,
                      "Yes" if dnp else "No", "Yes" if excluded else "No"])
print(f"BOM.csv: {len(seen)} references, {len(groups)} groups, "
      f"{sum(1 for k in groups if not k[7] and not k[8])} bought lines")
