# Présentation Beamer — chaîne P1 à P4

- `rap_forme_de_l_amour.tex` : présentation unique reprenant chaque étape (P1 à P4) ; PDF compilé : `rap_forme_de_l_amour.pdf`.
- `chiffres.py` : lit les résultats d'un run (`data/results/`, `data/performance/`) et écrit `chiffres.tex`, les tableaux `tab_*.tex` et `pipeline.mmd`. Les chiffres ne sont donc jamais recopiés à la main.
- `pipeline.mmd` / `pipeline.pdf` : diagramme Mermaid général de la chaîne (régénéré par `chiffres.py`).
- `rendre_mermaid.py` : rendu de `pipeline.mmd` en PDF avec Chrome (puppeteer) et `~/.cache/mermaid/mermaid.min.js` quand `mmdc` est absent.
- `build.sh` : `bash build.sh [run]` ; sans argument, utilise le run `full` s'il existe, sinon le plus grand pilote. Outils : `tectonic`, police Liberation Sans/Mono.

Les figures sont lues dans `../images/` avec le suffixe du run. Recompiler après chaque nouveau run pour mettre à jour chiffres et figures.
