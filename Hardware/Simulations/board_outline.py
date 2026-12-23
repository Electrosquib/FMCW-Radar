#!/usr/bin/env python3
"""Extract the board outline (Edge.Cuts) + component boxes from the PCB for sim overlays.

Writes Simulations/board_outline.json:
  outline_polylines  : raw Edge.Cuts pieces in mm
  outline            : ordered closed outer boundary (list of [x, y])
  bbox               : [xmin, ymin, xmax, ymax]
  components         : [{ref, value, at, rot, box:[x0,y0,x1,y1]}]
  copper_f          : [{start, end, width, net}]   F.Cu segments (for a faint overlay)
"""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "..", "FMCW Radar.kicad_pcb")


# ---------------------------------------------------------------- s-expr ----
def tokenize(text):
    return re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+', text)


def parse(tokens, i=0):
    out = []
    while i < len(tokens):
        t = tokens[i]
        if t == "(":
            sub, i = parse(tokens, i + 1)
            out.append(sub)
        elif t == ")":
            return out, i + 1
        else:
            out.append(t.strip('"'))
            i += 1
    return out, i


def find(node, key):
    return [x for x in node if isinstance(x, list) and x and x[0] == key]


def first(node, key, default=None):
    r = find(node, key)
    return r[0] if r else default


def xy(node):
    return float(node[1]), float(node[2])


# ------------------------------------------------------------ outline ----
def fp_xf(at, rot):
    fx, fy = at
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)

    def t(p):
        return (fx + p[0] * ca + p[1] * sa, fy - p[0] * sa + p[1] * ca)
    return t


def arc_points(s, m, e, n=16):
    """3-point arc -> polyline (KiCad geometry, y-down coordinates)."""
    ax, ay = s; bx, by = m; cx, cy = e
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-12:
        return [s, e]
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    r = math.hypot(ax - ux, ay - uy)
    a0 = math.atan2(ay - uy, ax - ux)
    a1 = math.atan2(by - uy, bx - ux)
    a2 = math.atan2(cy - uy, cx - ux)

    def norm(a):
        while a < a0:
            a += 2 * math.pi
        return a
    a1n, a2n = norm(a1), norm(a2)
    if a2n < a1n:                 # arc goes the other way round
        a2n -= 2 * math.pi
    return [(ux + r * math.cos(a0 + (a2n - a0) * k / n), uy + r * math.sin(a0 + (a2n - a0) * k / n))
            for k in range(n + 1)]


