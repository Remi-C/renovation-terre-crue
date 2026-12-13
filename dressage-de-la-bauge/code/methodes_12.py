"""Methodes 1 (montant provisoire et traineau) et 2 (pont en corniche) : textes, scenes, chronologies, image fixe et images d'animation."""
import math
import numpy as np
import croquis_engine as E
import methodes_slots as S
from croquis_engine import Layer, render, Cam, box3, smooth, label, badge, paper_specks, arrow
from methodes_slots import (zE, HT, SLOTW, SLOTD, SW, EARTH, ARM_Y1, ARM_Y2, RULE_LO, RULE_HI, RULE_H, RULE_T,
                            SlotScene, scene_svg, top_view, grinder_layer, stud_layer, TEMP_COLS)

PAPER, RED, INK = E.PAPER, E.RED, E.INK
DZ = -SLOTD                       # face du disque = fond de la saignee
YD0 = HT + 62.5                   # le disque commence juste au-dessus du mur
YD1 = 62.5                        # et finit au pied du mur

TEXT = {
    "m1": {
        "fr": dict(title="Poser un montant au plan : montant provisoire et traîneau",
                   foot="Idée, pas encore essayée — votre avis ?", tv="vue de dessus",
                   caps=["La terre n'est ni d'aplomb ni plate. On règle un montant provisoire d'aplomb, sur deux équerres.",
                         "Le traîneau glisse le long du montant provisoire : la meuleuse creuse la saignée, toujours au même plan.",
                         "On pose le montant définitif dans la saignée.",
                         "On retire le provisoire : le montant est d'aplomb."],
                   labels=dict(temp="montant provisoire", brk="équerre", sled="traîneau", grd="meuleuse")),
        "en": dict(title="Setting a stud to the plane: temporary stud and sled",
                   foot="An idea, not tried yet — what do you think?", tv="top view",
                   caps=["The earth is neither plumb nor flat. A temporary stud is set plumb on two brackets.",
                         "The sled slides along the temporary stud: the grinder cuts the slot, always to the same plane.",
                         "The final stud goes into the slot.",
                         "The temporary stud comes off: the stud is plumb."],
                   labels=dict(temp="temporary stud", brk="bracket", sled="sled", grd="grinder")),
    },
    "m2": {
        "fr": dict(title="Propager le plan : le pont en corniche",
                   foot="Idée, pas encore essayée — votre avis ?", tv="vue de dessus",
                   caps=["Deux montants posés, d'aplomb et au même plan.",
                         "Le pont s'appuie sur ces deux montants et déborde : la meuleuse creuse la saignée du suivant, au même plan.",
                         "On pose le montant suivant dans la saignée.",
                         "On recommence : le plan avance de montant en montant."],
                   labels=dict(stud="montant posé", bridge="pont", grd="meuleuse", slot="saignée")),
        "en": dict(title="Carrying the plane forward: the overhanging bridge",
                   foot="An idea, not tried yet — what do you think?", tv="top view",
                   caps=["Two studs already set, plumb and in the same plane.",
                         "The bridge rests on these two studs and overhangs: the grinder cuts the next stud's slot, in the same plane.",
                         "The next stud goes into the slot.",
                         "Repeat: the plane moves forward stud by stud."],
                   labels=dict(stud="set stud", bridge="bridge", grd="grinder", slot="slot")),
    },
}


def wrap(txt, n):
    out, cur = [], ""
    for w in txt.split():
        if cur and len(cur) + 1 + len(w) > n:
            out.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur:
        out.append(cur)
    return out


# ---------------------------------------------------------------- definitions des methodes
class Method:
    def __init__(self, key, cam):
        self.key = key
        self.cam = cam


