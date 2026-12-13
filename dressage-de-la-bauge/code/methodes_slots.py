"""Methodes 1 (montant provisoire + traineau) et 2 (pont en corniche) : saignees dans la bauge, montants poses dans les saignees ; vue 3/4 + coupe horizontale."""
import math, random
import numpy as np
import croquis_engine as E
from croquis_engine import Layer, render, Cam, box3, cyl, arrow, hull, clip_line_convex, smooth, darker, label, badge, paper_specks

INK, RED, PAPER = E.INK, E.RED, E.PAPER
EARTH = "#c98f58"
EARTH_GRAIN = darker(EARTH, 0.55)
EARTH_SIDE = darker(EARTH, 0.88)
EARTH_TOP = darker(EARTH, 0.94)
EARTH_DARK = darker(EARTH, 0.80)

HT = 480.0            # hauteur du mur montre
HW = 500.0            # le fruit : la terre s'eloigne du plan jusqu'a HW
ZE0, ZE1 = -55.0, -125.0   # z de la face de terre (le plan z = 0 est devant la terre, tangent a rien : les montants y affleurent)
SLOTW, SLOTD = 125.0, 145.0   # saignee : largeur du plateau (125), profondeur 145 sous le plan
SW, STUD_D = 22.5, 145.0
ET = 80.0
ARM_Y1 = (60.0, 90.0)      # bras du traineau (m1), au-dessus du centre du disque
ARM_Y2 = (226.0, 252.0)    # bras du pont (m2), dans la fenetre entre les regles
BODY_TOP = 150.0
RULE_LO, RULE_HI, RULE_H, RULE_T = 140.0, 340.0, 60.0, 14.0


def zE(y):
    return ZE0 + (ZE1 - ZE0) * min(y, HW) / HW


# ---------------------------------------------------------------- elements
def floor_layer(cam, x0, x1, zfront=240.0):
    cv = Layer()
    cv.O("sol")
    pts = [cam.P(x0 - 30, 0, -ET), cam.P(x1 + 30, 0, -ET), cam.P(x1 + 30, 0, zfront), cam.P(x0 - 30, 0, zfront)]
    cv.fill(pts, E.FLOOR, op=0.9, seed=11, amp=2.5)
    cv.line(cam.P(x0 - 30, 0, zfront), cam.P(x1 + 30, 0, zfront), w=2.6, seed=12, amp=2.0, op=0.8)
    cv.line(cam.P(x1 + 30, 0, zfront), cam.P(x1 + 30, 0, -ET), w=2.6, seed=13, amp=2.0, op=0.8)
    r = random.Random(5)
    for i in range(14):
        x = r.uniform(x0, x1 - 40); z = r.uniform(165, 225)
        cv.line(cam.P(x, 0, z), cam.P(x + 34, 0, z - 12), w=2.0, seed=100 + i, amp=0.8, op=0.45, over=0)
    return cv


