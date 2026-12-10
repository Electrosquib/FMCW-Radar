"""Generate BOM.csv from the active schematic. Usage: python generate_bom.py [kicad-cli path]"""
import csv
import os
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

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
    if ref in seen or not fp or (not dnp and not excluded and not mpn):
        raise ValueError(f"{ref}: duplicate reference, missing footprint or missing fitted MPN")
    seen.add(ref)
    key = (c.findtext("value"), fields.get("Manufacturer", ""), mpn,
           fields.get("LCSC Part Number", ""), fp, dnp, excluded)
    groups.setdefault(key, []).append(ref)

with (root / "BOM.csv").open("w", newline="", encoding="utf-8") as f:
    out = csv.writer(f, lineterminator="\n")
    out.writerow(["References", "Value", "Manufacturer", "MPN", "LCSC Part Number", "KiCad Footprint",
                  "Design Qty", "Fitted Qty (1 board)", "BOM Qty (1 board)", "DNP", "Exclude From BOM", "Purchase URL"])
    for (value, mfr, mpn, sku, fp, dnp, excluded), refs in groups.items():
        count = len(refs)
        out.writerow([" ".join(refs), value, mfr, mpn, sku, fp, count,
                      0 if dnp else count, 0 if dnp or excluded else count,
                      "Yes" if dnp else "No", "Yes" if excluded else "No",
                      f"https://www.lcsc.com/product-detail/{sku}.html" if sku else ""])
print(f"BOM.csv: {len(seen)} references, {len(groups)} groups")
