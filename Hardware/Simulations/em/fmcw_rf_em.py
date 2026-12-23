#!/usr/bin/env python3
"""openEMS FDTD model of the FMCW Radar RF section (LO distribution path).

Geometry comes from Simulations/rf_geom.json, exported from FMCW Radar.kicad_pcb:
F.Cu tracks, arcs and pads of the RF nets, built on the JLCPCB JLC04161H-7628
stackup (0.2104 mm 7628 prepreg, er 4.43, tan d 0.02, 35 um F.Cu copper) over the
solid In1.Cu GND plane (PEC at z = 0).

Ports (50 ohm lumped, ground-referenced):
  1  U5 pin 1  (VCO output, Net-(U5-RFOUT))  -- excited
  2  U12 pin 6 (mixer LO input, Net-(U12-LO)) -- loaded
Series AC-coupling capacitor C13 is bridged with copper (100 pF ~ 0.65 ohm at 2.45 GHz).

Run (WSL openEMS venv):
  /root/emsvenv/bin/python fmcw_rf_em.py --out /root/em_run --dx 0.15
"""
import argparse
import json
import os
import sys
import time

import numpy as np

from CSXCAD import ContinuousStructure
from openEMS import openEMS
from openEMS.ports import LumpedPort

HERE = os.path.dirname(os.path.abspath(__file__))
GEOM = os.path.join(HERE, "..", "rf_geom.json")

# ---- stackup (mm) -----------------------------------------------------------
H_SUB = 0.2104      # 7628 prepreg
ER = 4.43
TAND = 0.02
T_CU = 0.035        # F.Cu
F0 = 2.45e9         # design frequency
FC = 0.6e9          # gaussian bandwidth
# C13 (100 pF) ideal bridge: pad centres from rf_geom.json
C13_BRIDGE = ((196.9106, 70.1606), (197.5894, 70.8394))
PORT1 = (193.45, 67.65)   # U5 pin 1 (VCO out)
PORT2 = (199.0, 77.0)     # U12 pin 6 (mixer LO)

# nets that make up the RF section copper
RF_NETS = [
    "Net-(U5-RFOUT)", "Net-(U12-LO)", "Net-(U12-RF)", "Net-(U2-RF1)", "Net-(U2-RF2)",
    "Net-(U7-RF1)", "Net-(U7-RF2)", "Net-(U9-RF2)", "Net-(U1-RFIN)", "Net-(D1-K)",
    "Net-(U10-RFIN)", "Net-(U10-RFOUT)", "Net-(C23-Pad2)", "Net-(C25-Pad2)",
    "Net-(C9-Pad2)", "Net-(C10-Pad1)", "Net-(D2-K)", "Net-(U10-VBIAS)",
]


def mk_axis(lo, hi, flo, fhi, dx):
    """fine uniform grid in [flo,fhi] with graded coarsening out to lo/hi"""
    core = np.arange(flo, fhi, dx)
    core = np.append(core, fhi)
    left, x, d = [flo], flo, dx * 1.35
    while x - d > lo:
        x -= d
        left.append(x)
        d *= 1.35
    left.append(lo)
    right, x, d = [fhi], fhi, dx * 1.35
    while x + d < hi:
        x += d
        right.append(x)
        d *= 1.35
    right.append(hi)
    return np.array(sorted(set(np.round(np.concatenate([left[::-1], core, right]), 6))))


