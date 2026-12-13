#!/usr/bin/env python3
"""Style D, croquis anime : dressage de la bauge au pont (traits au feutre a tremblement seede, SVG + rsvg-convert + ffmpeg)."""
import math, random, subprocess, sys, zlib, shutil
from pathlib import Path
import numpy as np


# ---------------------------------------------------------------- palette
PAPER = "#f7f1e1"
INK = "#25242c"
RED = "#d3342a"
GREEN = "#2f8f4e"
PLANE = "#d9aa72"        # terre dressee (plan final)
PLANE_D = "#b98650"
BUMP_SIDE = "#7b4a24"    # bosse, flanc
BUMP_TOP = "#a5622d"     # bosse, dessus
WOOD_F = "#f8e6a6"       # montant, tranche avant
WOOD_S = "#e3b968"       # montant, flanc
WOOD_T = "#fbf0c4"       # montant, dessus
ALU_F = "#b9cddb"
ALU_S = "#8ea7ba"
ALU_T = "#d9e6ef"
SLATE = "#3f5568"
SLATE_L = "#5f7b92"
SLATE_D = "#2a3945"
GOLD = "#e8b52c"
TEAL = "#2f9a94"
TEAL_L = "#58c4bb"
TEAL_D = "#1d6a66"
STEEL = "#2f3a45"
FLOOR = "#e6dfcb"
FONT = "Marker Felt, Comic Sans MS, cursive"
FONT2 = "Chalkboard SE, Comic Sans MS, cursive"

# ---------------------------------------------------------------- geometry (mm)
AZ = math.radians(32)
EL = math.radians(20)
CA, SA, CE, SE = math.cos(AZ), math.sin(AZ), math.cos(EL), math.sin(EL)
HS = 700.0          # hauteur de mur montree
XW = 350.0          # demi-largeur du mur montre
STUD_C = 300.0      # entraxe 600
SW = 22.5           # demi-epaisseur montant (45)
SD = 145.0          # profondeur montant
ET = 80.0          # epaisseur de terre montree derriere le plan
DISC_R = 62.5
RULE_H, RULE_T = 100.0, 18.0
RULE_Z0 = SD
RULE_LO = 162.0     # axe de la regle basse au-dessus du centre du disque (le disque pend sous le pont)
RULE_HI = RULE_LO + 250.0   # entraxe des regles 250
RULE_X = 440.0
YD_START, YD_END = 450.0, 70.0
X_LIM = 205.0       # course laterale du disque (reste a l'ecart des montants)


def crc(*a):
    return zlib.crc32(repr(a).encode()) & 0xFFFFFFFF


class Cam:
    def __init__(s, S, ox, oy):
        s.S, s.ox, s.oy = S, ox, oy

    def P(s, x, y, z):
        xp = x * CA - z * SA
        zp = x * SA + z * CA
        return (s.ox + s.S * xp, s.oy - s.S * (y * CE - zp * SE))

    def shift(s, dx, dy, dz=0.0):
        a, b = s.P(dx, dy, dz), s.P(0, 0, 0)
        return (a[0] - b[0], a[1] - b[1])


# ---------------------------------------------------------------- hand-drawn primitives
class Noise:
    def __init__(s, seed):
        r = random.Random(seed)
        s.k = [r.uniform(0.012, 0.03), r.uniform(0.04, 0.08), r.uniform(0.1, 0.2)]
        s.p = [r.uniform(0, 6.28) for _ in range(3)]
        s.a = [1.0, 0.5, 0.25]

    def __call__(s, x):
        return sum(a * math.sin(k * x + p) for a, k, p in zip(s.a, s.k, s.p)) / 1.75


def wob(pts, seed, amp=1.3, step=6.0, over=0.0):
    pts = np.array(pts, float)
    if len(pts) < 2:
        return pts
    seg = np.hypot(*np.diff(pts, axis=0).T)
    L = seg.sum()
    if L < 1e-6:
        return pts
    cum = np.concatenate([[0], np.cumsum(seg)])
    if over:
        r = random.Random(seed ^ 0x5A5A)
        d0 = (pts[0] - pts[1]); d0 /= (np.hypot(*d0) + 1e-9)
        d1 = (pts[-1] - pts[-2]); d1 /= (np.hypot(*d1) + 1e-9)
        pts = np.vstack([pts[0] + d0 * r.uniform(0, over), pts, pts[-1] + d1 * r.uniform(0, over)])
        seg = np.hypot(*np.diff(pts, axis=0).T)
        L = seg.sum()
        cum = np.concatenate([[0], np.cumsum(seg)])
    n = max(3, int(L / step) + 1)
    s = np.linspace(0, L, n)
    x = np.interp(s, cum, pts[:, 0])
    y = np.interp(s, cum, pts[:, 1])
    dx, dy = np.gradient(x), np.gradient(y)
    nn = np.hypot(dx, dy) + 1e-9
    f = Noise(seed)
    off = np.array([f(si) for si in s]) * amp
    return np.stack([x - dy / nn * off, y + dx / nn * off], 1)