def build_m1(cam):
    XT, XS = -30.0, 80.0
    bumps = [(-70, 380, 36, 28, 20), (-75, 170, 34, 28, 22), (190, 330, 32, 38, 22), (195, 120, 30, 30, 20)]
    stones = [(-90, 260, 11, "flint"), (200, 230, 10, "pebble"), (-85, 60, 12, "pebble"), (190, 400, 10, "flint")]
    sc = SlotScene(cam, -205.0, 230.0, bumps, stones, uid="m1")
    cfg = dict(grinder_x=XS, XT=XT, XS=XS, bumps=bumps)
    cfg["grinder"] = grinder_layer(cam, DZ)
    cfg["stud_layers"] = {XS: stud_layer(cam, XS, 0, HT, -SLOTD, 0, 41)}
    # equerres : plaque vissee dans la terre + aile perpendiculaire au mur, du cote gauche du montant provisoire
    br = Layer(); br.O("equerres")
    for n, yb in enumerate((110.0, 400.0)):
        z0 = zE(yb)
        box3(br, cam, (XT - SW - 150, XT - SW, yb - 40, yb + 40, z0, z0 + 10), (E.SLATE_L, E.SLATE, E.SLATE_L), 600 + n, w=2.8)
        box3(br, cam, (XT - SW - 9, XT - SW, yb - 35, yb + 35, z0, 22), (E.SLATE_L, E.SLATE, E.SLATE_L), 610 + n, w=2.8)
    cfg["brackets"] = br
    ts = Layer(); ts.O("montants")
    box3(ts, cam, (XT - SW, XT + SW, 30, HT + 90, -45, 100), TEMP_COLS, 650, w=3.4)
    cfg["temp_stud"] = ts
    sl = Layer(); sl.O("traineau")
    box3(sl, cam, (XT + SW, XT + SW + 12, -40, 150, -35, 112), TEMP_COLS, 660, w=2.8)          # grande joue sur le flanc libre
    box3(sl, cam, (XT - SW - 12, XT + SW + 12, -40, 150, 100, 112), TEMP_COLS, 670, w=2.8)     # platine sur la tranche avant
    box3(sl, cam, (XT + SW + 12, XS + 20, ARM_Y1[0], ARM_Y1[1], 100, 114), TEMP_COLS, 680, w=2.8)   # bras
    box3(sl, cam, (XS - 20, XS + 20, ARM_Y1[0], ARM_Y1[1], DZ + 60, 114), TEMP_COLS, 690, w=2.8)     # tige vers le disque
    cfg["sled"] = sl
    return sc, cfg


def build_m2(cam):
    XA, XB, XC = -300.0, 300.0, 900.0
    bumps = [(-150, 350, 50, 34, 22), (0, 160, 52, 34, 20), (160, 320, 46, 36, 22), (470, 330, 50, 34, 22), (620, 130, 54, 34, 20),
             (780, 300, 44, 34, 20), (985, 140, 24, 40, 20)]
    stones = [(-140, 80, 11, "flint"), (70, 380, 10, "pebble"), (540, 240, 11, "flint"), (720, 80, 10, "pebble"), (-20, 280, 10, "pebble")]
    sc = SlotScene(cam, -380.0, 1000.0, bumps, stones, uid="m2")
    cfg = dict(grinder_x=XC, XC=XC, bumps=bumps)
    cfg["grinder"] = grinder_layer(cam, DZ)
    cfg["stud_layers"] = {x: stud_layer(cam, x, 0, HT, -SLOTD, 0, 40 + int(x) % 97) for x in (XA, XB, XC)}
    br = Layer(); br.O("pont")
    for n, cy in enumerate((RULE_HI, RULE_LO)):
        box3(br, cam, (-380, 1020, cy - RULE_H / 2, cy + RULE_H / 2, 0, RULE_T), (E.ALU_F, E.ALU_S, E.ALU_T), 1200 + 40 * n, w=3.2)
        for i in range(1, 16):
            xx = -380 + 1400 * i / 16
            br.line(cam.P(xx, cy + RULE_H / 2, RULE_T), cam.P(xx, cy + RULE_H / 2 - (11 if i % 2 else 7), RULE_T), w=1.6, seed=1250 + i + 20 * n, amp=0.3, op=0.65, over=0)
    cols = (E.ALU_F, E.ALU_S, E.ALU_T)
    for n, sx in enumerate((XC - 95, XC + 95)):
        box3(br, cam, (sx - 10, sx + 10, RULE_LO - RULE_H / 2, RULE_HI + RULE_H / 2, RULE_T, 2 * RULE_T), cols, 1300 + 20 * n, w=2.8)
    box3(br, cam, (XC - 105, XC + 105, ARM_Y2[0], ARM_Y2[1], RULE_T, 2 * RULE_T), cols, 1340, w=2.8)
    br.O("meuleuse")
    box3(br, cam, (XC - 20, XC + 20, ARM_Y2[0], ARM_Y2[1], DZ + 60, 2 * RULE_T), cols, 1350, w=2.6)
    cfg["bridge_front"] = br
    return sc, cfg