def grinder_layer(cam, dz, body_top=BODY_TOP):
    """meuleuse seule (disque diamant, capot, tete, corps) ; origine : axe du disque (x = 0, y = 0), face du disque a z = dz."""
    A = Layer()
    A.O("meuleuse")
    ang = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    R = E.DISC_R
    P0 = [cam.P(R * math.cos(a), R * math.sin(a), dz) for a in ang]
    P1 = [cam.P(R * math.cos(a), R * math.sin(a), dz + 25) for a in ang]
    H = hull(P0 + P1)
    A.fill(H, E.GOLD, seed=1100, amp=0.8, reg=(1, 1))
    A.stroke(H, w=3.0, seed=1101, amp=0.8, closed=True)
    A.fill(P1, E.GOLD, seed=1102, amp=0.6, reg=(0, 0))
    A.stroke(P1, w=2.8, seed=1103, amp=0.8, closed=True)
    inner = [cam.P(49 * math.cos(a), 49 * math.sin(a), dz + 25) for a in ang]
    A.fill(inner, "#b7c2cb", seed=1104, amp=0.5, reg=(0, 0))
    A.stroke(inner, w=2.4, seed=1105, amp=0.6, closed=True)
    for j, a in enumerate(np.linspace(0, 2 * math.pi, 24, endpoint=False)):
        A.line(cam.P(50 * math.cos(a), 50 * math.sin(a), dz + 25), cam.P(62 * math.cos(a), 62 * math.sin(a), dz + 25), w=2.4, seed=1106 + j, amp=0.2, op=0.8, over=0)
    arc = np.linspace(0.25, math.pi - 0.25, 20)
    s0 = [cam.P(72 * math.cos(a), 72 * math.sin(a), dz + 25) for a in arc] + [cam.P(52 * math.cos(a), 52 * math.sin(a), dz + 25) for a in arc[::-1]]
    s1 = [cam.P(72 * math.cos(a), 72 * math.sin(a), dz + 52) for a in arc] + [cam.P(52 * math.cos(a), 52 * math.sin(a), dz + 52) for a in arc[::-1]]
    Hc = hull([tuple(q) for q in s0 + s1])
    A.fill(Hc, E.TEAL_D, seed=1120, amp=0.8, reg=(1, 1))
    A.stroke(Hc, w=3.0, seed=1121, amp=0.8, closed=True)
    A.fill(s1, E.TEAL, seed=1122, amp=0.6, reg=(0, 0))
    A.stroke(s1, w=2.6, seed=1123, amp=0.6, closed=True)
    cyl(A, cam, "z", 0, 0, 24, dz + 28, dz + 70, E.TEAL, E.TEAL_L, 1130)
    cyl(A, cam, "y", 0, dz + 46, 24, -4, body_top, E.TEAL, E.TEAL_L, 1140)
    return A


def plumb_big(cam, x, ytop, ybob, z=16.0, seed=800):
    cv = Layer()
    cv.O("aplomb2")
    a, b = cam.P(x, ytop, z), cam.P(x, ybob, z)
    h0, h1 = cam.P(x - 34, ytop, z), cam.P(x + 34, ytop, z)
    cv.line(h0, h1, w=5.0, seed=seed + 1, amp=0.3, over=0)
    cv.line(a, b, w=4.2, seed=seed + 2, amp=0.4, over=0)
    bob3 = [(0, ybob), (-42, ybob - 50), (0, ybob - 150), (42, ybob - 50)]
    bob = [cam.P(x + dx, y, z) for dx, y in bob3]
    cv.fill(bob, RED, op=1.0, seed=seed + 3, amp=0.5, reg=(1.5, 1.2))
    cv.stroke(bob, w=3.6, seed=seed + 4, amp=0.4, closed=True)
    return cv


def stud_layer(cam, cx, y0, y1, z0, z1, seed, cols=None):
    cv = Layer()
    cv.O("montants")
    box3(cv, cam, (cx - SW, cx + SW, y0, y1, z0, z1), cols or (E.WOOD_F, E.WOOD_S, E.WOOD_T), seed, w=3.4)
    r = random.Random(seed)
    for i in range(3):
        yy = r.uniform(y0 + 20, y1 - 200)
        xx = cx + r.uniform(-SW * 0.6, SW * 0.6)
        cv.line(cam.P(xx, yy, z1), cam.P(xx + r.uniform(-3, 3), yy + r.uniform(80, 180), z1), w=1.6, seed=seed + 7 * i, amp=1.2, op=0.45, color="#8a6a2a", over=0)
    return cv


TEMP_COLS = (E.ALU_F, E.ALU_S, E.ALU_T)