def darker(c, f=0.72):
    c = c.lstrip("#")
    r, g, b = (int(c[i:i + 2], 16) for i in (0, 2, 4))
    return "#%02x%02x%02x" % (int(r * f), int(g * f), int(b * f))


def hull(points):
    pts = sorted(set((round(x, 2), round(y, 2)) for x, y in points))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def clip_line_convex(p0, p1, poly):
    """Coupe le segment p0-p1 par un polygone convexe (sens quelconque). Renvoie (q0,q1) ou None."""
    area = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))
    sgn = 1 if area > 0 else -1
    t0, t1 = 0.0, 1.0
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        ex, ey = b[0] - a[0], b[1] - a[1]
        nx, ny = -ey * sgn, ex * sgn      # normale vers l'interieur
        num = (p0[0] - a[0]) * nx + (p0[1] - a[1]) * ny
        den = dx * nx + dy * ny
        if abs(den) < 1e-12:
            if num < 0:
                return None
            continue
        t = -num / den
        if den > 0:
            t0 = max(t0, t)
        else:
            t1 = min(t1, t)
        if t0 > t1:
            return None
    return (p0[0] + dx * t0, p0[1] + dy * t0), (p0[0] + dx * t1, p0[1] + dy * t1)


def path_d(pts, close=False):
    return "M" + " L".join("%.1f,%.1f" % (x, y) for x, y in pts) + (" Z" if close else "")


def trunc(pts, frac):
    if frac >= 1:
        return pts
    seg = np.hypot(*np.diff(pts, axis=0).T)
    cum = np.concatenate([[0], np.cumsum(seg)])
    tgt = frac * cum[-1]
    k = int(np.searchsorted(cum, tgt))
    if k <= 0:
        return pts[:1]
    p = pts[:k]
    a, b = pts[k - 1], pts[k]
    w = (tgt - cum[k - 1]) / max(cum[k] - cum[k - 1], 1e-9)
    return np.vstack([p, a + (b - a) * w])


class Layer:
    """Liste d'elements dessines (remplissages, traits, textes, groupes) dans l'ordre de peinture."""

    def __init__(s):
        s.items = []
        s.obj = "_"
        s.cache = None

    def O(s, name):
        s.obj = name

    # --- fills (aquarelle : decalage de reperage + liseré fonce)
    def fill(s, pts, color, op=0.95, reg=(2.2, 1.6), seed=0, amp=1.8, edge=True):
        pts = np.array(pts, float)
        closed = np.vstack([pts, pts[:1]])
        w = wob(closed, seed, amp=amp, step=9.0)[:-1] + np.array(reg)
        s.items.append(dict(k="fill", o=s.obj, pts=w, c=color, op=op, edge=edge))

    def stroke(s, pts, w=3.0, color=INK, op=0.92, seed=0, amp=1.2, over=0.0, closed=False):
        pts = np.array(pts, float)
        if closed:
            pts = np.vstack([pts, pts[:1], pts[1:2] if len(pts) > 1 else pts[:1]])
        a = wob(pts, seed, amp=amp, over=over)
        b = wob(pts, seed + 7919, amp=amp * 0.9, over=over * 0.6) + np.array([0.9, -0.7])
        s.items.append(dict(k="stroke", o=s.obj, a=a, b=b, w=w, c=color, op=op))

    def line(s, p0, p1, **kw):
        kw.setdefault("over", 3.0)
        s.stroke([p0, p1], **kw)

    def text(s, x, y, txt, size=30, font=FONT, color=INK, anchor="start", rot=0, op=1.0, weight="normal", halo=False):
        s.items.append(dict(k="text", o=s.obj, x=x, y=y, t=txt, size=size, font=font, c=color, anchor=anchor, rot=rot, op=op, wt=weight, halo=halo))

    def g_open(s, attrs):
        s.items.append(dict(k="g", a=attrs))

    def g_close(s):
        s.items.append(dict(k="gc"))

    def raw(s, svg):
        s.items.append(dict(k="raw", svg=svg))