# ---------------------------------------------------------------- cadrage
def extents(key):
    c = Cam(1.0, 0, 0)
    if key == "m1":
        x0, x1, top = -205 - 30, 230 + 30, HT + 220
    else:
        x0, x1, top = -380 - 30, 1020 + 10, HT + 440
    pts = [c.P(x, 0, z) for x in (x0, x1) for z in (-S.ET - 145, 240)] + [c.P(x, top, 100) for x in (x0, x1)] + [c.P(x, HT, S.zE(HT)) for x in (x0, x1)]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return min(xs), max(xs), min(ys), max(ys)


GEOM = {"m1": dict(xmin=-205.0, xmax=230.0), "m2": dict(xmin=-380.0, xmax=1000.0)}


def make(key, cam):
    return (build_m1 if key == "m1" else build_m2)(cam)


# ---------------------------------------------------------------- etats
def static_states(key):
    if key == "m1":
        XS = 80.0
        return [
            dict(slots=[XS], cut={}, hatch=[XS], studs={}, temp=1.0, sled=None, ycut=250.0),
            dict(slots=[XS], cut={XS: 300 - 62.5}, hatch=[XS], studs={}, temp=1.0, sled=(300.0, 1.0), ycut=300.0),
            dict(slots=[XS], cut={XS: 0.0}, hatch=[], studs={XS: 0.0}, temp=1.0, sled=None, ycut=250.0),
            dict(slots=[XS], cut={XS: 0.0}, hatch=[], studs={XS: 0.0}, temp=None, sled=None, ycut=250.0, plumb=(XS, HT + 10, 190.0, 1.0)),
        ]
    XA, XB, XC = -300.0, 300.0, 900.0
    AB = {XA: 0.0, XB: 0.0}
    return [
        dict(slots=[XA, XB, XC], cut={XA: 0.0, XB: 0.0}, hatch=[XC], studs=dict(AB), bridge=None, ycut=250.0),
        dict(slots=[XA, XB, XC], cut={XA: 0.0, XB: 0.0, XC: 300 - 62.5}, hatch=[XC], studs=dict(AB), bridge=(300.0, 0.0, 1.0), ycut=300.0),
        dict(slots=[XA, XB, XC], cut={XA: 0.0, XB: 0.0, XC: 0.0}, hatch=[], studs={XA: 0.0, XB: 0.0, XC: 0.0}, bridge=None, ycut=250.0),
        dict(slots=[XA, XB, XC], cut={XA: 0.0, XB: 0.0, XC: 0.0}, hatch=[], studs={XA: 0.0, XB: 0.0, XC: 0.0}, bridge=None, ycut=250.0, plumb=(XC, HT + 10, 190.0, 1.0), arrow=True),
    ]


def tv_cfg(key, st, cfg):
    if key == "m1":
        d = {}
        if st.get("temp") is not None:
            d["temp"] = (cfg["XT"], st["temp"])
        if st.get("sled") is not None:
            d["sled"] = (cfg["XT"], cfg["XS"], DZ, st["sled"][1])
        return d
    d = {}
    if st.get("bridge") is not None:
        d["bridge"] = (-380.0, 1020.0, cfg["XC"], DZ, st["bridge"][2])
    return d


def full_state(key, cfg, st):
    s = dict(st)
    s["cfg"] = cfg
    s.setdefault("stud_al", {})
    s.setdefault("temp", None); s.setdefault("sled", None); s.setdefault("bridge", None); s.setdefault("plumb", None)
    return s


