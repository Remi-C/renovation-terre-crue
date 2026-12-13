# Dresser la terre à sec / Dressing earth dry

Les murs en terre ne sont ni d'aplomb ni plats (fabrication, séchage), et beaucoup de choses demandent du droit et du plat.
Les solutions habituelles ajoutent de la matière ou calent une nouvelle surface ; ce sujet propose de dresser la terre à
sec, avec précision, guidé par des montants, et trois techniques (montant provisoire et traîneau, pont en corniche, pont
entre deux montants). Idées non essayées ; aucun papier, aucune donnée ; trois dessins animés.

*Earth walls are neither plumb nor flat; rather than adding material or packing out, dressing the earth dry and
accurately, with three stud-guided techniques. Untested ideas; no paper, no data; three animated sketches.*

Pages du site : <https://remi.cura.info/renovation-terre-crue/dressage-de-la-bauge/>

## Fichiers

- `sujet.toml` — titre, accroche et état du sujet (FR, EN), script à relancer, légendes des figures : lu par
  `outils/construire.py`.

## Sous-dossiers

- `site/` — textes des pages du sujet : `accueil.*.md` (pourquoi un mur de terre n'est ni droit ni plat, pourquoi on en a
  besoin, les solutions habituelles, dresser à sec, les trois techniques, où c'est utile, ce qui n'est pas su, références) et `donnees.*.md` (code et figures).
- `code/` — `figures_dressage.py` et ses modules, qui dessinent les trois techniques en français et en anglais.
- `figures/` — `fig_methode1_montant_provisoire`, `fig_methode2_corniche`, `fig_methode3_pont`, en PNG, SVG et GIF, français
  (`<id>`) et anglais (`<id>_en`) ; produites par `code/`, ne pas les modifier à la main.
- `photos/` — `legendes.csv` sans photo pour l'instant.
