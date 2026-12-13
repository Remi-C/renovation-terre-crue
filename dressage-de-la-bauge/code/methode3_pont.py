"""Methode 3 : dresser entre deux montants, le pont (reprise de la v3 retenue) ; scene, coupe verticale, textes FR / EN."""
import math, random
import numpy as np
import croquis_engine as v1

Layer, render, Cam, box3, cyl, arrow, hull, clip_line_convex, smooth = v1.Layer, v1.render, v1.Cam, v1.box3, v1.cyl, v1.arrow, v1.hull, v1.clip_line_convex, v1.smooth
INK, RED, GREEN, PAPER = v1.INK, v1.RED, v1.GREEN, v1.PAPER

EARTH = "#c98f58"          # la bauge : UNE seule couleur, brute ou dressee, en 3/4 comme en coupe
EARTH_GRAIN = v1.darker(EARTH, 0.55)
EARTH_SIDE = v1.darker(EARTH, 0.88)    # epaisseur du mur (bout et dessus) : meme bauge, un peu plus foncee pour l'ombre
EARTH_TOP = v1.darker(EARTH, 0.94)

# ---------------------------------------------------------------- geometrie (mm)
HT = 800.0            # hauteur dessinee : le mur et les montants se terminent par un bord haut dessine (pas de fondu)
HW = 500.0            # hauteur du fruit (au-dessus, la face est deja dans le plan)
FR = 90.0             # fruit exagere : la terre depasse du plan de 90 mm en pied, 0 a HW
XW2 = 277.5           # demi-largeur du vide entre montants : la terre en saillie est dans ce vide
WALLX = 322.5         # bout du mur = face exterieure des montants
SD, SW, STUD_C, ET = 145.0, 22.5, 300.0, 80.0
DISC_R = 62.5
RX = 350.0            # regles du pont : 700 mm, posees sur la tranche avant des deux montants
ROWS = [416.5, 298.5, 180.5, 62.5]   # hauteurs du centre du disque (4 passes, pas 118 < diametre 125)
BANDH = 62.5
XL = 205.0
DROP = 0.35
S_END = 4 + 3 * DROP
RULE_LO, RULE_HI, RULE_H, RULE_T, RULE_Z0 = 140.0, 340.0, 60.0, 14.0, 145.0   # pont reduit : regles 60 x 14, entraxe 200
UPR_X, UPR_W = 95.0, 10.0      # montants de la platine (x, demi-largeur)
BODY_TOP = 290.0               # haut du corps de la meuleuse au-dessus du centre du disque
PL_Y0, PL_Y1 = 226.0, 252.0    # traverse de la platine (au-dessus du centre du disque)

BUMPS2 = [  # cx, cy, rx, ry, h
    (-150, 440, 64, 36, 28), (30, 415, 70, 34, 30), (160, 372, 52, 40, 34),
    (-8, 300, 68, 36, 30), (125, 255, 60, 40, 36), (-170, 240, 56, 42, 30),
    (-20, 190, 66, 36, 28), (-130, 120, 66, 34, 26), (150, 105, 56, 38, 34), (-5, 58, 60, 26, 24),
]


def lean(y):
    return FR * (1 - y / HW) if y < HW else 0.0


# ---------------------------------------------------------------- trajectoire des passes
def sweep_x(k, u):
    e = v1.tri_ease(min(max(u, 0.0), 1.0))
    return (-XL + 2 * XL * e) if k % 2 == 0 else (XL - 2 * XL * e)


def path2(s):
    """etat de la trajectoire : x,y = centre du disque ; k = passe en cours (None si descente) ; done = passes terminees ; xe = bord avant du disque (limite de la terre dressee)."""
    s = min(max(s, 0.0), S_END)
    t = 0.0
    for k in range(4):
        if s < t + 1.0 - 1e-9:
            x = sweep_x(k, s - t)
            xe = min(XW2, x + DISC_R) if k % 2 == 0 else max(-XW2, x - DISC_R)
            return dict(x=x, y=ROWS[k], k=k, done=k, xe=xe)
        t += 1.0
        if k < 3:
            if s < t + DROP:
                v = (s - t) / DROP
                return dict(x=sweep_x(k, 1.0), y=ROWS[k] + (ROWS[k + 1] - ROWS[k]) * v * v * (3 - 2 * v), k=None, done=k + 1, xe=None)
            t += DROP
    return dict(x=sweep_x(3, 1.0), y=ROWS[3], k=None, done=4, xe=None)


def dressed_rects(p):
    if p is None:
        return []
    rects = []
    done = p["done"]
    if done > 0:
        rects.append((-XW2, XW2, ROWS[done - 1] - BANDH, HT))
    if p["k"] is not None:
        k = p["k"]
        ylow = ROWS[k] - BANDH
        ytop = (ROWS[k - 1] - BANDH) if k > 0 else ROWS[0] + BANDH
        xe = p["xe"]
        xa, xb = (-XW2, xe) if k % 2 == 0 else (xe, XW2)
        if xb > xa + 1:
            rects.append((xa, xb, ylow, ytop))
    return rects


def raw_rects(p):
    if p is None:
        return [(-XW2, XW2, 0, HT)]
    done = p["done"]
    if done == 4:
        return []
    if p["k"] is None:
        return [(-XW2, XW2, 0, ROWS[done - 1] - BANDH)]
    k = p["k"]
    ylow = ROWS[k] - BANDH
    ytop = (ROWS[k - 1] - BANDH) if k > 0 else ROWS[0] + BANDH
    xe = p["xe"]
    xa, xb = (-XW2, xe) if k % 2 == 0 else (xe, XW2)
    out = [(-XW2, XW2, 0, ylow)]
    if xa > -XW2 + 1:
        out.append((-XW2, xa, ylow, ytop))
    if xb < XW2 - 1:
        out.append((xb, XW2, ylow, ytop))
    if k == 0:
        out.append((-XW2, XW2, ytop, HT))
    return out


def is_dressed(x, y, p):
    for (x0, x1, y0, y1) in dressed_rects(p):
        if x0 <= x <= x1 and y0 <= y <= y1:
            return True
    return False


def _bump_times():
    S = np.linspace(0, S_END, 6001)
    P = [path2(q) for q in S]
    out = []
    for (cx, cy, rx, ry, h) in BUMPS2:
        t1 = S_END
        for q, pp in zip(S, P):
            if is_dressed(cx, cy, pp):
                t1 = float(q)
                break
        out.append((max(0.0, t1 - 0.16), t1))
    return out


BUMP_T = _bump_times()


def bump_f(s):
    if s is None:
        return [1.0] * len(BUMPS2)
    return [1 - smooth(t0, t1, s) for (t0, t1) in BUMP_T]