# ---------------------------------------------------------------- etiquettes (une fois chacune, fil court)
def labels_for(key, lang, sc, cfg, st, which):
    """renvoie un Layer d'etiquettes pour les groupes demandes ('step1', 'step2', 'slot')."""
    cam = sc.cam
    L = TEXT[key][lang]["labels"]
    ov = Layer(); ov.O("etiq")
    if key == "m1":
        XT, XS = cfg["XT"], cfg["XS"]
        yd = st["sled"][0] if st.get("sled") else 300.0
        if "step1" in which:
            top = cam.P(XT - SW, HT + 90, 100)
            label(ov, L["temp"], top[0] - 70, top[1] - 38, top[0] - 2, top[1] - 4, anchor="start", seed=2101, size=34)
            bb = cam.P(XT - SW - 125, 110, zE(110) + 10)
            label(ov, L["brk"], bb[0] - 40, bb[1] + 30, bb[0] - 4, bb[1] + 2, anchor="end", seed=2102, size=34)
        if "step2" in which:
            sp = cam.P(XT - SW - 12, yd + 100, 112)
            label(ov, L["sled"], sp[0] - 190, sp[1] + 8, sp[0] - 2, sp[1], anchor="start", seed=2103, size=34)
            gp = cam.P(XS, yd + 140, DZ + 46)
            label(ov, L["grd"], gp[0] - 30, gp[1] - 95, gp[0] - 2, gp[1] - 8, anchor="start", seed=2104, size=34)
    else:
        XA, XC = -300.0, cfg["XC"]
        yd = st["bridge"][0] if st.get("bridge") else 300.0
        if "step1" in which:
            a = cam.P(XA, HT, 0)
            label(ov, L["stud"], a[0] - 40, a[1] - 62, a[0], a[1] - 6, anchor="start", seed=2111, size=34)
        if "step2" in which:
            pr = cam.P(-380 + 12, yd + RULE_HI, RULE_T)
            label(ov, L["bridge"], pr[0] - 110, pr[1] + 8, pr[0] - 2, pr[1], anchor="start", seed=2112, size=34)
            gp = cam.P(XC + 30, yd + 160, DZ + 46)
            label(ov, L["grd"], gp[0] + 120, gp[1] - 24, gp[0] + 12, gp[1] - 2, anchor="start", seed=2113, size=34)
        if "slot" in which:
            yc = max(st["cut"].get(XC, 0), 0)
            sp = cam.P(XC + SLOTW / 2 - 6, max(yc - 100, 60), zE(max(yc - 100, 60)))
            label(ov, L["slot"], sp[0] + 110, sp[1] + 40, sp[0] + 2, sp[1] + 2, anchor="start", seed=2114, size=34)
    return ov


# ---------------------------------------------------------------- image fixe
LAY = {
    "m1": dict(cols=4, PW=600, PH=1130, scene_h=600, kmax=0.7, wrap=34, csize=28, top=HT + 220),
    "m2": dict(cols=2, PW=1200, PH=980, scene_h=470, kmax=0.62, wrap=64, csize=32, top=HT + 200),
}


def static_extents(key):
    c = Cam(1.0, 0, 0)
    g = GEOM[key]
    x0, x1 = (g["xmin"] - 30, g["xmax"] + 30) if key == "m1" else (g["xmin"] - 30, g["xmax"] + 20)
    top = LAY[key]["top"]
    pts = [c.P(x, 0, z) for x in (x0, x1) for z in (-S.ET - 145, 240)] + [c.P(x, top, 100) for x in (x0, x1)] + [c.P(x, HT, zE(HT)) for x in (x0, x1)]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return min(xs), max(xs), min(ys), max(ys)