def render(items, t, sched, scale=1.0):
    """items -> SVG ; t = temps (s) pour le trace progressif, None = tout."""
    # compte des traits par objet pour l'echelonnement
    cnt, idx = {}, {}
    for it in items:
        if it["k"] == "stroke":
            cnt[it["o"]] = cnt.get(it["o"], 0) + 1
    out = []
    for it in items:
        k = it["k"]
        if k == "g":
            out.append("<g %s>" % it["a"]); continue
        if k == "gc":
            out.append("</g>"); continue
        if k == "raw":
            out.append(it["svg"]); continue
        o = it["o"]
        win = sched.get(o) if (t is not None) else None
        if k == "fill":
            a = 1.0
            if win:
                t0, t1 = win
                a = min(1, max(0, (t - (t0 + (t1 - t0) * 0.55)) / max(0.3, (t1 - t0) * 0.6)))
            if a <= 0.01:
                continue
            col = it["c"]
            out.append('<path d="%s" fill="%s" fill-opacity="%.2f" stroke="%s" stroke-opacity="%.2f" stroke-width="2.2" stroke-linejoin="round"/>'
                       % (path_d(it["pts"], True), col, it["op"] * a, darker(col, 0.8), (0.35 * a) if it.get("edge", True) else 0.0))
        elif k == "stroke":
            fr = 1.0
            if win:
                t0, t1 = win
                i = idx.get(o, 0); idx[o] = i + 1
                n = cnt[o]
                st = t0 + (t1 - t0) * 0.62 * i / max(n - 1, 1)
                du = max(0.1, (t1 - t0) * 0.38)
                fr = min(1, max(0, (t - st) / du))
            if fr <= 0:
                continue
            for arr, wmul, omul in ((it["a"], 1.0, 1.0), (it["b"], 0.5, 0.5)):
                p = trunc(arr, fr)
                if len(p) < 2:
                    continue
                out.append('<path d="%s" fill="none" stroke="%s" stroke-opacity="%.2f" stroke-width="%.2f" stroke-linecap="round" stroke-linejoin="round"/>'
                           % (path_d(p), it["c"], it["op"] * omul, it["w"] * wmul))
        elif k == "text":
            a = it["op"]
            if win:
                t0, t1 = win
                a *= min(1, max(0, (t - t0) / max(t1 - t0, 0.1)))
            if a <= 0.01:
                continue
            tr = ' transform="rotate(%.1f %.1f %.1f)"' % (it["rot"], it["x"], it["y"]) if it["rot"] else ""
            txt = it["t"].replace("&", "&amp;")
            out.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="%.1f" font-weight="%s" fill="%s" fill-opacity="%.2f" text-anchor="%s" stroke="%s" stroke-opacity="%.2f" stroke-width="%.1f" stroke-linejoin="round" paint-order="stroke"%s>%s</text>'
                       % (it["x"], it["y"], it["font"], it["size"], it["wt"], it["c"], a, it["anchor"], PAPER, 0.9 * a if it.get("halo") else 0, it["size"] * 0.22, tr, txt))
    return "\n".join(out)


# ---------------------------------------------------------------- 3D helpers
def box3(cv, cam, b, cols, seed, w=3.0, faces="frt", amp=1.1):
    x0, x1, y0, y1, z0, z1 = b
    F = {
        "f": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
        "r": [(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)],
        "t": [(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)],
    }
    col = {"f": cols[0], "r": cols[1], "t": cols[2]}
    for f in faces:
        cv.fill([cam.P(*p) for p in F[f]], col[f], op=1.0, seed=seed + ord(f), amp=1.2, reg=(1.8, 1.4))
    seen = set()
    for f in faces:
        poly = F[f]
        for i in range(4):
            a, c = poly[i], poly[(i + 1) % 4]
            key = tuple(sorted([tuple(round(v, 1) for v in a), tuple(round(v, 1) for v in c)]))
            if key in seen:
                continue
            seen.add(key)
            cv.line(cam.P(*a), cam.P(*c), w=w, seed=seed + crc(key) % 997, amp=amp)


def cyl(cv, cam, kind, c1, c2, r, a0, a1, col, col_top, seed, w=2.8, cap=True):
    """Cylindre d'axe z (kind='z') ou y (kind='y')."""
    ang = np.linspace(0, 2 * math.pi, 30, endpoint=False)
    P0, P1 = [], []
    for a in ang:
        if kind == "z":
            P0.append(cam.P(c1 + r * math.cos(a), c2 + r * math.sin(a), a0))
            P1.append(cam.P(c1 + r * math.cos(a), c2 + r * math.sin(a), a1))
        else:
            P0.append(cam.P(c1 + r * math.cos(a), a0, c2 + r * math.sin(a)))
            P1.append(cam.P(c1 + r * math.cos(a), a1, c2 + r * math.sin(a)))
    H = hull(P0 + P1)
    cv.fill(H, col, seed=seed, amp=0.9, reg=(1.5, 1.2))
    cv.stroke(H, w=w, seed=seed + 1, amp=0.9, closed=True)
    if cap:
        top = P1 if (kind == "z" or a1 > a0) else P0
        cv.fill(top, col_top, seed=seed + 2, amp=0.7, reg=(0, 0))
        cv.stroke(top, w=w * 0.9, seed=seed + 3, amp=0.7, closed=True)


