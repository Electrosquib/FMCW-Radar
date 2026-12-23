"""Build the project's simplified KiCad VRML component models (stdlib only)."""

from math import cos, pi, sin
from pathlib import Path
import re
import shutil


ROOT = Path(__file__).resolve().parents[1]
LIB = ROOT / "footprints/FMCW_Radar.pretty"
MODELS = ROOT / "footprints/3dmodels"
DARK = (.12, .12, .14)
METAL = (.68, .70, .73)
GOLD = (.76, .56, .23)
PCB = (.08, .29, .19)
MARK = (.83, .83, .82)

USB = "USB_C_Receptacle_HRO_TYPE-C-31-M-12"
MIXER = "Mini-Circuits_CD542_LandPatternPL-052"
STOCK = {USB: "Connector_USB", MIXER: "RF_Mini-Circuits"}


def prism(points, lo, hi, color):
    """Extrude a CCW polygon in KiCad model coordinates (Y up, 0.1 in/unit)."""
    n = len(points)
    vertices = [(x / 2.54, y / 2.54, z / 2.54) for z in (lo, hi) for x, y in points]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    xyz = ", ".join(" ".join(f"{v:.6f}" for v in point) for point in vertices)
    idx = ", ".join(" ".join(map(str, face)) + " -1" for face in faces)
    rgb = " ".join(map(str, color))
    return (
        f"Shape {{ appearance Appearance {{ material Material {{ diffuseColor {rgb} }} }}\n"
        f"  geometry IndexedFaceSet {{ coord Coordinate {{ point [ {xyz} ] }}\n"
        f"    coordIndex [ {idx} ] }} }}\n"
    )


def box(x, y, w, d, lo, hi, color):
    a, b = w / 2, d / 2
    return prism([(x-a, y-b), (x+a, y-b), (x+a, y+b), (x-a, y+b)], lo, hi, color)


def dot(x, y, r, z, color=MARK):
    return prism([(x+r*cos(i*pi/6), y+r*sin(i*pi/6)) for i in range(12)], z, z+.012, color)


def pads(name, w, d, top=.08, color=METAL):
    """Show package terminals inside the body, not the full solder-land sizes."""
    text = (LIB / f"{name}.kicad_mod").read_text(encoding="utf-8")
    for _, at, size in re.findall(r'\(pad "([^"]+)" smd \w+\s*\(at ([^)]+)\)\s*\(size ([^)]+)\)', text):
        x, y, *_ = map(float, at.split())
        sx, sy = map(float, size.split())
        x1, x2 = max(x-sx*.38, -w/2), min(x+sx*.38, w/2)
        y1, y2 = max(y-sy*.38, -d/2), min(y+sy*.38, d/2)
        if x1 < x2 and y1 < y2:
            yield box((x1+x2)/2, -(y1+y2)/2, x2-x1, y2-y1, 0, top, color)


def model(name, *shapes):
    path = MODELS / f"{name}.wrl"
    path.write_text("#VRML V2.0 utf8\n# Simplified package model, not vendor MCAD.\n" + "".join(shapes), encoding="ascii")
    assert path.stat().st_size > 400


def main():
    MODELS.mkdir(exist_ok=True)
    kicad = Path(shutil.which("kicad-cli")).resolve().parents[1] / "share/kicad/footprints"
    for name, lib in STOCK.items():
        stock = (kicad / f"{lib}.pretty" / f"{name}.kicad_mod").read_text(encoding="utf-8")
        updated, count = re.subn(
            r'(\(model ")[^"]+(")',
            rf'\g<1>${{KIPRJMOD}}/footprints/3dmodels/{name}.wrl\2',
            stock,
        )
        assert count == 1
        # Keep all stock pads and outlines; only the model link differs.
        path = LIB / f"{name}.kicad_mod"
        if not path.exists():
            path.write_text(updated, encoding="utf-8")

    # ponytail: these are visual envelopes; use vendor solids for final clearance.
    for name, w, d, h in [
        ("ARW621A_QFN-20-1EP_4x4mm_P0.5mm_EP2.2x2.2mm", 4, 4, .9),
        ("FM8625H_DFN-6_0.7x1.1mm_P0.4mm", .7, 1.1, .4),
        ("Infineon_PG-TSNP-16-12", 3, 3, .55),
        ("SKY67183-396LF", 2, 2, .55),
    ]:
        model(name, *pads(name, w, d), box(0, 0, w, d, .08, h, DARK),
              dot(-w*.31, d*.33, min(w, d)*.065, h))

    for name, w, d, h, body in [
        ("DC2337J5010AHF", 2.04, 1.29, .55, (.18, .16, .14)),
        ("BD2130J5050AHF", 2.04, 1.29, .55, (.18, .16, .14)),
        ("L_Sumida_CDRH127-LD", 12, 12, 8, (.24, .24, .23)),
        ("Mini-Circuits_DZ885", 7.62, 6.35, 3.8, METAL),
        (MIXER, 5.588, 7.874, 2.9, METAL),
    ]:
        model(name, *pads(name, w, d, .15, GOLD), box(0, 0, w, d, .15, h, body),
              dot(-w*.33, d*.33 if name != "Mini-Circuits_DZ885" else -d*.33,
                  min(w, d)*.05, h, DARK))

    for name, w, d, h in [
        ("Quectel_LC29H_12.2x16.0mm_24LCC", 12.2, 16, 2.5),
        ("VCO97S8", 7, 9, 2.5),
    ]:
        model(name, *pads(name, w, d, .1, GOLD), box(0, 0, w, d, .1, .6, PCB),
              box(0, 0, w-.32, d-.32, .6, h, METAL), dot(-w*.36, d*.36, w*.035, h, DARK))

    # Slot opens toward positive PCB Y, i.e. negative VRML Y.
    model("microSD_XKB_XKTF-015-N",
          box(.90, 3.25, 14.75, 14.5, .1, .55, DARK),
          box(.90, 3.25, 14.75, 14.5, 1.78, 2, METAL),
          box(-5.94, 3.25, 1.07, 14.5, .55, 1.78, METAL),
          box(7.74, 3.25, 1.07, 14.5, .55, 1.78, METAL),
          *(box(3.15-1.1*i, 11, .4, 1.25, 0, .18, GOLD) for i in range(9)))
    model(USB,
          box(0, 0, 8.94, 7.30, 0, .25, METAL),
          box(0, 0, 8.94, 7.30, 2.91, 3.16, METAL),
          *(box(x, 0, .6, 7.3, .25, 2.91, METAL) for x in (-4.17, 4.17)),
          box(0, 2.95, 7.7, 1.4, .25, 2.91, DARK),
          box(0, -.6, 6.6, 5.7, 1.37, 1.80, DARK),
          *(box((i-5.5)*.5, -1.75, .19, 2.2, 1.80, 1.83, GOLD) for i in range(12)))
    model("TS-1806SA-2x4x3.8DY-160X",
          box(0, .05, 4, 2.3, .13, 3.6, DARK),
          box(0, .76, 4, .85, 3.6, 3.8, METAL),
          box(0, 1.95, 1.8, 1.5, 1.05, 2.65, MARK),
          *(box(x, -1.37, .7, .75, 0, .16, METAL) for x in (-1.7, 1.7)),
          *(box(x, .6, .35, 1.1, 0, .16, METAL) for x in (-2.15, 2.15)))


if __name__ == "__main__":
    main()