def surf_slice(x, y, p, fb):
    if is_dressed(x, y, p):
        return 0.0
    z = lean(y)
    for i, (cx, cy, rx, ry, h) in enumerate(BUMPS2):
        f = fb[i]
        if f < 0.03:
            continue
        sc_ = 0.3 + 0.7 * f
        rho2 = ((x - cx) / (rx * sc_)) ** 2 + ((y - cy) / (ry * sc_)) ** 2
        if rho2 < 1:
            z += h * f * (1 - rho2) ** 0.6
    return z


def _stones():
    r = random.Random(1212)
    S = []
    tries = 0
    while len(S) < 9 and tries < 3000:
        tries += 1
        x, y = r.uniform(-245, 245), r.uniform(25, 470)
        if any(((x - b[0]) / (b[2] * 1.3)) ** 2 + ((y - b[1]) / (b[3] * 1.4)) ** 2 < 1 for b in BUMPS2):
            continue
        if any((x - s[0]) ** 2 + (y - s[1]) ** 2 < 60 ** 2 for s in S):
            continue
        S.append((x, y, r.uniform(9, 15), "flint" if r.random() < 0.5 else "pebble"))
    return S


STONES2 = _stones()


def _grain():
    r = random.Random(9)
    return [(r.uniform(-262, 235), r.uniform(15, 470), r.uniform(14, 30), r.uniform(-3, 3)) for _ in range(46)]


GRAIN = _grain()


def in_rect(x, y, rect):
    return rect[0] <= x <= rect[1] and rect[2] <= y <= rect[3]


# ---------------------------------------------------------------- scene
def _sol_layer(cam):
    cv = Layer()
    cv.O("sol")
    XW, ET_ = 350.0, 80.0
    pts = [cam.P(-XW - 30, 0, -ET_), cam.P(XW + 30, 0, -ET_), cam.P(XW + 30, 0, 240), cam.P(-XW - 30, 0, 240)]
    cv.fill(pts, v1.FLOOR, op=0.9, seed=11, amp=2.5)
    cv.line(cam.P(-XW - 30, 0, 240), cam.P(XW + 30, 0, 240), w=2.6, seed=12, amp=2.0, op=0.8)
    cv.line(cam.P(XW + 30, 0, 240), cam.P(XW + 30, 0, -ET_), w=2.6, seed=13, amp=2.0, op=0.8)
    r = random.Random(5)
    for i in range(16):
        x = r.uniform(-XW, XW - 40); z = r.uniform(165, 225)
        cv.line(cam.P(x, 0, z), cam.P(x + 34, 0, z - 12), w=2.0, seed=100 + i, amp=0.8, op=0.45, over=0)
    return cv