# ---------------------------------------------------------------- scene generique
class SlotScene:
    def __init__(self, cam, xmin, xmax, bumps, stones, uid="s"):
        self.cam, self.xmin, self.xmax, self.bumps, self.stones, self.uid = cam, xmin, xmax, bumps, stones, uid
        self.sched = {}
        self.sol = floor_layer(cam, xmin, xmax)
        self.end = self._end()
        self.grain = self._grain()

    def _quad(self, x0, x1, y0, y1, z):
        cam = self.cam
        ys = [y0] + ([HW] if (y0 < HW < y1 and z is zE) else []) + [y1]
        zf = z if callable(z) else (lambda y: z)
        return [cam.P(x0, y, zf(y)) for y in ys] + [cam.P(x1, y, zf(y)) for y in ys[::-1]]

    def _end(self):
        cv, cam = Layer(), self.cam
        cv.O("terre")
        x = self.xmax
        ys = [0.0, HW, HT] if HT > HW else [0.0, HT]
        side = [cam.P(x, y, zE(y)) for y in ys] + [cam.P(x, HT, -ET - 145), cam.P(x, 0, -ET - 145)]
        cv.fill(side, EARTH_SIDE, seed=21, amp=1.4)
        cv.stroke(side, w=3.0, seed=22, amp=0.8, closed=True)
        top = [cam.P(self.xmin, HT, zE(HT)), cam.P(x, HT, zE(HT)), cam.P(x, HT, -ET - 145), cam.P(self.xmin, HT, -ET - 145)]
        cv.fill(top, EARTH_TOP, seed=23, amp=1.0, reg=(1.2, 1.0))
        cv.stroke(top, w=3.0, seed=24, amp=0.8, closed=True)
        return cv

    def _grain(self):
        r = random.Random(9)
        w = self.xmax - self.xmin
        return [(self.xmin + 20 + r.uniform(0, w - 60), r.uniform(15, HT - 15), r.uniform(14, 30), r.uniform(-3, 3)) for _ in range(int(w / 12))]

    # -- face de terre, saignees, hachures
    def layers_terre(self, slots, cut, hatch):
        """slots : liste des x ; cut : {x: ycut} (la saignee est creusee pour y >= ycut) ; hatch : liste des x dont la saignee a creuser est hachuree."""
        cam = self.cam
        L_back, L_face = Layer(), Layer()
        L_back.O("terre"); L_face.O("terre")
        # 1. face complete (donne le contour) ; 2. interieur des saignees creusees ; 3. bandes entre saignees redessinees par-dessus (sans bord)
        q = self._quad(self.xmin, self.xmax, 0.0, HT, zE)
        L_back.fill(q, EARTH, seed=30, amp=1.4, reg=(1.5, 1.2))
        L_back.stroke(q, w=2.8, seed=31, amp=0.9, closed=True, op=0.9)
        for k, xs in enumerate(sorted(slots)):
            yc = cut.get(xs)
            if yc is None or yc >= HT - 1:
                continue
            a, b = xs - SLOTW / 2, xs + SLOTW / 2
            ys = [yc] + ([HW] if yc < HW < HT else []) + [HT]
            fl = [cam.P(a, yc, -SLOTD), cam.P(b, yc, -SLOTD), cam.P(b, HT, -SLOTD), cam.P(a, HT, -SLOTD)]
            wall = [cam.P(a, y, -SLOTD) for y in ys] + [cam.P(a, y, zE(y)) for y in ys[::-1]]
            led = [cam.P(a, yc, -SLOTD), cam.P(b, yc, -SLOTD), cam.P(b, yc, zE(yc)), cam.P(a, yc, zE(yc))]
            opening = [cam.P(a, yc, zE(yc)), cam.P(b, yc, zE(yc)), cam.P(b, HT, zE(HT)), cam.P(a, HT, zE(HT))]
            L_back.fill(opening, EARTH_DARK, op=1.0, seed=40 + k, amp=0.4, reg=(0, 0), edge=False)
            L_back.fill(fl, EARTH_DARK, seed=41 + k, amp=0.6, reg=(0, 0))
            L_back.stroke(fl, w=2.4, seed=42 + k, amp=0.6, closed=True)
            L_back.fill(wall, EARTH_SIDE, seed=43 + k, amp=0.6, reg=(0, 0))
            L_back.stroke(wall, w=2.8, seed=44 + k, amp=0.6, closed=True)
            L_back.fill(led, EARTH_TOP, seed=45 + k, amp=0.5, reg=(0, 0))
            L_back.stroke(led, w=2.6, seed=46 + k, amp=0.5, closed=True)
        # bandes entre saignees (par-dessus, pour cacher le cote droit des fonds) : face pleine hauteur, sans bord
        xs_sorted = sorted(slots)
        edges = [self.xmin] + [v for xs in xs_sorted for v in (xs - SLOTW / 2, xs + SLOTW / 2)] + [self.xmax]
        for i in range(0, len(edges), 2):
            x0, x1 = edges[i], edges[i + 1]
            if x1 - x0 < 2:
                continue
            L_face.fill(self._quad(x0, x1, 0.0, HT, zE), EARTH, seed=50 + i, amp=0.3, reg=(0, 0), edge=False)
        # partie non creusee des saignees (en dessous de ycut)
        for xs in xs_sorted:
            yc = cut.get(xs)
            top = HT if yc is None else min(yc, HT)
            if top > 1:
                L_face.fill(self._quad(xs - SLOTW / 2, xs + SLOTW / 2, 0.0, top, zE), EARTH, seed=60 + int(xs), amp=0.3, reg=(0, 0), edge=False)
        # aretes de la face au bord des saignees creusees
        for xs in xs_sorted:
            yc = cut.get(xs)
            if yc is None or yc >= HT - 1:
                continue
            for xx in (xs - SLOTW / 2, xs + SLOTW / 2):
                pts = [cam.P(xx, y, zE(y)) for y in ([yc] + ([HW] if yc < HW < HT else []) + [HT])]
                L_face.stroke(pts, w=3.0, seed=70 + int(xx), amp=0.7)
            L_face.stroke([cam.P(xs - SLOTW / 2, yc, zE(yc)), cam.P(xs + SLOTW / 2, yc, zE(yc))], w=3.0, seed=80 + int(xs), amp=0.7)
        # grain
        for i, (x, y, dx, dyy) in enumerate(self.grain):
            if any(abs(x - xs) < SLOTW / 2 + 12 and (cut.get(xs) is not None and y >= cut[xs]) for xs in slots):
                continue
            L_face.line(cam.P(x, y, zE(y)), cam.P(x + dx, y + dyy, zE(y)), w=1.8, seed=200 + i, amp=0.7, op=0.28, color=EARTH_GRAIN, over=0)
        # saignees a creuser : hachures rouges sur la face
        L_face.O("saignee_h")
        for xs in hatch:
            yc = cut.get(xs, HT)
            top = min(yc, HT)
            if top < 30:
                continue
            a, b = xs - SLOTW / 2, xs + SLOTW / 2
            poly = [cam.P(a, 0, zE(0)), cam.P(b, 0, zE(0)), cam.P(b, top, zE(top)), cam.P(a, top, zE(top))]
            L_face.stroke(poly, w=3.0, color=RED, seed=90 + int(xs), amp=0.8, closed=True)
            Hn = [tuple(p) for p in hull(poly)]
            sp, th = 12.0, math.radians(52)
            d = np.array([math.cos(th), -math.sin(th)]); nrm = np.array([math.sin(th), math.cos(th)])
            pr = [float(np.dot(nrm, q)) for q in Hn]
            for kk in range(int(math.floor(min(pr) / sp)), int(math.ceil(max(pr) / sp)) + 1):
                c = kk * sp
                qq = clip_line_convex(tuple(nrm * c - d * 3000), tuple(nrm * c + d * 3000), Hn)
                if qq is None or np.hypot(qq[1][0] - qq[0][0], qq[1][1] - qq[0][1]) < 6:
                    continue
                L_face.stroke([qq[0], qq[1]], w=2.4, color=RED, op=0.9, seed=900 + kk, amp=0.8)
        # bosses et cailloux (posees sur la face)
        L_face.O("bosses")
        for i, (cx, cy, rx, ry, h) in enumerate(self.bumps):
            n = 26
            a = np.linspace(0, 2 * math.pi, n, endpoint=False)
            rn = 1 + 0.11 * np.sin(3 * a + i) + 0.07 * np.sin(5 * a + 2 * i)
            zb = zE(cy)
            base = [cam.P(cx + rx * rn[j] * math.cos(a[j]), cy + ry * rn[j] * math.sin(a[j]), zE(cy + ry * rn[j] * math.sin(a[j]))) for j in range(n)]
            top = [cam.P(cx + 0.1 * rx + 0.55 * rx * rn[j] * math.cos(a[j]), cy + 0.55 * ry * rn[j] * math.sin(a[j]), zb + h) for j in range(n)]
            Hh = hull(base + top)
            L_face.fill(Hh, EARTH, seed=700 + i, amp=1.0, reg=(1.6, 1.2))
            L_face.stroke(Hh, w=3.0, seed=740 + i, amp=1.0, closed=True)
            L_face.stroke(top, w=2.0, seed=760 + i, amp=0.8, closed=True, op=0.55, color=EARTH_GRAIN)
        L_face.O("pierres")
        for i, (x, y, r, kd) in enumerate(self.stones):
            a = np.linspace(0, 2 * math.pi, 12, endpoint=False)
            rr = np.array([1 + 0.2 * math.sin(2 * q + i) + 0.12 * math.sin(4 * q + 2 * i) for q in a])
            pts = [cam.P(x + r * 1.15 * rr[j] * math.cos(a[j]), y + r * rr[j] * math.sin(a[j]), zE(y)) for j in range(12)]
            L_face.fill(pts, "#3b4250" if kd == "flint" else "#d6ccb4", op=1, seed=500 + i, amp=0.6, reg=(0.8, 0.6))
            L_face.stroke(pts, w=2.4, seed=520 + i, amp=0.6, closed=True)
        return L_back, L_face