def build_static(key, lang, svg_path):
    T = TEXT[key][lang]
    L = LAY[key]
    cols, PW, PH = L["cols"], L["PW"], L["PH"]
    rows = 4 // cols
    W, Hh = 2400, 140 + rows * PH + 100
    x0, x1, y0, y1 = static_extents(key)
    Sc = min((PW - 55.0) / (x1 - x0), (L["scene_h"] - 45.0) / (y1 - y0))
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (W, Hh, W, Hh)]
    parts.append('<rect width="%d" height="%d" fill="%s"/>' % (W, Hh, PAPER))
    parts.append(paper_specks(W, Hh))
    tl = Layer(); tl.O("t")
    tl.text(W / 2, 92, T["title"], size=64 if len(T["title"]) > 55 else 72, anchor="middle")
    ul = 0.5 * len(T["title"]) * 33
    tl.stroke([(W / 2 - ul / 2, 118), (W / 2 - ul / 6, 124), (W / 2 + ul / 5, 116), (W / 2 + ul / 2, 122)], w=4, seed=77, amp=2.0, op=0.6, color=RED)
    parts.append(render(tl.items, None, {}))
    states = static_states(key)
    g = GEOM[key]
    for k in range(4):
        col, row = k % cols, k // cols
        cx0, py = PW * col, 140 + PH * row
        cam = Cam(Sc, cx0 + PW / 2 - Sc * (x0 + x1) / 2, py + L["scene_h"] - 5 - Sc * y1)
        sc, cfg = make(key, cam)
        st = full_state(key, cfg, states[k])
        parts.append(scene_svg(sc, st, None))
        kk = min(L["kmax"], (PW - 80.0) / (g["xmax"] - g["xmin"]))
        tv = Layer()
        ox = cx0 + PW / 2 - kk * (g["xmin"] + g["xmax"]) / 2
        zline = py + L["scene_h"] + 135
        top_view(tv, ox, zline, kk, g["xmin"], g["xmax"], cfg["bumps"], st["ycut"], st["slots"], st["cut"], dict(st["studs"]), tv_cfg(key, st, cfg),
                 seed=9000 + 700 * k, label_txt=T["tv"], label_pos=(cx0 + 24, zline + kk * 250 + 30))
        parts.append(render(tv.items, None, {}))
        wh = []
        if k == 0:
            wh = ["step1"]
        if k == 1:
            wh = ["step2"] + (["slot"] if key == "m2" else [])
        ov = labels_for(key, lang, sc, cfg, st, wh)
        parts.append(render(ov.items, None, {}))
        if key == "m2" and k == 3:
            fl = Layer(); fl.O("fl")
            a0 = cam.P(930, 420, 60); a1 = cam.P(1010, 420, 60)
            arrow(fl, a0, a1, 3001, w=6, color=RED, head=22)
            parts.append(render(fl.items, None, {}))
        cl = Layer()
        cap_y = zline + kk * 250 + 80
        badge(cl, cx0 + 44, cap_y - 8, k + 1, 3000 + k)
        cl.O("legende")
        for li, tx in enumerate(wrap(T["caps"][k], L["wrap"])):
            cl.text(cx0 + 84, cap_y + 36 * li, tx, size=L["csize"], font=E.FONT2)
        parts.append(render(cl.items, None, {}))
    fl = Layer()
    ymid = 140 + L["scene_h"] / 2
    for k in range(4):
        col, row = k % cols, k // cols
        if col < cols - 1:
            x = PW * (col + 1)
            arrow(fl, (x - 22, ymid + row * PH), (x + 14, ymid + row * PH), 4000 + k, w=5, head=18)
    parts.append(render(fl.items, None, {}))
    pd = Layer(); pd.O("pied")
    pd.text(W / 2, Hh - 40, T["foot"], size=42, font=E.FONT2, anchor="middle")
    parts.append(render(pd.items, None, {}))
    parts.append("</svg>")
    svg_path.write_text("\n".join(parts), encoding="utf-8")


# ---------------------------------------------------------------- animation
CW, CH = 1600, 1000
TOTAL = {"m1": 14.8, "m2": 14.8}
CAPWIN = {"m1": [(0.3, 3.6), (3.6, 11.6), (11.6, 12.8), (12.8, 14.5)], "m2": [(0.3, 3.6), (3.6, 11.6), (11.6, 12.8), (12.8, 14.5)]}
T_DRAW_BR = (3.6, 4.5)
T_SLIDE = (5.8, 8.6)
T_PAUSE = (8.6, 10.0)
T_FAST = (10.0, 11.0)
T_OUT = (11.0, 11.6)
T_STUD = (11.6, 12.7)
T_TEMP = (12.7, 13.4)
T_PLUMB = (13.4, 14.0)
T_FADE = (14.4, 14.8)


def yd_of_t(t):
    if t < T_SLIDE[0]:
        return YD0
    if t < T_SLIDE[1]:
        return YD0 + (300.0 - YD0) * (t - T_SLIDE[0]) / (T_SLIDE[1] - T_SLIDE[0])
    if t < T_PAUSE[1]:
        return 300.0
    if t < T_FAST[1]:
        return 300.0 + (YD1 - 300.0) * (t - T_FAST[0]) / (T_FAST[1] - T_FAST[0])
    return YD1