class Scene3:
    """Ordre de peinture (du plus loin au plus pres, profondeur d = x*sin + y*tan(el) + z*cos) :
    sol -> bout du mur -> montant gauche -> fil a plomb -> terre (dressee, marches, brute) -> trace -> bosses/cailloux a gauche du disque
    -> meuleuse (derriere la tranche avant des montants) -> terre brute et bosses a droite du disque -> montant droit
    -> regles du pont (devant les tranches avant) -> platine et montants de platine."""

    def __init__(self, cam, uid="c"):
        self.cam = cam
        self.uid = uid
        self.sched = {}
        self.sol = _sol_layer(cam)
        self.end = self._end()
        self.stud_l = self._stud(-STUD_C, 0)
        self.stud_r = self._stud(STUD_C, 1)
        self.plumb = self._plumb()
        self.plumb_mid = self._plumb_mid()
        self.bridge = self._bridge()

    def _end(self):
        """bout du mur construit sur les aretes reelles de la face (qui penche) : bandes de face sous les montants (meme pente que la face),
        epaisseur du bout (de z = -ET jusqu'a l'arete penchee) et dessus (jusqu'a l'arete haute de la face), sans aucun vide entre eux."""
        cv, cam = Layer(), self.cam
        cv.O("terre")
        for n, (xa, xb) in enumerate(((-WALLX, -XW2), (XW2, WALLX))):
            q = self._quad((xa, xb, 0.0, HT), False)
            cv.fill(q, EARTH, seed=25 + n, amp=1.2, reg=(1.5, 1.2))
            cv.stroke(q, w=2.6, seed=27 + n, amp=0.8, closed=True, op=0.9)
        ys = [0.0, HW, HT]
        side = [cam.P(WALLX, y, lean(y)) for y in ys] + [cam.P(WALLX, HT, -ET), cam.P(WALLX, 0, -ET)]
        cv.fill(side, EARTH_SIDE, seed=21, amp=1.4)
        cv.stroke(side, w=3.0, seed=22, amp=0.8, closed=True)
        top = [cam.P(-WALLX, HT, lean(HT)), cam.P(WALLX, HT, lean(HT)), cam.P(WALLX, HT, -ET), cam.P(-WALLX, HT, -ET)]
        cv.fill(top, EARTH_TOP, seed=23, amp=1.0, reg=(1.2, 1.0))
        cv.stroke(top, w=3.0, seed=24, amp=0.8, closed=True)
        return cv

    # (la methode _quad est definie plus bas, dans la section terre)

    def _stud(self, cx, n):
        cv, cam = Layer(), self.cam
        cv.O("montants")
        box3(cv, cam, (cx - SW, cx + SW, 0, HT, 0, SD), (v1.WOOD_F, v1.WOOD_S, v1.WOOD_T), 300 + 50 * n, w=3.4)
        r = random.Random(40 + n)
        for i in range(4):
            y0 = r.uniform(20, HT - 220)
            xx = cx + r.uniform(-SW * 0.6, SW * 0.6)
            cv.line(cam.P(xx, y0, SD), cam.P(xx + r.uniform(-3, 3), y0 + r.uniform(90, 200), SD), w=1.6, seed=330 + 7 * i + n, amp=1.2, op=0.45, color="#8a6a2a", over=0)
        return cv

    def _plumb(self):
        cv, cam = Layer(), self.cam
        cv.O("aplomb")
        zz = SD + 16
        top = cam.P(-STUD_C, 585, zz)
        bot = cam.P(-STUD_C, 150, zz)
        cv.line((top[0] - 9, top[1]), (top[0] + 9, top[1]), w=3.2, seed=701, amp=0.3, over=0)
        cv.line(top, bot, w=2.2, seed=702, amp=0.4, over=0)
        bob = [(bot[0], bot[1]), (bot[0] - 9, bot[1] + 8), (bot[0], bot[1] + 34), (bot[0] + 9, bot[1] + 8)]
        cv.fill(bob, RED, op=1.0, seed=703, amp=0.4, reg=(0, 0))
        cv.stroke(bob, w=2.4, seed=704, amp=0.3, closed=True)
        self.plumb_anchor = (top[0], (top[1] + bot[1]) / 2)
        self.plumb_high = (top[0], top[1] + 45)
        return cv

    def _plumb_mid(self):
        """grand fil a plomb au milieu du mur dresse, devant la face (z = 16), entre les montants : montre que la face est d'aplomb."""
        cv, cam = Layer(), self.cam
        cv.O("aplomb2")
        zz = 16.0
        ytop, ybob = 760.0, 150.0
        a, b = cam.P(0, ytop, zz), cam.P(0, ybob, zz)
        h0, h1 = cam.P(-34, ytop, zz), cam.P(34, ytop, zz)
        cv.line(h0, h1, w=5.0, seed=801, amp=0.3, over=0)                # crochet
        cv.line(a, b, w=4.2, seed=802, amp=0.4, over=0)                  # fil
        bob3 = [(0, ybob), (-42, ybob - 50), (0, ybob - 150), (42, ybob - 50)]
        bob = [cam.P(x, y, zz) for x, y in bob3]
        cv.fill(bob, RED, op=1.0, seed=803, amp=0.5, reg=(1.5, 1.2))
        cv.stroke(bob, w=3.6, seed=804, amp=0.4, closed=True)
        return cv

    def _bridge(self):
        cam = self.cam
        A, R, B = Layer(), Layer(), Layer()
        A.O("meuleuse")
        ang = np.linspace(0, 2 * math.pi, 40, endpoint=False)
        P0 = [cam.P(DISC_R * math.cos(a), DISC_R * math.sin(a), 0) for a in ang]
        P1 = [cam.P(DISC_R * math.cos(a), DISC_R * math.sin(a), 25) for a in ang]
        H = hull(P0 + P1)
        A.fill(H, v1.GOLD, seed=1100, amp=0.8, reg=(1, 1))
        A.stroke(H, w=3.0, seed=1101, amp=0.8, closed=True)
        A.fill(P1, v1.GOLD, seed=1102, amp=0.6, reg=(0, 0))
        A.stroke(P1, w=2.8, seed=1103, amp=0.8, closed=True)
        inner = [cam.P(49 * math.cos(a), 49 * math.sin(a), 25) for a in ang]
        A.fill(inner, "#b7c2cb", seed=1104, amp=0.5, reg=(0, 0))
        A.stroke(inner, w=2.4, seed=1105, amp=0.6, closed=True)
        for j, a in enumerate(np.linspace(0, 2 * math.pi, 24, endpoint=False)):
            A.line(cam.P(50 * math.cos(a), 50 * math.sin(a), 25), cam.P(62 * math.cos(a), 62 * math.sin(a), 25), w=2.4, seed=1106 + j, amp=0.2, op=0.8, over=0)
        arc = np.linspace(0.25, math.pi - 0.25, 20)
        semi0 = [cam.P(72 * math.cos(a), 72 * math.sin(a), 25) for a in arc] + [cam.P(52 * math.cos(a), 52 * math.sin(a), 25) for a in arc[::-1]]
        semi1 = [cam.P(72 * math.cos(a), 72 * math.sin(a), 52) for a in arc] + [cam.P(52 * math.cos(a), 52 * math.sin(a), 52) for a in arc[::-1]]
        Hc = hull([tuple(q) for q in semi0 + semi1])
        A.fill(Hc, v1.TEAL_D, seed=1120, amp=0.8, reg=(1, 1))
        A.stroke(Hc, w=3.0, seed=1121, amp=0.8, closed=True)
        A.fill(semi1, v1.TEAL, seed=1122, amp=0.6, reg=(0, 0))
        A.stroke(semi1, w=2.6, seed=1123, amp=0.6, closed=True)
        cyl(A, cam, "z", 0, 0, 24, 28, 70, v1.TEAL, v1.TEAL_L, 1130)
        cyl(A, cam, "y", 0, 46, 24, -4, BODY_TOP, v1.TEAL, v1.TEAL_L, 1140)
        cyl(A, cam, "y", 0, 46, 26, 120, 200, v1.TEAL_D, v1.TEAL, 1150, cap=False)
        box3(A, cam, (-20, 20, PL_Y0 + 2, PL_Y1 - 2, 60, RULE_Z0 + RULE_T), (v1.ALU_F, v1.ALU_S, v1.ALU_T), 1170, w=2.6)
        R.O("pont")
        for n, cy in enumerate((RULE_HI, RULE_LO)):
            box3(R, cam, (-RX, RX, cy - RULE_H / 2, cy + RULE_H / 2, RULE_Z0, RULE_Z0 + RULE_T), (v1.ALU_F, v1.ALU_S, v1.ALU_T), 1200 + 40 * n, w=3.2)
            for i in range(1, 10):
                xx = -RX + 2 * RX * i / 10
                R.line(cam.P(xx, cy + RULE_H / 2, RULE_Z0 + RULE_T), cam.P(xx, cy + RULE_H / 2 - (11 if i % 2 else 7), RULE_Z0 + RULE_T), w=1.6, seed=1250 + i + 20 * n, amp=0.3, op=0.65, over=0)
        R.O("fleche_d")
        ax_ = cam.P(-RX + 14, RULE_LO - 70, RULE_Z0 + 7)
        arrow(R, (ax_[0], ax_[1] + 24), (ax_[0], ax_[1] + 150), 1290, w=7, color=RED, head=26)
        B.O("pont")
        zf0, zf1 = RULE_Z0 + RULE_T, RULE_Z0 + 2 * RULE_T
        for n, sx in enumerate((-UPR_X, UPR_X)):
            box3(B, cam, (sx - UPR_W, sx + UPR_W, RULE_LO - RULE_H / 2, RULE_HI + RULE_H / 2, zf0, zf1), (v1.ALU_F, v1.ALU_S, v1.ALU_T), 1300 + 20 * n, w=2.8)
        box3(B, cam, (-UPR_X - UPR_W, UPR_X + UPR_W, PL_Y0, PL_Y1, zf0, zf1), (v1.ALU_F, v1.ALU_S, v1.ALU_T), 1340, w=2.8)
        B.O("fleche_h")
        a0 = cam.P(-UPR_X - 5, (PL_Y0 + PL_Y1) / 2, 200); a1 = cam.P(UPR_X + 5, (PL_Y0 + PL_Y1) / 2, 200)
        arrow(B, a0, a1, 1350, w=5, color=RED, head=16); arrow(B, a1, a0, 1352, w=5, color=RED, head=16)
        return A, R, B

    # -- terre ---------------------------------------------------------------
    def _quad(self, rect, dressed):
        cam = self.cam
        x0, x1, y0, y1 = rect
        ys = [y0] + ([HW] if (y0 < HW < y1 and not dressed) else []) + [y1]
        zf = (lambda y: 0.0) if dressed else lean
        left = [cam.P(x0, y, zf(y)) for y in ys]
        right = [cam.P(x1, y, zf(y)) for y in ys]
        return left + right[::-1]

    def layers_terre(self, p):
        """(avant la meuleuse, apres la meuleuse) : la partie brute a droite du disque (sur son rayon visuel) passe devant."""
        cam = self.cam
        L1, L2 = Layer(), Layer()
        L1.O("terre"); L2.O("terre")
        dr, rr = dressed_rects(p), raw_rects(p)
        right_piece = None
        if p is not None and p["k"] is not None and p["k"] % 2 == 0:
            right_piece = p["xe"]
        def lay_of(r):
            return L2 if (right_piece is not None and abs(r[0] - right_piece) < 1e-6 and abs(r[1] - XW2) < 1e-6 and r[2] > 0) else L1
        for i, r in enumerate(dr):
            q = self._quad(r, True)
            L1.fill(q, EARTH, seed=30 + i, amp=1.4, reg=(1.5, 1.2))
            L1.stroke(q, w=2.6, seed=40 + i, amp=0.9, closed=True, op=0.9)
        for r in rr:
            x0, x1, y0, y1 = r
            lay = lay_of(r)
            for d in dr:
                if abs(d[2] - y1) < 1e-6:
                    a, b = max(x0, d[0]), min(x1, d[1])
                    zl = lean(y1)
                    if b > a + 1 and zl > 0.5:
                        q = [cam.P(a, y1, 0), cam.P(b, y1, 0), cam.P(b, y1, zl), cam.P(a, y1, zl)]
                        lay.fill(q, EARTH, seed=60 + int(a), amp=0.5, reg=(0, 0))
                        lay.stroke(q, w=2.4, seed=61 + int(a), amp=0.5, closed=True)
                if abs(d[0] - x1) < 1e-6:
                    a, b = max(y0, d[2]), min(y1, d[3])
                    if b > a + 1:
                        q = [cam.P(x1, a, 0), cam.P(x1, b, 0), cam.P(x1, b, lean(b)), cam.P(x1, a, lean(a))]
                        lay.fill(q, EARTH, seed=70 + int(a), amp=0.5, reg=(0, 0))
                        lay.stroke(q, w=2.4, seed=71 + int(a), amp=0.5, closed=True)
        for i, r in enumerate(rr):
            lay = lay_of(r)
            q = self._quad(r, False)
            lay.fill(q, EARTH, seed=80 + i, amp=1.4, reg=(1.5, 1.2))
            lay.stroke(q, w=2.6, seed=90 + i, amp=0.9, closed=True, op=0.9)
        # grain : meme texture partout, brute ou dressee
        for i, (x, y, dx, dyy) in enumerate(GRAIN):
            home = None
            for r in rr:
                if in_rect(x, y, (r[0], r[1], r[2], r[3])):
                    home = r
                    break
            if home is None:
                lay, z = L1, 0.0
            else:
                lay, z = lay_of(home), lean(y)
            lay.line(cam.P(x, y, z), cam.P(x + dx, y + dyy, z), w=1.8, seed=200 + i, amp=0.7, op=0.28, color=EARTH_GRAIN, over=0)
        return L1, L2

    def layers_pierres(self, p, xc):
        cam = self.cam
        A, B = Layer(), Layer()
        A.O("pierres"); B.O("pierres")
        for i, (x, y, r, kd) in enumerate(STONES2):
            dres = is_dressed(x, y, p)
            z = 0.0 if dres else lean(y)
            a = np.linspace(0, 2 * math.pi, 12, endpoint=False)
            rr = np.array([1 + 0.2 * math.sin(2 * q + i) + 0.12 * math.sin(4 * q + 2 * i) for q in a])
            pts = [cam.P(x + r * 1.15 * rr[j] * math.cos(a[j]), y + r * rr[j] * math.sin(a[j]), z) for j in range(12)]
            lay = B if (xc is not None and not dres and x > xc - 30) else A
            col = "#3b4250" if kd == "flint" else "#d6ccb4"
            lay.fill(pts, col, op=1, seed=500 + i, amp=0.6, reg=(0.8, 0.6))
            lay.stroke(pts, w=2.4 if not dres else 1.6, seed=520 + i, amp=0.6, closed=True, op=1.0 if not dres else 0.55)
        return A, B

    def layers_bosses(self, p, fb, xc):
        cam = self.cam
        A, B = Layer(), Layer()
        A.O("bosses"); B.O("bosses")
        for i in sorted(range(len(BUMPS2)), key=lambda i: -BUMPS2[i][1]):
            cx, cy, rx, ry, h = BUMPS2[i]
            f = fb[i]
            if f < 0.03:
                continue
            lay = B if (xc is not None and cx > xc - 30) else A
            s = 0.3 + 0.7 * f
            n = 26
            a = np.linspace(0, 2 * math.pi, n, endpoint=False)
            rn = 1 + 0.11 * np.sin(3 * a + i) + 0.07 * np.sin(5 * a + 2 * i)
            zb = lean(cy)
            base = [cam.P(cx + rx * s * rn[j] * math.cos(a[j]), cy + ry * s * rn[j] * math.sin(a[j]), lean(cy + ry * s * rn[j] * math.sin(a[j]))) for j in range(n)]
            top = [cam.P(cx + 0.1 * rx * s + 0.55 * rx * s * rn[j] * math.cos(a[j]), cy + 0.55 * ry * s * rn[j] * math.sin(a[j]), zb + h * f) for j in range(n)]
            H = hull(base + top)
            lay.fill(H, EARTH, seed=700 + i, amp=1.0, reg=(1.6, 1.2))
            lay.stroke(H, w=3.0, seed=740 + i, amp=1.0, closed=True)
            lay.stroke(top, w=2.0, seed=760 + i, amp=0.8, closed=True, op=0.55, color=EARTH_GRAIN)
            sp, th = 11.0, math.radians(52)
            d = np.array([math.cos(th), -math.sin(th)]); nrm = np.array([math.sin(th), math.cos(th)])
            pr = [float(np.dot(nrm, q)) for q in H]
            Hn = [tuple(q) for q in H]
            for k in range(int(math.floor(min(pr) / sp)), int(math.ceil(max(pr) / sp)) + 1):
                c = k * sp
                q = clip_line_convex(tuple(nrm * c - d * 6000), tuple(nrm * c + d * 6000), Hn)
                if q is None or np.hypot(q[1][0] - q[0][0], q[1][1] - q[0][1]) < 6:
                    continue
                lay.stroke([q[0], q[1]], w=2.4, color=RED, op=0.9, seed=900 + k, amp=0.8)
        return A, B

    def layer_trail(self, s):
        cv, cam = Layer(), self.cam
        cv.O("trace")
        if s is None or s <= 0.02:
            return cv
        ss = np.arange(0, s, 0.02)
        pts = [cam.P(path2(q)["x"], path2(q)["y"], 0.0) for q in list(ss) + [s]]
        for i in range(0, len(pts) - 3, 4):
            cv.stroke([pts[i], pts[i + 1], pts[i + 2], pts[i + 3]], w=4.0, color=RED, op=0.9, seed=3000 + i, amp=0.3)
        return cv