def _grp(o, dx, dy, al=1.0):
    o.append('<g opacity="%.2f" transform="translate(%.1f %.1f)">' % (al, dx, dy))


def scene_svg(sc, st, t=None):
    """st : slots, cut, hatch, studs{x: dy}, temp (xt, alpha), sled (yd, alpha), bridge (yd, ex, alpha), plumb (x, ytop, ybob, alpha), cfg"""
    cam, sched = sc.cam, sc.sched
    cfg = st["cfg"]
    o = []
    R = lambda lay: o.append(render(lay.items, t, sched))
    R(sc.sol); R(sc.end)
    Lb, Lf = sc.layers_terre(st["slots"], st["cut"], st["hatch"])
    R(Lb)
    # meuleuse dans la saignee (derriere la bande de terre qui la longe)
    g = st.get("sled") or st.get("bridge")
    if g is not None:
        xg = cfg["grinder_x"]
        yd, al = (g[0], g[-1])
        ex = g[1] if st.get("bridge") else 0.0
        sx, sy = cam.shift(xg, yd + ex, 0)
        o.append('<g opacity="%.2f" transform="translate(%.1f %.1f)">' % (al, sx, sy))
        R(cfg["grinder"])
        o.append("</g>")
    R(Lf)
    # montants definitifs (dans les saignees), du plus loin (x petit) au plus pres
    for xs in sorted(st["studs"]):
        dy = st["studs"][xs]
        sx, sy = cam.shift(0, dy, 0)
        o.append('<g opacity="%.2f" transform="translate(%.1f %.1f)">' % (st.get("stud_al", {}).get(xs, 1.0), sx, sy))
        R(cfg["stud_layers"][xs])
        o.append("</g>")
    # methode 1 : montant provisoire + equerres, puis traineau
    tmp = st.get("temp")
    if tmp is not None:
        o.append('<g opacity="%.2f">' % tmp)
        R(cfg["brackets"]); R(cfg["temp_stud"])
        o.append("</g>")
    sled = st.get("sled")
    if sled is not None:
        yd, al = sled
        sx, sy = cam.shift(0, yd, 0)
        o.append('<g opacity="%.2f" transform="translate(%.1f %.1f)">' % (al, sx, sy))
        R(cfg["sled"])
        o.append("</g>")
    br = st.get("bridge")
    if br is not None:
        yd, ex, al = br
        sx, sy = cam.shift(0, yd + ex, 0)
        o.append('<g opacity="%.2f" transform="translate(%.1f %.1f)">' % (al, sx, sy))
        R(cfg["bridge_front"])
        o.append("</g>")
    pl = st.get("plumb")
    if pl is not None:
        x, yt, yb, al = pl
        o.append('<g opacity="%.2f">%s</g>' % (al, render(plumb_big(cam, x, yt, yb).items, None, {})))
    return "\n".join(o)