def arrow(cv, p0, p1, seed, w=4.0, color=INK, head=16):
    cv.stroke([p0, p1], w=w, color=color, seed=seed, amp=1.5)
    d = np.array(p1) - np.array(p0)
    d = d / (np.hypot(*d) + 1e-9)
    n = np.array([-d[1], d[0]])
    for sgn in (1, -1):
        q = np.array(p1) - d * head + n * sgn * head * 0.55
        cv.stroke([q, p1], w=w, color=color, seed=seed + 11 + sgn, amp=0.8)


def puff(cv, cx, cy, r, seed):
    a = np.linspace(0, 2 * math.pi, 14, endpoint=False)
    rr = np.array([1 + 0.18 * math.sin(3 * x + seed) for x in a])
    pts = np.stack([cx + r * rr * np.cos(a), cy + r * rr * np.sin(a) * 0.82], 1)
    cv.fill(pts, "#fffaf0", op=0.85, seed=seed, amp=0.8, reg=(0, 0))
    cv.stroke(pts, w=2.2, seed=seed + 3, amp=0.8, closed=True, op=0.7)



def tri_ease(u):
    """0..1 -> 0..1, aller-retour lisse."""
    return u * u * (3 - 2 * u)



def smooth(a, b, x):
    u = min(1, max(0, (x - a) / max(b - a, 1e-9)))
    return u * u * (3 - 2 * u)



def paper_specks(W, H, seed=3):
    r = random.Random(seed)
    o = []
    for i in range(int(W * H / 14000)):
        x, y = r.uniform(0, W), r.uniform(0, H)
        o.append('<circle cx="%.1f" cy="%.1f" r="%.1f" fill="#cdbf9f" fill-opacity="%.2f"/>' % (x, y, r.uniform(0.6, 1.6), r.uniform(0.15, 0.4)))
    return "\n".join(o)


def label(cv, txt, tx, ty, ax, ay, anchor="start", size=34, seed=0, obj="etiq", sx=None, color=INK, wf=0.43):
    cv.O(obj)
    cv.text(tx, ty, txt, size=size, anchor=anchor, color=color)
    wdt = wf * size * len(txt)
    xl = tx if anchor == "start" else (tx - wdt if anchor == "end" else tx - wdt / 2)
    xr = xl + wdt
    cands = [((xl + xr) / 2, ty + 0.28 * size), ((xl + xr) / 2, ty - 0.95 * size), (xl - 8, ty - 0.3 * size), (xr + 8, ty - 0.3 * size)]
    if sx is not None:
        x0, y0 = sx
    else:
        x0, y0 = min(cands, key=lambda c: (c[0] - ax) ** 2 + (c[1] - ay) ** 2)
    mx, my = (x0 + ax) / 2, (y0 + ay) / 2
    nx, ny = -(ay - y0), (ax - x0)
    nn = math.hypot(nx, ny) + 1e-9
    k = 10.0
    cv.stroke([(x0, y0), (mx + nx / nn * k, my + ny / nn * k), (ax, ay)], w=3.0, seed=seed, amp=0.8, color=color)
    d = np.array([ax - mx - nx / nn * k, ay - my - ny / nn * k]); d /= (np.hypot(*d) + 1e-9)
    nrm = np.array([-d[1], d[0]])
    for sg in (1, -1):
        q = np.array([ax, ay]) - d * 13 + nrm * sg * 7
        cv.stroke([q, (ax, ay)], w=2.8, seed=seed + 5 + sg, amp=0.2, color=color)


def badge(cv, x, y, n, seed, size=40):
    cv.O("legende")
    a = np.linspace(0, 2 * math.pi, 20, endpoint=False)
    pts = np.stack([x + size * 0.62 * np.cos(a), y + size * 0.62 * np.sin(a)], 1)
    cv.fill(pts, "#ffe9a8", seed=seed, amp=0.8, reg=(1.5, 1.5))
    cv.stroke(pts, w=3.2, seed=seed + 1, amp=0.9, closed=True)
    cv.text(x, y + size * 0.36, str(n), size=size, anchor="middle")


# ---------------------------------------------------------------- vue de dessus (coupe horizontale)
def rsvg(svg: Path, png: Path, width=None):
    cmd = ["rsvg-convert", str(svg), "-o", str(png)]
    if width:
        cmd += ["-w", str(width)]
    subprocess.run(cmd, check=True)