def scene_svg3(sc, p, s, t, W, H, bridge=None, arrows=(), trail=True, plumb=True, fade=70):
    """bridge = (xc, yd, extra_dy, alpha) ou None."""
    cam = sc.cam
    sched = sc.sched
    o = []
    o.append("<g>")
    fb = bump_f(s)
    xc = bridge[0] if bridge else None
    T1, T2 = sc.layers_terre(p)
    S1, S2 = sc.layers_pierres(p, xc)
    B1, B2 = sc.layers_bosses(p, fb, xc)
    R = lambda lay: o.append(render(lay.items, t, sched))
    R(sc.sol); R(sc.end)
    R(sc.stud_l)
    if plumb:
        R(sc.plumb)
    R(T1); R(S1)
    if trail and s is not None:
        R(sc.layer_trail(s))
    R(B1)
    A, Rr, Bf = sc.bridge
    if bridge:
        xcb, yd, ex, al = bridge
        sx, sy = cam.shift(0, yd + ex, 0)
        cx, cy = cam.shift(xcb, 0, 0)
        o.append('<g opacity="%.2f" transform="translate(%.1f %.1f)">' % (al, sx, sy))
        o.append('<g transform="translate(%.1f %.1f)">' % (cx, cy))
        R(A)
        o.append("</g></g>")
    R(T2); R(S2); R(B2)
    R(sc.stud_r)
    if bridge:
        flt = lambda items, bad: [it for it in items if it.get("o") not in bad]
        bad_r = {"fleche_d"} - set(arrows)
        bad_b = {"fleche_h"} - set(arrows)
        o.append('<g opacity="%.2f" transform="translate(%.1f %.1f)">' % (al, sx, sy))
        o.append(render(flt(Rr.items, bad_r), t, sched))
        o.append('<g transform="translate(%.1f %.1f)">' % (cx, cy))
        o.append(render(flt(Bf.items, bad_b), t, sched))
        o.append("</g></g>")
    o.append("</g>")
    return "\n".join(o)