def collect(parsed):
    pieces, comps, cu = [], [], []

    def edges_of(node, xf):
        """Return Edge.Cuts polylines and F.Cu segments of a shape node."""
        kind = node[0]
        out = []
        if kind in ("gr_line", "fp_line"):
            s, e = first(node, "start"), first(node, "end")
            if s and e:
                out.append([xf(xy(s)), xf(xy(e))])
        elif kind in ("gr_arc", "fp_arc"):
            s, m, e = first(node, "start"), first(node, "mid"), first(node, "end")
            if s and m and e:
                out.append([xf(p) for p in arc_points(xy(s), xy(m), xy(e))])
        elif kind in ("gr_poly", "fp_poly"):
            pts = first(node, "pts")
            if pts:
                out.append([xf(xy(p)) for p in find(pts, "xy")])
        elif kind in ("fp_rect", "gr_rect"):
            s, e = first(node, "start"), first(node, "end")
            if s and e:
                (x0, y0), (x1, y1) = xy(s), xy(e)
                out.append([xf(p) for p in ((x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0))])
        elif kind in ("gr_circle", "fp_circle"):
            c, e = first(node, "center"), first(node, "end")
            if c and e:
                cx, cy = xy(c); rad = math.hypot(xy(e)[0] - cx, xy(e)[1] - cy)
                out.append([xf((cx + rad * math.cos(t), cy + rad * math.sin(t)))
                            for t in [2 * math.pi * k / 32 for k in range(33)]])
        return out

    for node in parsed:
        if not isinstance(node, list) or not node:
            continue
        if node[0] in ("gr_line", "gr_arc", "gr_poly", "gr_rect", "gr_circle"):
            lay = first(node, "layer")
            if lay and lay[1] == "Edge.Cuts":
                pieces.extend(edges_of(node, lambda p: p))
        elif node[0] == "footprint":
            at = first(node, "at")
            rot = float(at[3]) if len(at) > 3 else 0.0
            xf = fp_xf(xy(at), rot)
            ref = next((n[2] for n in find(node, "property") if len(n) > 2 and n[1] == "Reference"), "")
            if not ref:
                t = first(node, "fp_text")
                ref = t[2] if t and len(t) > 2 and t[1] == "reference" else ""
            val = next((n[2] for n in find(node, "property") if len(n) > 2 and n[1] == "Value"), "")
            xs, ys = [], []
            for child in node:
                if not isinstance(child, list):
                    continue
                if child[0] in ("fp_line", "fp_arc", "fp_poly", "fp_rect", "fp_circle"):
                    lay = first(child, "layer")
                    if lay and lay[1] == "Edge.Cuts":
                        pieces.extend(edges_of(child, xf))
                elif child[0] == "pad":
                    at2 = first(child, "at")
                    size = first(child, "size")
                    if at2 and size:
                        cx, cy = xf(xy(at2))
                        w, h = float(size[1]), float(size[2])
                        xs += [cx - w / 2, cx + w / 2]; ys += [cy - h / 2, cy + h / 2]
                elif child[0] in ("fp_arc",):
                    pass
            if xs:
                comps.append({"ref": ref, "value": val, "at": list(xf((0, 0))), "rot": rot,
                              "box": [min(xs), min(ys), max(xs), max(ys)]})
        elif node[0] == "segment":
            lay = first(node, "layer")
            if lay and lay[1] == "F.Cu":
                cu.append({"start": xy(first(node, "start")), "end": xy(first(node, "end")),
                           "width": float(first(node, "width")[1]),
                           "net": (first(node, "net")[1] if first(node, "net") else "")})
    return pieces, comps, cu


def chain(pieces, tol=0.05):
    """Join Edge.Cuts pieces into ordered closed loops."""
    def key(p):
        return (round(p[0] / tol), round(p[1] / tol))
    loops, used = [], [False] * len(pieces)
    for i, pc in enumerate(pieces):
        if used[i] or len(pc) < 2:
            continue
        used[i] = True
        loop = list(pc)
        for _ in range(len(pieces) + 2):
            if key(loop[0]) == key(loop[-1]) and len(loop) > 2:
                break
            nxt = None
            for j, q in enumerate(pieces):
                if used[j] or len(q) < 2:
                    continue
                if key(q[0]) == key(loop[-1]):
                    nxt = (j, q[1:]); break
                if key(q[-1]) == key(loop[-1]):
                    nxt = (j, list(reversed(q))[1:]); break
            if nxt is None:
                break
            used[nxt[0]] = True
            loop += nxt[1]
        loops.append(loop)
    loops.sort(key=lambda L: -abs(sum(L[i][0] * L[i + 1][1] - L[i + 1][0] * L[i][1]
                                     for i in range(len(L) - 1))))
    return loops


def main():
    text = open(PCB, encoding="utf-8").read()
    parsed, _ = parse(tokenize(text))
    if len(parsed) == 1 and parsed[0] and parsed[0][0] == "kicad_pcb":
        parsed = parsed[0]
    pieces, comps, cu = collect(parsed)
    loops = chain(pieces)
    allp = [p for pc in pieces for p in pc]
    xs = [p[0] for p in allp]; ys = [p[1] for p in allp]
    out = {"outline_polylines": [[list(p) for p in pc] for pc in pieces],
           "outline": [[list(p) for p in L] for L in loops],
           "bbox": [min(xs), min(ys), max(xs), max(ys)],
           "components": comps, "copper_f": cu}
    dst = os.path.join(HERE, "board_outline.json")
    json.dump(out, open(dst, "w"))
    print(f"edge pieces: {len(pieces)}  loops: {[len(L) for L in loops]}  bbox: "
          f"{out['bbox'][0]:.2f} {out['bbox'][1]:.2f} {out['bbox'][2]:.2f} {out['bbox'][3]:.2f}")
    print(f"components: {len(comps)}  F.Cu segs: {len(cu)}")
    L = loops[0]
    print("outer loop sample:", L[:4], "...", L[-2:])


if __name__ == "__main__":
    main()