# ---------------------------------------------------------------- coupe horizontale (vue de dessus)
def bump_z(x, y, bumps):
    z = 0.0
    for (cx, cy, rx, ry, h) in bumps:
        rho2 = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
        if rho2 < 1:
            z += h * (1 - rho2) ** 0.6
    return z


def top_view(cv, ox, oy, k, xmin, xmax, bumps, y_cut, slots, cut, studs, cfg_tv, seed=0, ghost_alpha=1.0, label_txt=None, label_pos=None):
    """z vers le haut (spectateur), mur en bas ; plan z = 0 en rouge pointille. cfg_tv : temp (xt, alpha), sled (xt, xs, alpha), bridge (x0, x1, xs, alpha)."""
    X = lambda x: ox + k * x
    Z = lambda z: oy - k * z
    cv.O("plan")
    xs_ = np.arange(xmin, xmax + 1, 4.0)
    zs = []
    for x in xs_:
        z = zE(y_cut) + bump_z(x, y_cut, bumps)
        for sx in slots:
            yc = cut.get(sx)
            if yc is not None and y_cut >= yc and abs(x - sx) <= SLOTW / 2:
                z = -SLOTD
        zs.append(z)
    zs = np.array(zs)
    zb = -SLOTD - 85
    poly = [(X(xmin), Z(zb)), (X(xmax), Z(zb))] + [(X(x), Z(z)) for x, z in zip(xs_[::-1], zs[::-1])]
    cv.fill(poly, EARTH, op=1.0, seed=seed + 1, amp=1.0, reg=(1.2, 1.0))
    for j in range(int((xmax - xmin) / 120)):
        cv.line((X(xmin + 40 + j * 120), Z(zb + 30 + 14 * (j % 2))), (X(xmin + 70 + j * 120), Z(zb + 38 + 14 * (j % 2))), w=1.8, seed=seed + 10 + j, amp=0.5, op=0.28, color=EARTH_GRAIN, over=0)
    cv.stroke([(X(xmin), Z(zb))] + [(X(x), Z(z)) for x, z in zip(xs_, zs)] + [(X(xmax), Z(zb))], w=3.0, seed=seed + 2, amp=0.7)
    # montants definitifs en coupe
    for sx, dy in studs.items():
        if not (dy <= y_cut <= HT + dy):
            continue
        r = [(X(sx - SW), Z(-STUD_D)), (X(sx + SW), Z(-STUD_D)), (X(sx + SW), Z(0)), (X(sx - SW), Z(0))]
        cv.fill(r, E.WOOD_F, op=1.0, seed=seed + 20 + int(sx), amp=0.6, reg=(1, 1))
        cv.stroke(r, w=3.2, seed=seed + 21 + int(sx), amp=0.6, closed=True)
    # le plan
    for j in range(int((xmax - xmin + 60) / 21)):
        x0_ = xmin - 20 + j * 21
        cv.line((X(x0_), Z(0)), (X(x0_ + 11), Z(0)), w=2.4, seed=seed + 300 + j, amp=0.3, op=0.8, color=RED, over=0)
    # outils
    def rect(x0, x1, z0, z1, col, sd, al=1.0, w=2.8):
        r = [(X(x0), Z(z0)), (X(x1), Z(z0)), (X(x1), Z(z1)), (X(x0), Z(z1))]
        if al < 1.0:
            cv.items.append(dict(k="g", a='opacity="%.2f"' % al))
        cv.fill(r, col, op=1.0, seed=seed + sd, amp=0.4, reg=(1, 1))
        cv.stroke(r, w=w, seed=seed + sd + 1, amp=0.4, closed=True)
        if al < 1.0:
            cv.items.append(dict(k="gc"))
    tm = cfg_tv.get("temp")
    if tm is not None:
        xt, al = tm
        zb_ = zE(150)
        rect(xt - 150, xt - SW, zb_ - 12, zb_ + 4, E.SLATE, 400, al)          # equerre : plaque vissee dans la terre
        rect(xt - SW - 9, xt - SW, zb_ - 12, 22, E.SLATE, 410, al)             # aile perpendiculaire au mur
        rect(xt - SW, xt + SW, -45, 100, E.ALU_F, 420, al, 3.2)                # montant provisoire
    sl = cfg_tv.get("sled")
    if sl is not None:
        xt, xs, dz, al = sl
        rect(xt + SW, xt + SW + 12, -35, 112, E.ALU_S, 430, al)                # grande joue (flanc libre)
        rect(xt - SW - 12, xt - SW, 40, 112, E.ALU_S, 440, al)                 # joue courte
        rect(xt - SW - 12, xt + SW + 12, 100, 112, E.ALU_S, 450, al)           # platine sur la tranche avant
        rect(xt + SW + 12, xs + 20, 100, 114, E.ALU_S, 460, al)                # bras
        rect(xs - 20, xs + 20, dz + 60, 114, E.ALU_F, 470, al)                 # tige
        rect(xs - 23, xs + 23, dz + 28, dz + 70, E.TEAL, 480, al)              # tete
        zc = dz + 46
        circ = [(X(xs + 24 * math.cos(a)), Z(zc + 24 * math.sin(a))) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)]
        cv.fill(circ, E.TEAL_L, op=1.0, seed=seed + 490, amp=0.3, reg=(0, 0))
        cv.stroke(circ, w=2.6, seed=seed + 491, amp=0.3, closed=True)
        rect(xs - E.DISC_R, xs + E.DISC_R, dz, dz + 25, E.GOLD, 500, al, 3.0)  # disque diamant
    bg = cfg_tv.get("bridge")
    if bg is not None:
        x0, x1, xs, dz, al = bg
        rect(x0, x1, 0, RULE_T, E.ALU_F, 510, 0.55 * al, 2.6)                  # regles (au-dessus du plan de coupe)
        rect(xs - 105, xs + 105, RULE_T, 2 * RULE_T, E.ALU_F, 520, al)         # traverse de la platine
        rect(xs - 20, xs + 20, dz + 60, 2 * RULE_T, E.ALU_F, 530, al)          # bras
        rect(xs - 23, xs + 23, dz + 28, dz + 70, E.TEAL, 540, al)
        zc = dz + 46
        circ = [(X(xs + 24 * math.cos(a)), Z(zc + 24 * math.sin(a))) for a in np.linspace(0, 2 * math.pi, 18, endpoint=False)]
        cv.fill(circ, E.TEAL_L, op=1.0, seed=seed + 550, amp=0.3, reg=(0, 0))
        cv.stroke(circ, w=2.6, seed=seed + 551, amp=0.3, closed=True)
        rect(xs - E.DISC_R, xs + E.DISC_R, dz, dz + 25, E.GOLD, 560, al, 3.0)
    if label_txt:
        cv.O("plan_txt")
        lp = label_pos or (X(xmin), Z(-SLOTD - 85) + 30)
        cv.text(lp[0], lp[1], label_txt, size=24, anchor="start", color="#6b6558")