# ---------------------------------------------------------------- profil (coupe verticale)
def profile(cv, ox, oy, k, p, s, xcut, hp=640.0, bridge=None, seed=0, uid="p", ring=False):
    """coupe verticale a x = xcut : z vers la droite (spectateur), y vers le haut. Ordre : montant (derriere) -> terre coupee -> a enlever -> pont -> plan."""
    X = lambda z: ox + k * z
    Y = lambda y: oy - k * y
    fb = bump_f(s)
    ys = np.arange(0, hp + 1, 4.0)
    zs = np.array([surf_slice(xcut, y, p, fb) for y in ys])
    cv.O("profil")
    cv.items.append(dict(k="g", a='clip-path="url(#clip%s)"' % uid))
    st = [(X(0), Y(0)), (X(SD), Y(0)), (X(SD), Y(hp)), (X(0), Y(hp))]
    cv.fill(st, v1.WOOD_F, op=1.0, seed=seed + 1, amp=0.8, reg=(1, 1))
    cv.stroke(st, w=3.2, seed=seed + 2, amp=0.6, closed=True)
    for q in range(3):
        cv.line((X(30 + q * 40), Y(20)), (X(31 + q * 40), Y(hp - 30)), w=1.4, seed=seed + 5 + q, amp=1.2, op=0.35, color="#8a6a2a", over=0)
    ep = [(X(-115), Y(0))] + [(X(z), Y(y)) for y, z in zip(ys, zs)] + [(X(-115), Y(hp))]
    cv.fill(ep, EARTH, op=1.0, seed=seed + 10, amp=0.9, reg=(1, 1))
    for j in range(8):
        cv.line((X(-100 + (j % 2) * 20), Y(40 + j * 75)), (X(-70 + (j % 2) * 20), Y(52 + j * 75)), w=1.8, seed=seed + 20 + j, amp=0.5, op=0.28, color=EARTH_GRAIN, over=0)
    # a enlever : meme bauge, seulement hachuree en rouge
    run, runs = [], []
    for y, z in zip(ys, zs):
        if z > 0.6:
            run.append((y, z))
        elif run:
            runs.append(run); run = []
    if run:
        runs.append(run)
    for ri, rn in enumerate(runs):
        poly = [(X(0), Y(rn[0][0]))] + [(X(z), Y(y)) for y, z in rn] + [(X(0), Y(rn[-1][0]))]
        cv.fill(poly, EARTH, op=1.0, seed=seed + 40 + ri, amp=0.5, reg=(0, 0))
        Hn = [tuple(q) for q in poly]
        th = math.radians(52)
        d = np.array([math.cos(th), -math.sin(th)]); nrm = np.array([math.sin(th), math.cos(th)])
        pr = [float(np.dot(nrm, np.array(q))) for q in Hn]
        for kk in range(int(math.floor(min(pr) / 8.0)), int(math.ceil(max(pr) / 8.0)) + 1):
            c = kk * 8.0
            for (a_, b_) in _clip_nonconvex(tuple(nrm * c - d * 2000), tuple(nrm * c + d * 2000), Hn):
                if math.hypot(b_[0] - a_[0], b_[1] - a_[1]) > 4:
                    cv.stroke([a_, b_], w=2.0, color=RED, op=0.9, seed=seed + 100 + kk, amp=0.4)
    cv.stroke([(X(-115), Y(0))] + [(X(z), Y(y)) for y, z in zip(ys, zs)] + [(X(-115), Y(hp))], w=3.2, seed=seed + 60, amp=0.7)
    if bridge is not None:
        xc, yd = bridge
        def rect(z0, z1, y0, y1, col, sd):
            r_ = [(X(z0), Y(y0)), (X(z1), Y(y0)), (X(z1), Y(y1)), (X(z0), Y(y1))]
            cv.fill(r_, col, op=1.0, seed=seed + sd, amp=0.4, reg=(1, 1))
            cv.stroke(r_, w=2.8, seed=seed + sd + 1, amp=0.4, closed=True)
        # du plus loin au plus pres : arm/corps/tete/disque (derriere), puis regles et platine (devant)
        rect(22, 70, yd - 4, yd + BODY_TOP, v1.TEAL, 220)
        rect(28, 70, yd - 24, yd + 24, v1.TEAL, 230)
        rect(60, RULE_Z0 + RULE_T, yd + PL_Y0 + 2, yd + PL_Y1 - 2, v1.ALU_F, 210)
        rect(0, 25, yd - DISC_R, yd + DISC_R, v1.GOLD, 240)
        for cy in (RULE_LO, RULE_HI):
            rect(RULE_Z0, RULE_Z0 + RULE_T, yd + cy - RULE_H / 2, yd + cy + RULE_H / 2, v1.ALU_F, 120 + int(cy))
        rect(RULE_Z0 + RULE_T, RULE_Z0 + 2 * RULE_T, yd + PL_Y0, yd + PL_Y1, v1.ALU_F, 200)
        if ring:
            cx_, cy_ = X(12), Y(yd - 5)
            a = np.linspace(0, 2 * math.pi, 24)
            rr_ = k * 105
            cv.stroke([(cx_ + rr_ * math.cos(q), cy_ + rr_ * math.sin(q)) for q in a], w=4.5, color=RED, op=0.95, seed=seed + 300, amp=1.5)
    cv.O("profil_plan")
    for j in range(int((hp + 40) / 22)):
        y0 = -18 + j * 22
        cv.line((X(0), Y(y0)), (X(0), Y(y0 + 11)), w=2.8, seed=seed + 400 + j, amp=0.2, op=0.95, color=RED, over=0)
    cv.items.append(dict(k="gc"))
    cv.O("profil_plan")
    bob = [(X(0), Y(-10)), (X(0) - 9, Y(-10) + 12), (X(0), Y(-10) + 38), (X(0) + 9, Y(-10) + 12)]
    cv.fill(bob, RED, op=1.0, seed=seed + 500, amp=0.3, reg=(0, 0))
    cv.stroke(bob, w=2.4, seed=seed + 501, amp=0.3, closed=True)