def raster(geom, xl, yl):
    """2-D copper mask (ny, nx) on cell centres."""
    xc = 0.5 * (xl[:-1] + xl[1:])
    yc = 0.5 * (yl[:-1] + yl[1:])
    X, Y = np.meshgrid(xc, yc)
    mask = np.zeros(X.shape, bool)
    sel = set(RF_NETS)

    def seg(p0, p1, w):
        x0, y0 = p0
        x1, y1 = p1
        bx0, bx1 = min(x0, x1) - w, max(x0, x1) + w
        by0, by1 = min(y0, y1) - w, max(y0, y1) + w
        i0, i1 = np.searchsorted(xc, [bx0, bx1])
        j0, j1 = np.searchsorted(yc, [by0, by1])
        i1, j1 = min(i1 + 1, len(xc)), min(j1 + 1, len(yc))
        if i1 <= i0 or j1 <= j0:
            return
        sx, sy = X[j0:j1, i0:i1], Y[j0:j1, i0:i1]
        dx_, dy_ = x1 - x0, y1 - y0
        L2 = dx_ * dx_ + dy_ * dy_
        t = np.clip(((sx - x0) * dx_ + (sy - y0) * dy_) / L2, 0, 1) if L2 > 0 else 0
        d = np.hypot(sx - (x0 + t * dx_), sy - (y0 + t * dy_))
        mask[j0:j1, i0:i1] |= d <= w / 2

    for s in geom["segments"]:
        if s["layer"] != "F.Cu" or s["net"] not in sel:
            continue
        seg(s["start"], s["end"], s["width"])
    for a in geom["arcs"]:
        if a["layer"] != "F.Cu" or a["net"] not in sel:
            continue
        p0, pm, p1 = np.array(a["start"]), np.array(a["mid"]), np.array(a["end"])
        # circle through the three points
        ax, ay = p0; bx, by = pm; cx, cy = p1
        d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
        if abs(d) < 1e-12:
            seg(p0, p1, a["width"]); continue
        ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
        uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
        r = np.hypot(ax - ux, ay - uy)
        a0 = np.arctan2(ay - uy, ax - ux)
        a1 = np.arctan2(cy - uy, cx - ux)
        am = np.arctan2(by - uy, bx - ux)
        # choose sweep direction that passes through mid
        for sgn in (1, -1):
            da = (a1 - a0) * sgn % (2 * np.pi)
            dm = (am - a0) * sgn % (2 * np.pi)
            if dm <= da + 1e-6:
                break
        n = max(2, int(r * da / 0.05) + 1)
        pts = [(ux + r * np.cos(a0 + sgn * da * k / n), uy + r * np.sin(a0 + sgn * da * k / n)) for k in range(n + 1)]
        for k in range(n):
            seg(pts[k], pts[k + 1], a["width"])
    # pads of RF nets
    for f in geom["footprints"]:
        for p in f["pads"]:
            if p["net"] not in sel or not p["size"]:
                continue
            px, py = p["at"]
            w, h = p["size"]
            th = np.radians(p.get("rot", 0.0))
            c, s = np.cos(th), np.sin(th)
            bx = max(w, h) + 0.2
            i0, i1 = np.searchsorted(xc, [px - bx, px + bx]); j0, j1 = np.searchsorted(yc, [py - bx, py + bx])
            i1, j1 = min(i1 + 1, len(xc)), min(j1 + 1, len(yc))
            sx, sy = X[j0:j1, i0:i1] - px, Y[j0:j1, i0:i1] - py
            lx = sx * c + sy * s
            ly = -sx * s + sy * c
            mask[j0:j1, i0:i1] |= (np.abs(lx) <= w / 2) & (np.abs(ly) <= h / 2)
    seg(C13_BRIDGE[0], C13_BRIDGE[1], 0.35)
    return mask