def anim_state(key, cfg, t):
    if key == "m1":
        XS = cfg["XS"]
        st = dict(slots=[XS], cut={}, hatch=[XS], studs={}, temp=None, sled=None, bridge=None, plumb=None, ycut=250.0)
        st["temp"] = 1.0 if t < T_STUD[1] else 1.0 - smooth(T_TEMP[0], T_TEMP[1], t)
        if t >= T_DRAW_BR[0] and t < T_OUT[1]:
            yd = yd_of_t(t)
            al = 1.0 - smooth(T_OUT[0], T_OUT[1], t)
            st["sled"] = (yd, al)
            st["cut"][XS] = max(yd - 62.5, 0.0) if t < T_OUT[0] else 0.0
            st["ycut"] = yd
        elif t >= T_OUT[1]:
            st["cut"][XS] = 0.0
        if t >= T_STUD[0]:
            st["studs"][XS] = 120.0 * (1 - smooth(T_STUD[0], T_STUD[1], t))
            st["stud_al"] = {XS: smooth(T_STUD[0], T_STUD[0] + 0.5, t)}
            st["hatch"] = []
        if t >= T_TEMP[1]:
            st["temp"] = None
        if t >= T_PLUMB[0]:
            st["plumb"] = (XS, HT + 10, 190.0, smooth(T_PLUMB[0], T_PLUMB[1], t))
        if t >= T_OUT[0]:
            st["hatch"] = []
        return st
    XA, XB, XC = -300.0, 300.0, 900.0
    st = dict(slots=[XA, XB, XC], cut={XA: 0.0, XB: 0.0}, hatch=[XC], studs={XA: 0.0, XB: 0.0}, temp=None, sled=None, bridge=None, plumb=None, ycut=250.0)
    if t >= T_DRAW_BR[0] and t < T_OUT[1]:
        yd = yd_of_t(t)
        ex = 120.0 * smooth(T_OUT[0], T_OUT[1], t)
        al = 1.0 - smooth(T_OUT[0], T_OUT[1], t)
        st["bridge"] = (yd, ex, al)
        st["cut"][XC] = max(yd - 62.5, 0.0) if t < T_OUT[0] else 0.0
        st["ycut"] = yd
    elif t >= T_OUT[1]:
        st["cut"][XC] = 0.0
    if t >= T_STUD[0]:
        st["studs"][XC] = 120.0 * (1 - smooth(T_STUD[0], T_STUD[1], t))
        st["stud_al"] = {XC: smooth(T_STUD[0], T_STUD[0] + 0.5, t)}
        st["hatch"] = []
    if t >= T_OUT[0]:
        st["hatch"] = []
    if t >= T_PLUMB[0]:
        st["plumb"] = (XC, HT + 10, 190.0, smooth(T_PLUMB[0], T_PLUMB[1], t))
    return st


def sched_for(key):
    return {"sol": (0.0, 0.5), "terre": (0.2, 0.9), "bosses": (0.9, 1.3), "pierres": (1.2, 1.5), "saignee_h": (1.4, 2.0),
            "montants": (1.9, 2.5), "equerres": (2.4, 2.9), "plan": (1.8, 2.8), "plan_txt": (2.4, 2.9),
            "traineau": (3.6, 4.3), "pont": (3.6, 4.4), "meuleuse": (3.8, 4.5)}