def _clip_nonconvex(p0, p1, poly):
    ts = []
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        ex, ey = b[0] - a[0], b[1] - a[1]
        den = dx * ey - dy * ex
        if abs(den) < 1e-9:
            continue
        t = ((a[0] - p0[0]) * ey - (a[1] - p0[1]) * ex) / den
        u = ((a[0] - p0[0]) * dy - (a[1] - p0[1]) * dx) / den
        if 0 <= u < 1 and 0 <= t <= 1:
            ts.append(t)
    ts.sort()
    return [((p0[0] + dx * ts[i], p0[1] + dy * ts[i]), (p0[0] + dx * ts[i + 1], p0[1] + dy * ts[i + 1])) for i in range(0, len(ts) - 1, 2)]


def clip_def(uid, x0, y0, x1, y1):
    return '<clipPath id="clip%s"><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f"/></clipPath>' % (uid, x0, y0, x1 - x0, y1 - y0)


def ext2():
    c = Cam(1.0, 0, 0)
    pts = []
    for x in (-380, 380):
        for z in (-ET, 240):
            pts.append(c.P(x, 0, z))
    for x in (-WALLX, WALLX):
        pts.append(c.P(x, HT, 0)); pts.append(c.P(x, HT, -ET))
    for x in (-RX, RX):
        pts += [c.P(x, 100, RULE_Z0 + 40), c.P(x, 600, RULE_Z0)]
    xs = [q[0] for q in pts]; ys = [q[1] for q in pts]
    return min(xs), max(xs), min(ys), max(ys)




TEXT = {
    "fr": dict(title="Dresser entre deux montants : le pont", foot="Idée, pas encore essayée — votre avis ?",
               caps=[("La terre n'est ni d'aplomb ni plate.", "On pose des montants d'aplomb."),
                     ("Le pont roule sur les montants :", "la meuleuse meule", "toujours au même plan."),
                     ("Des va-et-vient :", "toute la surface, vite."),
                     ("D'aplomb et plat.",)],
               lab1=("montant", "d'aplomb"), lab1_anim="montant d'aplomb", bridge="pont", grd="meuleuse"),
    "en": dict(title="Dressing between two studs: the bridge", foot="An idea, not tried yet — what do you think?",
               caps=[("The earth is neither plumb nor flat.", "Studs are set plumb."),
                     ("The bridge rides on the studs:", "the grinder always cuts", "to the same plane."),
                     ("Back and forth:", "the whole surface, fast."),
                     ("Plumb and flat.",)],
               lab1=("plumb", "stud"), lab1_anim="plumb stud", bridge="bridge", grd="grinder"),
}


