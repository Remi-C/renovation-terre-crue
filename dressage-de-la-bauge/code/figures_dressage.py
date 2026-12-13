#!/usr/bin/env python3
"""Figures du site : image d'ouverture et trois methodes de dressage de la bauge, en francais et en anglais, vers ../figures (svg, png, gif) ; usage : python3 figures_dressage.py [--only hero|m1|m2|m3] [--lang fr|en] [--nogif]."""
import argparse, multiprocessing as mp, os, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
OUT = HERE.parent / "figures"

import croquis_engine as E
import methodes_12 as M12
import methode3_pont as M3

NAMES = {"m1": "fig_methode1_montant_provisoire", "m2": "fig_methode2_corniche", "m3": "fig_methode3_pont", "hero": "fig_pont_en_action"}
FPS = 15
GIF_W = 800
PNG_W = 2400
_CACHE = {}


def _scene(key):
    if key not in _CACHE:
        _CACHE[key] = M3.AnimScene() if key == "m3" else M12.AnimScene(key)
    return _CACHE[key]


def _total(key):
    return M3.TOTAL if key == "m3" else M12.TOTAL[key]


def _frame(args):
    key, lang, i, tmp = args
    svg = _scene(key).frame_svg(lang, i / FPS)
    f = Path(tmp) / ("f_%04d" % i)
    Path(str(f) + ".svg").write_text(svg, encoding="utf-8")
    E.rsvg(Path(str(f) + ".svg"), Path(str(f) + ".png"), GIF_W)
    Path(str(f) + ".svg").unlink()
    return i


def make_static(key, lang, base):
    svg = OUT / (base + ".svg")
    if key == "hero":
        M3.build_hero(lang, svg)
    elif key == "m3":
        M3.build_static(lang, svg)
    else:
        M12.build_static(key, lang, svg)
    E.rsvg(svg, OUT / (base + ".png"), PNG_W)


def make_gif(key, lang, base, pool):
    n = int(round(_total(key) * FPS))
    tmp = tempfile.mkdtemp(prefix="croquis_")
    try:
        list(pool.imap_unordered(_frame, [(key, lang, i, tmp) for i in range(n)], chunksize=4))
        pal = Path(tmp) / "pal.png"
        src = str(Path(tmp) / "f_%04d.png")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", src,
                        "-vf", "palettegen=max_colors=96:stats_mode=diff", str(pal)], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", src, "-i", str(pal),
                        "-lavfi", "[0:v][1:v]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle", "-loop", "0", str(OUT / (base + ".gif"))], check=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", choices=["m1", "m2", "m3", "hero"])
    ap.add_argument("--lang", choices=["fr", "en"])
    ap.add_argument("--nogif", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    keys = [a.only] if a.only else ["hero", "m1", "m2", "m3"]
    langs = [a.lang] if a.lang else ["fr", "en"]
    with mp.Pool(max(1, (os.cpu_count() or 2) - 1)) as pool:
        for key in keys:
            for lang in langs:
                base = NAMES[key] + ("" if lang == "fr" else "_en")
                make_static(key, lang, base)
                if not a.nogif and key != "hero":
                    make_gif(key, lang, base, pool)
                print("ok", base, flush=True)


if __name__ == "__main__":
    main()