class AnimScene:
    def __init__(self, key):
        self.key = key
        x0, x1, y0, y1 = extents(key)
        if key == "m1":   # scene a gauche, vue de dessus a droite
            Sc = min(700.0 / (x1 - x0), 700.0 / (y1 - y0))
            self.cam = Cam(Sc, 430 - Sc * (x0 + x1) / 2, 870 - Sc * y1)
        else:             # scene en haut, vue de dessus dessous
            Sc = min(1100.0 / (x1 - x0), 520.0 / (y1 - y0))
            self.cam = Cam(Sc, 800 - Sc * (x0 + x1) / 2, 650 - Sc * y1)
        self.sc, self.cfg = make(key, self.cam)
        self.sc.sched = sched_for(key)
        g = GEOM[key]
        self.kk = 0.95 if key == "m1" else min(0.5, 760.0 / (g["xmax"] - g["xmin"]))
        if key == "m1":
            self.tv_pos = (1190 - self.kk * (g["xmin"] + g["xmax"]) / 2, 560, (1190 - self.kk * (g["xmax"] - g["xmin"]) / 2, 330))
        else:
            self.tv_pos = (800 - self.kk * (g["xmin"] + g["xmax"]) / 2, 765, (800 - self.kk * (g["xmax"] - g["xmin"]) / 2, 702))
        self.specks = paper_specks(CW, CH)

    def frame_svg(self, lang, t):
        key, sc, cfg, cam = self.key, self.sc, self.cfg, self.cam
        T = TEXT[key][lang]
        st = full_state(key, cfg, anim_state(key, cfg, t))
        sched = sc.sched
        parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">' % (CW, CH, CW, CH)]
        parts.append('<rect width="%d" height="%d" fill="%s"/>' % (CW, CH, PAPER))
        parts.append(self.specks)
        parts.append(scene_svg(sc, st, t))
        g = GEOM[key]
        tv = Layer()
        studs = dict(st["studs"])
        ycut = st["ycut"]
        top_view(tv, self.tv_pos[0], self.tv_pos[1], self.kk, g["xmin"], g["xmax"], cfg["bumps"], ycut, st["slots"], st["cut"], studs,
                 tv_cfg(key, st, cfg), seed=9000, label_txt=T["tv"], label_pos=self.tv_pos[2])
        if t >= 1.8:
            parts.append(render(tv.items, t, sched))
        # etiquettes : une fois chacune, fil court
        if key == "m2" and t >= T_PLUMB[0]:
            fl = Layer(); fl.O("fl")
            arrow(fl, cam.P(930, 420, 60), cam.P(1010, 420, 60), 3001, w=6, color=RED, head=22)
            parts.append('<g opacity="%.2f">%s</g>' % (smooth(T_PLUMB[0], T_PLUMB[1], t), render(fl.items, None, {})))
        def lab(which, t0, t1, tfade, st_for):
            if t0 <= t < t1:
                ov = labels_for(key, lang, sc, cfg, st_for, which)
                fa = min(1.0, (t - t0) / 0.3) * min(1.0, (t1 - t) / tfade)
                parts.append('<g opacity="%.2f">%s</g>' % (max(fa, 0), render(ov.items, None, {})))
        lab(["step1"], 2.6, 3.6, 0.4, st)
        lab(["step2"], 4.5, 5.8, 0.4, st)
        if key == "m2":
            lab(["slot"], 9.0, 10.4, 0.4, st)
        if key == "m1":
            pass
        tl = Layer(); tl.O("titre")
        tl.text(CW / 2, 74, T["title"], size=54 if len(T["title"]) > 55 else 58, anchor="middle")
        ul = 0.5 * len(T["title"]) * 29
        tl.stroke([(CW / 2 - ul / 2, 96), (CW / 2 - ul / 6, 101), (CW / 2 + ul / 5, 94), (CW / 2 + ul / 2, 99)], w=4, seed=77, amp=2.0, op=0.6, color=RED)
        parts.append('<g opacity="%.2f">%s</g>' % (min(1, t / 0.5), render(tl.items, None, {})))
        for n, (c0, c1) in enumerate(CAPWIN[key]):
            if c0 <= t < c1:
                a = min(1, (t - c0) / 0.3) * min(1, max(0, (c1 - t) / 0.2))
                cl = Layer()
                lines = wrap(T["caps"][n], 82)
                y0 = 934 if len(lines) == 1 else 918
                badge(cl, 62, y0 - 12, n + 1, 3100 + n, size=44)
                cl.O("legende")
                for li, tx in enumerate(lines):
                    cl.text(118, y0 + 38 * li, tx, size=33, font=E.FONT2)
                parts.append('<g opacity="%.2f">%s</g>' % (a, render(cl.items, None, {})))
        pd = Layer(); pd.O("pied")
        pd.text(CW / 2, 990, T["foot"], size=30, font=E.FONT2, anchor="middle")
        parts.append('<g opacity="%.2f">%s</g>' % (min(1, max(0, (t - 0.8) / 0.5)), render(pd.items, None, {})))
        if t >= T_FADE[0]:
            parts.append('<rect width="%d" height="%d" fill="%s" fill-opacity="%.2f"/>' % (CW, CH, PAPER, smooth(T_FADE[0], T_FADE[1], t)))
        parts.append("</svg>")
        return "\n".join(parts)