# ================================================================= IMAGE FIXE : quatre temps
def build_static(lang, svg_path):
    T = TEXT[lang]
    W, Hh = 2400, 1540
    x0, x1, y0, y1 = ext2()
    S = 495.0 / (x1 - x0)
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (W, Hh, W, Hh)]
    parts.append('<rect width="%d" height="%d" fill="%s"/>' % (W, Hh, PAPER))
    parts.append(v1.paper_specks(W, Hh))
    tl = Layer(); tl.O("t")
    tl.text(W / 2, 92, T["title"], size=72, anchor="middle")
    ul = 0.5 * len(T["title"]) * 33
    tl.stroke([(W / 2 - ul / 2, 118), (W / 2 - ul / 6, 124), (W / 2 + ul / 5, 116), (W / 2 + ul / 2, 122)], w=4, seed=77, amp=2.0, op=0.6, color=RED)
    parts.append(render(tl.items, None, {}))
    states = {
        0: dict(s=None, bridge=False, trail=False, arrows=(), plumb=True),
        1: dict(s=2.72, bridge=True, trail=False, arrows=("fleche_d",), plumb=False),
        2: dict(s=4.55, bridge=True, trail=True, arrows=("fleche_h",), plumb=False),
        3: dict(s=S_END, bridge=False, trail=False, arrows=(), plumb=False),
    }
    for k in range(4):
        cx0 = 600 * k
        st = states[k]
        s = st["s"]
        p = None if s is None else path2(s)
        ox = cx0 + 335 - S * (x0 + x1) / 2
        oy = 835 - S * y1
        cam = Cam(S, ox, oy)
        sc = Scene3(cam, uid="q%d" % k)
        br = (p["x"], p["y"], 0.0, 1.0) if st["bridge"] else None
        parts.append(scene_svg3(sc, p, s, None, W, Hh, bridge=br, arrows=st["arrows"], trail=st["trail"], plumb=st["plumb"]))
        if k == 3:
            parts.append(render(sc.plumb_mid.items, None, {}))
        kk = 0.6
        pox = cx0 + 300 - kk * 70
        poy = 1285
        uid = "pp%d" % k
        parts.append("<defs>%s</defs>" % clip_def(uid, cx0 + 20, poy - kk * 700, cx0 + 580, poy + 60))
        pv = Layer()
        xcut = p["x"] if (p is not None and st["bridge"]) else 0.0
        profile(pv, pox, poy, kk, p, s, xcut, hp=680, bridge=(p["x"], p["y"]) if st["bridge"] else None, seed=7000 + 600 * k, uid=uid, ring=(k == 1))
        parts.append(render(pv.items, None, {}))
        ov = Layer(); ov.O("ov")
        if k == 0:
            ov.text(cx0 + 6, sc.plumb_high[1] - 14, T["lab1"][0], size=34)
            v1.label(ov, T["lab1"][1], cx0 + 6, sc.plumb_high[1] + 22, *sc.plumb_high, anchor="start", seed=2001, size=34)
        if k == 1:
            xc, yd = p["x"], p["y"]
            la = cam.P(-RX + 18, yd + RULE_HI, RULE_Z0 + RULE_T)
            lb = cam.P(xc - DISC_R + 4, yd - 6, 25)
            v1.label(ov, T["bridge"], cx0 + 6, la[1] + 12, *la, anchor="start", seed=2011, size=34)
            v1.label(ov, T["grd"], cx0 + 6, lb[1] + 12, *lb, anchor="start", seed=2012, size=34)
        parts.append(render(ov.items, None, {}))
        cl = Layer()
        v1.badge(cl, cx0 + 44, 1362, k + 1, 3000 + k)
        cl.O("legende")
        for li, tx in enumerate(T["caps"][k]):
            cl.text(cx0 + 84, 1354 + 36 * li, tx, size=29, font=v1.FONT2)
        parts.append(render(cl.items, None, {}))
    fl = Layer()
    for k in range(3):
        x = 600 * (k + 1)
        v1.arrow(fl, (x - 22, 560), (x + 14, 560), 4000 + k, w=5, head=18)
    parts.append(render(fl.items, None, {}))
    pied = Layer(); pied.O("pied")
    pied.text(W / 2, 1490, T["foot"], size=42, font=v1.FONT2, anchor="middle")
    parts.append(render(pied.items, None, {}))
    parts.append("</svg>")
    svg_path.write_text("\n".join(parts), encoding="utf-8")


# ================================================================= ANIMATION
TOTAL = 12.6
CW, CH = 1600, 1000
T_BRIDGE = (2.8, 3.7)
T_SLOW = (4.6, 7.4)
T_PAUSE = (7.4, 8.8)
T_FAST = (8.8, 9.8)
T_LIFT = (9.8, 10.4)
T_PLUMB = (10.4, 11.0)
T_FADE = (12.2, 12.6)
S_PAUSE = 3.2


def s_of_t(t):
    if t < T_SLOW[0]:
        return 0.0
    if t < T_SLOW[1]:
        return S_PAUSE * (t - T_SLOW[0]) / (T_SLOW[1] - T_SLOW[0])
    if t < T_PAUSE[1]:
        return S_PAUSE
    if t < T_FAST[1]:
        return S_PAUSE + (S_END - S_PAUSE) * (t - T_FAST[0]) / (T_FAST[1] - T_FAST[0])
    return S_END


def anim_sched():
    return {
        "sol": (0.0, 0.5), "terre": (0.2, 0.9), "pierres": (0.9, 1.2), "bosses": (1.0, 1.7), "montants": (1.5, 2.1), "aplomb": (2.0, 2.4),
        "profil": (1.0, 2.2), "profil_plan": (2.0, 2.6),
        "etiq1": (2.2, 2.7),
        "pont": (T_BRIDGE[0], T_BRIDGE[1]), "meuleuse": (T_BRIDGE[0] + 0.15, T_BRIDGE[1] + 0.2),
        "fleche_d": (T_BRIDGE[1], T_BRIDGE[1] + 0.4), "etiq2": (T_BRIDGE[1], T_BRIDGE[1] + 0.5),
    }