def runs(mask, xl, yl):
    """merge a boolean mask into axis-aligned rectangles in cell indices."""
    rects = []
    ny, nx = mask.shape
    for j in range(ny):
        row = mask[j]
        if not row.any():
            continue
        d = np.diff(np.concatenate([[0], row.astype(np.int8), [0]]))
        starts, ends = np.where(d == 1)[0], np.where(d == -1)[0]
        for a, b in zip(starts, ends):
            merged = False
            for r in reversed(rects):
                if r[0] == a and r[1] == b and r[3] == j:
                    r[3] = j + 1
                    merged = True
                    break
            if not merged:
                rects.append([a, b, j, j + 1])
    return rects


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join("/root", "em_run"))
    ap.add_argument("--dx", type=float, default=0.15)
    ap.add_argument("--max-t", type=float, default=8.0, help="max simulated time in ns")
    ap.add_argument("--maxts", type=int, default=0, help="override max timesteps (benchmark)")
    args = ap.parse_args()

    geom = json.load(open(GEOM))
    # domain: fine over the RF copper bbox + margin, graded to PML
    lo_x, hi_x = 176.0, 216.0
    lo_y, hi_y = 50.0, 103.0
    xl = mk_axis(lo_x, hi_x, 185.0, 207.0, args.dx)
    yl = mk_axis(lo_y, hi_y, 58.9, 94.2, args.dx)
    zl = np.concatenate([[0.0, H_SUB / 3, 2 * H_SUB / 3, H_SUB],
                         H_SUB + np.cumsum([0.07, 0.09, 0.12, 0.16, 0.21, 0.28, 0.37, 0.50, 0.67, 0.90, 12, 1.6])])
    print(f"mesh: nx={len(xl)-1} ny={len(yl)-1} nz={len(zl)-1} cells={(len(xl)-1)*(len(yl)-1)*(len(zl)-1):,}")

    FDTD = openEMS(NrTS=args.maxts, EndCriteria=1e-4) if args.maxts else openEMS(EndCriteria=1e-4)
    FDTD.SetGaussExcite(F0, FC)
    #FDTD.SetMaxTime(args.max_t * 1e-9)
    BC = ["PML_8", "PML_8", "PML_8", "PML_8", "PEC", "PML_8"]
    FDTD.SetBoundaryCond(BC)

    CSX = ContinuousStructure()
    FDTD.SetCSX(CSX)
    mesh = CSX.GetGrid()
    mesh.SetDeltaUnit(1e-3)
    mesh.SetLines("x", xl)
    mesh.SetLines("y", yl)
    mesh.SetLines("z", zl)

    # substrate
    sub = CSX.AddMaterial("FR4_7628", epsilon=ER, kappa=2 * np.pi * F0 * 8.854187817e-12 * ER * TAND)
    sub.AddBox([lo_x, lo_y, 0], [hi_x, hi_y, H_SUB])

    # F.Cu copper
    mask = raster(geom, xl, yl)
    rects = runs(mask, xl, yl)
    cu = CSX.AddConductingSheet("Cu_F", conductivity=5.8e7, thickness=T_CU * 1e-3)
    only = os.environ.get("ONLY")
    if only:
        lo_, hi_ = map(int, only.split(":"))
        rects = rects[lo_:hi_]
    for a, b, j0, j1 in rects:
        cu.AddPolygon([[xl[a], xl[b], xl[b], xl[a]], [yl[j0], yl[j0], yl[j1], yl[j1]]],
                      norm_dir=2, elevation=H_SUB, priority=10)  # > substrate (priority tie shadows the sheet)
    print(f"copper: {int(mask.sum())} cells in {len(rects)} rectangles")
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt.figure(figsize=(5, 8), dpi=150)
        plt.imshow(mask, origin="lower", extent=[xl[0], xl[-1], yl[0], yl[-1]], cmap="copper", aspect="equal")
        plt.scatter([PORT1[0], PORT2[0]], [PORT1[1], PORT2[1]], marker="x", c="c")
        plt.tight_layout(); plt.savefig(os.path.join(HERE, "em_mask.png")); plt.close()
    except Exception as e:  # pragma: no cover
        print("mask plot skipped:", e)

    # ports (snapped onto mesh lines so the 1-D port lines land on grid nodes)
    def snap(v, lines):
        return float(lines[int(np.argmin(abs(lines - v)))])

    q1 = (snap(PORT1[0], xl), snap(PORT1[1], yl))
    q2 = (snap(PORT2[0], xl), snap(PORT2[1], yl))
    print("ports:", q1, q2)
    p1 = LumpedPort(CSX, 1, 50, start=[q1[0], q1[1], 0.0], stop=[q1[0], q1[1], H_SUB],
                    exc_dir="z", excite=1)
    p2 = LumpedPort(CSX, 2, 50, start=[q2[0], q2[1], 0.0], stop=[q2[0], q2[1], H_SUB],
                    exc_dir="z", excite=0)

    # field dump: horizontal slice mid-substrate and just above the copper (FD at 2.45 GHz)
    for zsl, name in ((0.5 * H_SUB, "E_mid"), (H_SUB + 0.34, "E_air")):
        d = CSX.AddDump(name, dump_type=10, file_type=1, frequency=[F0])
        d.AddBox([lo_x, lo_y, zsl], [hi_x, hi_y, zsl])

    os.makedirs(args.out, exist_ok=True)
    t0 = time.time()
    FDTD.Run(args.out, cleanup=False)
    print(f"run time {time.time()-t0:.1f} s")

    freq = np.linspace(1.5e9, 3.5e9, 401)
    p1.CalcPort(args.out, freq); p2.CalcPort(args.out, freq)
    s11 = p1.uf_ref / p1.uf_inc
    s21 = p2.uf_ref / p1.uf_inc
    np.savez(os.path.join(HERE, "s_params.npz"), freq=freq, s11=s11, s21=s21)
    i = np.argmin(abs(freq - F0))
    print(f"S11 @2.45GHz = {20*np.log10(abs(s11[i])):.2f} dB, S21 = {20*np.log10(abs(s21[i])):.2f} dB "
          f"(phase {np.degrees(np.angle(s21[i])):.1f} deg)")
    print("files:", sorted(f for f in os.listdir(args.out) if f.endswith(".h5"))[:10])


if __name__ == "__main__":
    main()
