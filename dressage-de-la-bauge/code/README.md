# Code du sujet « Dresser la bauge » / Code

`figures_dressage.py` dessine les trois techniques au trait tremblé (graine fixe), en français (`figures/<id>`) et en
anglais (`figures/<id>_en`), chacune en SVG, PNG et GIF animé ; `--only m1|m2|m3`, `--lang fr|en` et `--nogif` limitent
ce qui est produit. Python 3 ; rendu par `rsvg-convert`, animation assemblée par `ffmpeg`. Schémas de principe : le
relief et le fruit du mur y sont exagérés. *Draws the topic's three animated sketches.*

```
python3 dressage-de-la-bauge/code/figures_dressage.py
```

## Fichiers

- `figures_dressage.py` — point d'entrée : les trois techniques, les deux langues, écrit dans `../figures/`.
- `croquis_engine.py` — le moteur du croquis : trait tremblé, papier, aplats, textes, coupe, scène en vue 3/4.
- `methode3_pont.py` — technique 3, dresser entre deux montants avec un pont.
- `methodes_12.py`, `methodes_slots.py` — techniques 1 (montant provisoire et traîneau) et 2 (pont en corniche).
- `README.md` — ce fichier.