class AnimScene:
    def __init__(self):
        x0, x1, y0, y1 = ext2()
        S = min(660.0 / (x1 - x0), 735.0 / (y1 - y0))
        self.cam = Cam(S, 340 - S * x0, 885 - S * y1)
        self.sc = Scene3(self.cam, uid="an")
        self.sc.sched = anim_sched()
        self.sp = v1.paper_specks(CW, CH)
        self.K = 0.74
        self.POX, self.POY = 1230, 870
        self.cap_win = [(0.3, 3.5, 0), (3.6, 8.95, 1), (8.8, 10.5, 2), (10.4, 12.2, 3)]

    def frame_svg(self, lang, t):
        T = TEXT[lang]
        sc, cam, K, POX, POY = self.sc, self.cam, self.K, self.POX, self.POY
        s = s_of_t(t) if t >= T_BRIDGE[0] else None
        done_all = t >= T_LIFT[1]
        p = None if s is None else path2(s)
        bridge, arrows = None, ()
        if T_BRIDGE[0] <= t < T_LIFT[1]:
            ex, al = 0.0, 1.0
            if t >= T_LIFT[0]:
                u = smooth(T_LIFT[0], T_LIFT[1], t)
                ex, al = 120 * u, 1 - u
            bridge = (p["x"], p["y"], ex, al)
            if T_BRIDGE[1] <= t < T_FAST[0]:
                arrows = ("fleche_d",)
            elif T_FAST[0] <= t < T_LIFT[0]:
                arrows = ("fleche_h",)
        sN = S_END if done_all else s
        trail = (T_FAST[0] - 0.4 <= t < T_LIFT[1])
        plumb_alpha = 1.0 if t < T_BRIDGE[0] + 0.2 else 0.0
        mid_alpha = smooth(T_PLUMB[0], T_PLUMB[1], t) if t >= T_PLUMB[0] else 0.0
        parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (CW, CH, CW, CH)]
        parts.append('<rect width="%d" height="%d" fill="%s"/>' % (CW, CH, PAPER))
        parts.append(self.sp)
        parts.append(scene_svg3(sc, path2(S_END) if done_all else p, sN, t, CW, CH, bridge=bridge, arrows=arrows, trail=trail, plumb=plumb_alpha > 0.99))
        if mid_alpha > 0.01:
            parts.append('<g opacity="%.2f">%s</g>' % (mid_alpha, render(sc.plumb_mid.items, None, {})))
        pp = path2(S_END) if done_all else p
        pv = Layer()
        xcut = pp["x"] if (bridge is not None and pp is not None) else 0.0
        profile(pv, POX, POY, K, pp, sN, xcut, hp=680, bridge=((bridge[0], bridge[1] + bridge[2]) if bridge is not None else None), seed=7000, uid="a")
        parts.append("<defs>%s</defs>" % clip_def("a", POX - 130, POY - K * 690, POX + 330, POY + 70))
        parts.append(render(pv.items, t, sc.sched))
        if T_PAUSE[0] + 0.15 <= t < T_PAUSE[1] and bridge is not None:
            rl = Layer(); rl.O("profil_ring")
            cxr, cyr = POX + K * 12, POY - K * (bridge[1] - 5)
            a = np.linspace(0, 2 * math.pi, 26)
            rr_ = K * 110
            rl.stroke([(cxr + rr_ * math.cos(q), cyr + rr_ * math.sin(q)) for q in a], w=5.0, color=RED, op=0.95, seed=8001, amp=1.4)
            sc.sched["profil_ring"] = (T_PAUSE[0] + 0.15, T_PAUSE[0] + 0.7)
            parts.append(render(rl.items, t, sc.sched))
        ov = Layer()
        if 2.2 <= t < 3.4:
            fa = min(1.0, (3.4 - t) / 0.4)
            v1.label(ov, T["lab1_anim"], 14, sc.plumb_anchor[1] - 40, *sc.plumb_anchor, anchor="start", seed=2102, size=38, obj="etiq1")
            parts.append('<g opacity="%.2f">%s</g>' % (fa, render(ov.items, t, sc.sched)))
        if bridge is not None and T_BRIDGE[1] <= t < 4.7:
            xc, yd, ex, al = bridge
            ov2 = Layer()
            la = cam.P(-RX + 18, yd + ex + RULE_HI, RULE_Z0 + RULE_T)
            lb = cam.P(xc - DISC_R + 4, yd + ex - 6, 25)
            v1.label(ov2, T["bridge"], 60, la[1] + 14, *la, anchor="start", seed=2111, size=38, obj="etiq2")
            v1.label(ov2, T["grd"], 60, lb[1] + 14, *lb, anchor="start", seed=2112, size=38, obj="etiq2")
            fa = min(1.0, (4.7 - t) / 0.4)
            parts.append('<g opacity="%.2f">%s</g>' % (fa, render(ov2.items, t, sc.sched)))
        tl = Layer(); tl.O("titre")
        tl.text(CW / 2, 74, T["title"], size=58, anchor="middle")
        ul = 0.5 * len(T["title"]) * 29
        tl.stroke([(CW / 2 - ul / 2, 96), (CW / 2 - ul / 6, 101), (CW / 2 + ul / 5, 94), (CW / 2 + ul / 2, 99)], w=4, seed=77, amp=2.0, op=0.6, color=RED)
        parts.append('<g opacity="%.2f">%s</g>' % (min(1, t / 0.5), render(tl.items, None, {})))
        for (c0, c1, n) in self.cap_win:
            if c0 <= t < c1:
                a = min(1, (t - c0) / 0.3) * min(1, max(0, (c1 - t) / 0.2))
                cl = Layer()
                v1.badge(cl, 62, 934, n + 1, 3100 + n, size=44)
                cl.O("legende")
                cl.text(118, 945, " ".join(x for x in T["caps"][n] if x), size=36, font=v1.FONT2)
                parts.append('<g opacity="%.2f">%s</g>' % (a, render(cl.items, None, {})))
        pd = Layer(); pd.O("pied")
        pd.text(CW / 2, 986, T["foot"], size=32, font=v1.FONT2, anchor="middle")
        parts.append('<g opacity="%.2f">%s</g>' % (min(1, max(0, (t - 0.8) / 0.5)), render(pd.items, None, {})))
        if t >= T_FADE[0]:
            parts.append('<rect width="%d" height="%d" fill="%s" fill-opacity="%.2f"/>' % (CW, CH, PAPER, smooth(T_FADE[0], T_FADE[1], t)))
        parts.append("</svg>")
        return "\n".join(parts)


# ================================================================= IMAGE D'OUVERTURE : le pont avec la meuleuse en action
def build_hero(lang, svg_path):
    global HT
    old = HT
    HT = 620.0                                      # mur plus bas pour cette image : cadrage plus compact
    try:
        _build_hero(lang, svg_path)
    finally:
        HT = old


def _build_hero(lang, svg_path):
    T = TEXT[lang]
    W, M = 2400, 70.0
    x0, x1, y0, y1 = ext2()
    s = 2.9
    p = path2(s)
    xc, yd = p["x"], p["y"]
    size = 84

    def anchors(S):
        cam = Cam(S, 0.0, 0.0)
        la = cam.P(-RX + 18, yd + RULE_HI, RULE_Z0 + RULE_T)
        lb = cam.P(xc - DISC_R + 4, yd - 6, 25)
        t1 = (la[0] - 90 - 0.43 * size * len(T["bridge"]), la[1] + 28)
        t2 = (lb[0] - 200 - 0.43 * size * len(T["grd"]), lb[1] + 260)
        left = min(S * x0, t1[0], t2[0])
        right = S * x1
        return left, right

    S = 2000.0 / (x1 - x0)
    for _ in range(4):                              # la scene et les etiquettes remplissent la largeur, marges de 70 px
        left, right = anchors(S)
        S *= (W - 2 * M) / (right - left)
    left, right = anchors(S)
    Hh = int(round(2 * M + S * (y1 - y0)))
    cam = Cam(S, M - left, M - S * y0)
    sc = Scene3(cam, uid="hero")
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (W, Hh, W, Hh)]
    parts.append('<rect width="%d" height="%d" fill="%s"/>' % (W, Hh, PAPER))
    parts.append(v1.paper_specks(W, Hh))
    parts.append(scene_svg3(sc, p, s, None, W, Hh, bridge=(xc, yd, 0.0, 1.0), arrows=("fleche_d", "fleche_h"), trail=False, plumb=False))
    ov = Layer(); ov.O("ov")
    la = cam.P(-RX + 18, yd + RULE_HI, RULE_Z0 + RULE_T)
    lb = cam.P(xc - DISC_R + 4, yd - 6, 25)
    v1.label(ov, T["bridge"], la[0] - 90, la[1] + 28, *la, anchor="end", seed=2011, size=size)
    v1.label(ov, T["grd"], lb[0] - 200, lb[1] + 260, *lb, anchor="end", seed=2012, size=size)
    parts.append(render(ov.items, None, {}))
    parts.append("</svg>")
    svg_path.write_text("\n".join(parts), encoding="utf-8")
