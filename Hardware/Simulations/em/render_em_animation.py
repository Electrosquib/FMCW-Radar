#!/usr/bin/env python3
"""Post-process the openEMS RF-section run: S-parameters + animated E-field film.

Run in the openEMS venv (h5py, numpy, matplotlib, ffmpeg, ffprobe on PATH):
  /root/emsvenv/bin/python render_em_animation.py --run /root/em_run
"""
import argparse
import csv
import glob
import json
import os
import shutil
import subprocess
import sys

import h5py
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import Hardware.Simulations.overlay as OV  # noqa: E402  (board outline / copper / component overlay)
import Hardware.Simulations.em.fmcw_rf_em as M  # noqa: E402  (raster + mesh helpers)
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

F0 = 2.45e9
NF = 60


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="/root/em_run")
    ap.add_argument("--out", default=os.path.join(HERE, "media"))
    args = ap.parse_args()
    out = args.out
    os.makedirs(out, exist_ok=True)
    res = os.path.join(HERE, "results")
    os.makedirs(res, exist_ok=True)

    # ---- S-parameters ------------------------------------------------------
    sp = np.load(os.path.join(HERE, "s_params.npz"))
    freq, s11, s21 = sp["freq"], sp["s11"], sp["s21"]
    i0 = int(np.argmin(abs(freq - F0)))
    with open(os.path.join(res, "s_params.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["freq_GHz", "S11_dB", "S11_deg", "S21_dB", "S21_deg"])
        for i in range(0, len(freq), 4):
            w.writerow([f"{freq[i]/1e9:.3f}", f"{20*np.log10(abs(s11[i])):.2f}", f"{np.degrees(np.angle(s11[i])):.1f}",
                        f"{20*np.log10(abs(s21[i])):.2f}", f"{np.degrees(np.angle(s21[i])):.1f}"])

    fig, ax = plt.subplots(1, 2, figsize=(9, 3.4), dpi=140)
    ax[0].plot(freq / 1e9, 20 * np.log10(abs(s11)), label="S11 (VCO out port)")
    ax[0].plot(freq / 1e9, 20 * np.log10(abs(s21)), label="S21 (VCO out -> mixer LO)")
    ax[0].axvline(F0 / 1e9, c="k", ls=":", lw=0.8)
    ax[0].set_xlabel("frequency (GHz)"); ax[0].set_ylabel("dB"); ax[0].legend(fontsize=7); ax[0].grid(alpha=0.3)
    ax[0].set_title("openEMS RF section: LO path S-parameters", fontsize=9)
    ax[1].plot(freq / 1e9, np.degrees(np.unwrap(np.angle(s21))), label="S21 phase")
    ax[1].axvline(F0 / 1e9, c="k", ls=":", lw=0.8)
    ax[1].set_xlabel("frequency (GHz)"); ax[1].set_ylabel("deg"); ax[1].legend(fontsize=7); ax[1].grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(os.path.join(res, "s_params.png")); plt.close(fig)

    # ---- field slice -------------------------------------------------------
    with h5py.File(os.path.join(args.run, "E_mid.h5"), "r") as f:
        E = f["FieldData/FD/f0"][..., 0]           # (3, nx, ny) complex
        xm = f["Mesh/x"][:] * 1e3
        ym = f["Mesh/y"][:] * 1e3
    Ex, Ey, Ez = E[0], E[1], E[2]
    if xm.max() < 1:                                   # metres -> mm
        xm *= 1e3; ym *= 1e3
    amp = float(np.abs(Ez).max()) or 1.0
    print(f"slice x {xm.min():.1f}..{xm.max():.1f} mm, y {ym.min():.1f}..{ym.max():.1f} mm, "
          f"max|Ez|={amp:.3e} V/m, max|E|={np.sqrt(abs(Ex)**2+abs(Ey)**2+abs(Ez)**2).max():.3e}")

    # copper outline (F.Cu RF nets) drawn straight from the PCB geometry
    geom = json.load(open(M.GEOM))
    sel = set(M.RF_NETS)

    def draw_copper(axp):
        for s in geom["segments"]:
            if s["layer"] == "F.Cu" and s["net"] in sel:
                axp.plot([s["start"][0], s["end"][0]], [s["start"][1], s["end"][1]], color="0.12",
                         lw=max(0.5, s["width"] * 6.0), solid_capstyle="round")
        for a in geom["arcs"]:
            if a["layer"] == "F.Cu" and a["net"] in sel:
                p0, pm, p1 = (np.array(a["start"]), np.array(a["mid"]), np.array(a["end"]))
                t = np.linspace(0, 1, 12)[:, None]
                pts = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * pm + t ** 2 * p1
                axp.plot(pts[:, 0], pts[:, 1], color="0.12", lw=max(0.5, a["width"] * 6.0), solid_capstyle="round")
        for fp in geom["footprints"]:
            for p in fp["pads"]:
                if p["net"] in sel and p["size"]:
                    axp.add_patch(plt.Rectangle((p["at"][0] - p["size"][0] / 2, p["at"][1] - p["size"][1] / 2),
                                                p["size"][0], p["size"][1], fill=False, ec="0.12", lw=0.5, zorder=5))

    X, Y = np.meshgrid(xm, ym, indexing="ij")
    ov = OV.load()
    inb = OV.inside(ov, X, Y)
    cmap = plt.get_cmap("RdBu_r").copy()
    cmap.set_bad("0.86")
    frames_dir = os.path.join(out, "frames")
    if os.path.isdir(frames_dir):
        shutil.rmtree(frames_dir)
    os.makedirs(frames_dir)

    s11db = 20 * np.log10(abs(s11[i0])); s21db = 20 * np.log10(abs(s21[i0]))
    for k in range(NF):
        th = 2 * np.pi * k / NF
        val = np.where(inb, np.real(Ez * np.exp(1j * th)) / amp, np.nan)
        fig, axp = plt.subplots(figsize=(4.9, 6.2), dpi=130)
        im = axp.pcolormesh(X, Y, val, cmap=cmap, vmin=-0.15, vmax=0.15, shading="auto",
                            rasterized=True, zorder=1)
        OV.draw(axp, ov, colour="#00ff40", copper=True, boxes=True, lw=1.4, alpha_cu=0.35)
        OV.label(axp, ov, OV.KEY_EM, colour="k", fs=5.0)
        axp.plot([M.PORT1[0], M.PORT2[0]], [M.PORT1[1], M.PORT2[1]], "x", c="k", ms=7, mew=1.2, zorder=12)
        axp.annotate("P1 VCO out", (M.PORT1[0], M.PORT1[1]), xytext=(-30, 14), textcoords="offset points",
                     fontsize=6.0, color="k", zorder=12,
                     bbox=dict(fc="w", ec="none", alpha=0.6, pad=1))
        axp.annotate("P2 mixer LO", (M.PORT2[0], M.PORT2[1]), xytext=(8, -16), textcoords="offset points",
                     fontsize=6.0, color="k", zorder=12,
                     bbox=dict(fc="w", ec="none", alpha=0.6, pad=1))
        axp.set_aspect("equal"); axp.set_xlim(183.0, 210.0); axp.set_ylim(56.0, 97.4)
        axp.set_xlabel("x (mm)"); axp.set_ylabel("y (mm)")
        axp.set_title("FMCW radar RF section - openEMS FDTD on the PCB outline\n"
                      f"Re{{Ez}} at 2.45 GHz (t = {k+1}/{NF} T); green = board edge, gold = F.Cu",
                      fontsize=8.0)
        axp.text(0.02, 0.015, f"S11 {s11db:.1f} dB   S21 {s21db:.1f} dB\nz = 0.105 mm (mid 7628 prepreg)",
                 transform=axp.transAxes, fontsize=6.2, va="bottom", zorder=13,
                 bbox=dict(fc="white", ec="0.7", alpha=0.85, pad=2))
        cb = fig.colorbar(im, ax=axp, fraction=0.035, pad=0.02)
        cb.set_label("Ez / max|Ez|", fontsize=7); cb.ax.tick_params(labelsize=6)
        fig.tight_layout()
        fig.savefig(os.path.join(frames_dir, f"f_{k:03d}.png"))
        if k == 0:
            fig.savefig(os.path.join(res, "em_slice_frame.png"))
        plt.close(fig)

    mp4 = os.path.join(out, "em_rf_section_openems.mp4")
    gif = os.path.join(out, "em_rf_section_openems.gif")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "15",
                    "-i", os.path.join(frames_dir, "f_%03d.png"),
                    "-vf", "scale=960:-2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-movflags", "+faststart", mp4], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "15",
                    "-i", os.path.join(frames_dir, "f_%03d.png"),
                    "-vf", "scale=480:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse", gif], check=True)
    print("wrote", mp4, os.path.getsize(mp4) // 1024, "kB;", gif, os.path.getsize(gif) // 1024, "kB")


if __name__ == "__main__":
    main()