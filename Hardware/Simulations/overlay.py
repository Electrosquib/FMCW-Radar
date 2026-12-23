#!/usr/bin/env python3
"""Shared PCB overlay (outline, copper, component boxes) for the simulation films."""
import json
import os

import numpy as np
import matplotlib
import matplotlib.patheffects as pe
from matplotlib.path import Path
from matplotlib.patches import Rectangle, Polygon

HERE = os.path.dirname(os.path.abspath(__file__))
OUTLINE = os.path.join(HERE, "board_outline.json")


def load(path=OUTLINE):
    return json.load(open(path))


def board_path(ov):
    """Closed outer boundary as a matplotlib Path (mm)."""
    L = ov["outline"][0]
    return Path(np.array(L)), np.array(L)


def inside(ov, X, Y):
    p, _ = board_path(ov)
    pts = np.column_stack([X.ravel(), Y.ravel()])
    return p.contains_points(pts).reshape(X.shape)


def draw(ax, ov, colour="#00e000", z=6, copper=True, boxes=True, lw=1.6, alpha_cu=0.45):
    """Board outline + F.Cu copper + component boxes, in board mm coordinates."""
    if copper:
        for s in ov["copper_f"]:
            ax.plot([s["start"][0], s["end"][0]], [s["start"][1], s["end"][1]],
                    color="#ffd24a", lw=max(0.4, s["width"] * 4.5), alpha=alpha_cu,
                    solid_capstyle="round", zorder=z - 2)
    if boxes:
        for c in ov["components"]:
            x0, y0, x1, y1 = c["box"]
            if (x1 - x0) < 0.3 or (y1 - y0) < 0.3:
                continue
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec=colour,
                                   lw=0.45, alpha=0.75, zorder=z))
    _, L = board_path(ov)
    ax.plot(L[:, 0], L[:, 1], color="k", lw=lw + 1.4, zorder=z + 2, solid_joinstyle="miter")
    ax.plot(L[:, 0], L[:, 1], color=colour, lw=lw, zorder=z + 3, solid_joinstyle="miter")
    return ax


def label(ax, ov, refs, colour="w", fs=5.5, z=9):
    """Annotate selected references at their footprint centre."""
    by = {c["ref"]: c for c in ov["components"]}
    halo = "w" if colour in ("k", "#000", "black") else "k"
    for r in refs:
        c = by.get(r)
        if not c:
            continue
        ax.annotate(r, c["at"], xytext=(3, 2), textcoords="offset points", color=colour,
                    fontsize=fs, zorder=z, fontweight="bold",
                    path_effects=[pe.withStroke(linewidth=1.8, foreground=halo)])


KEY_EM = ["U5", "C13", "U12", "U10", "U8", "U1", "U2", "U7", "U9", "U14", "U11", "U4"]
KEY_TH = ["U5", "U8", "U1", "U10", "U12", "U19", "U17", "U16", "U21", "U22", "U18", "U20"]