#!/usr/bin/env python3
"""Render the OpenFOAM CHT result: board top-layer temperature on the PCB outline.

Reads the board-region T fields written by chtMultiRegionSimpleFoam (blockMesh order:
x fastest, then y, then z; the board region is one 40 x 16 x 2 block) and renders
one frame per written iteration with the PCB outline, F.Cu copper and component
boxes overlaid.

  /root/emsvenv/bin/python render_thermal_animation.py --case /root/th_run10 --out media
"""
import argparse
import os
import re
import shutil
import subprocess
import sys

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.patheffects as pe  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import Hardware.Simulations.overlay as OV  # noqa: E402

NX, NY, NZ = 40, 16, 2
CX, CY = 0.101 / NX, 0.040 / NY
X0, Y0 = 108.0, 56.75          # board origin in KiCad mm


def read_scalar(path):
    t = open(path).read()
    m = re.search(r"internalField\s+uniform\s+([-\d.eE+]+)\s*;", t)
    if m:
        return np.float64(m.group(1))
    m = re.search(r"internalField\s+nonuniform\s+List<scalar>\s*(\d+)\s*\((.*?)\)\s*;", t, re.S)
    if not m:
        return None
    vals = np.array(m.group(2).split(), float)
    return vals if len(vals) == int(m.group(1)) else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", default="/root/th_run10")
    ap.add_argument("--out", default=os.path.join(HERE, "media"))
    args = ap.parse_args()
    case, out = args.case, args.out
    os.makedirs(out, exist_ok=True)
    res = os.path.join(HERE, "results")
    os.makedirs(res, exist_ok=True)

    ov = OV.load()
    x = X0 + (np.arange(NX) + 0.5) * CX * 1e3
    y = Y0 + (np.arange(NY) + 0.5) * CY * 1e3
    X, Y = np.meshgrid(x, y)
    inb = OV.inside(ov, X, Y)
    print("cells inside outline:", int(inb.sum()), "of", inb.size)

    times = sorted(float(d) for d in os.listdir(case)
                   if re.fullmatch(r"\d+(\.\d+)?", d) and os.path.isfile(os.path.join(case, d, "board", "T")))
    frames = []
    for t in times:
        T = read_scalar(os.path.join(case, f"{t:g}", "board", "T"))
        if T is None:
            continue
        if np.isscalar(T) or T.ndim == 0:
            T = np.full(NX * NY * NZ, float(T))
        if T.size != NX * NY * NZ:
            print("skip", t, "size", T.size); continue
        frames.append((t, T.reshape(NZ, NY, NX)[1] - 273.15))   # k=1 = top layer, degC
    print("frames:", len(frames), "times", [f[0] for f in frames][:6], "...", frames[-1][0])
    Tmax = max(f[1].max() for f in frames)
    Tmin = min(f[1].min() for f in frames)
    print(f"top layer {Tmin:.1f} .. {Tmax:.1f} degC")
    cbmax = max(Tmax + 0.5, 20.5)
    cmap = plt.get_cmap("inferno").copy()
    cmap.set_bad("0.86")

    fdir = os.path.join(out, "frames_th")
    if os.path.isdir(fdir):
        shutil.rmtree(fdir)
    os.makedirs(fdir)
    halo = [pe.withStroke(linewidth=1.6, foreground="k")]
    for k, (t, Tt) in enumerate(frames):
        Tm = np.ma.masked_where(~inb, Tt)
        fig, axp = plt.subplots(figsize=(7.6, 3.6), dpi=130)
        cf = axp.contourf(X, Y, Tm, levels=np.linspace(20.0, cbmax, 40), cmap=cmap, extend="max")
        OV.draw(axp, ov, colour="#00e5ff", copper=True, boxes=True, lw=1.5, alpha_cu=0.35)
        OV.label(axp, ov, OV.KEY_TH, colour="k", fs=5.4)
        axp.set_aspect("equal"); axp.set_xlim(107.6, 209.4); axp.set_ylim(56.2, 97.2)
        axp.set_xlabel("x (mm)"); axp.set_ylabel("y (mm)")
        axp.set_title("FMCW radar PCB thermal - OpenFOAM chtMultiRegionSimpleFoam (steady CHT film)\n"
                      f"board top layer, 1.44 W total, iteration {t:g}: "
                      f"Tmax {Tt.max():.1f} degC, Tmean {Tt.mean():.1f} degC; cyan = board edge, gold = F.Cu",
                      fontsize=8.0)
        cb = fig.colorbar(cf, ax=axp, fraction=0.03, pad=0.02)
        cb.set_label("T (degC)", fontsize=8)
        fig.tight_layout()
        fig.savefig(os.path.join(fdir, f"t_{k:03d}.png"))
        if k == len(frames) - 1:
            fig.savefig(os.path.join(res, "thermal_board_final.png"))
        plt.close(fig)

    fig, axp = plt.subplots(figsize=(5, 3), dpi=130)
    axp.plot([f[0] for f in frames], [f[1].max() for f in frames], label="board Tmax")
    axp.plot([f[0] for f in frames], [f[1].mean() for f in frames], label="board Tmean")
    axp.set_xlabel("SIMPLE iteration"); axp.set_ylabel("degC"); axp.grid(alpha=0.3); axp.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(res, "thermal_convergence.png")); plt.close(fig)

    mp4 = os.path.join(out, "thermal_board_openfoam.mp4")
    gif = os.path.join(out, "thermal_board_openfoam.gif")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "6", "-i", os.path.join(fdir, "t_%03d.png"),
                    "-vf", "scale=1024:-2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", mp4], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "6", "-i", os.path.join(fdir, "t_%03d.png"),
                    "-vf", "scale=720:-2:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse", gif], check=True)
    np.savetxt(os.path.join(res, "thermal_board_final.csv"),
               np.column_stack([X.ravel(), Y.ravel(), inb.ravel().astype(int), frames[-1][1].ravel()]),
               delimiter=",", header="x_mm,y_mm,inside_board,T_C", comments="", fmt="%.3f")
    print("wrote", mp4, os.path.getsize(mp4) // 1024, "kB;", gif, os.path.getsize(gif) // 1024, "kB")


if __name__ == "__main__":
    main()