# Synthèse Beamer — lieux du rap

La présentation porte sur le corpus complet sélectionné
`full_file_continue_v3_84145_10to4000w` : 84 145 chansons, dont
76 481 réussies et 7 664 en échec, 147 172 occurrences et 22 459
formes brutes distinctes.

```bash
bash build.sh
```

Le build vérifie les fichiers du corpus complet, génère les chiffres et tableaux,
rend `pipeline.mmd` localement avec Chrome et Mermaid, puis compile
`lieux_rap_mistral.tex` avec Tectonic. Il ne relance aucune inférence GPU.
Il requiert le JSON final d'annotation du corpus dans `../data/results/` ;
ce fichier volumineux et les checkpoints restent locaux. Les annotations
enrichies, CSV de synthèse, figures et PDF sont conservés pour consulter les
résultats sans relancer l'annotation.
Python peut être sélectionné avec `PYTHON`; l'environnement `vllm312` est
utilisé par défaut. Chrome est recherché dans `~/.cache/puppeteer/chrome/`
et Mermaid dans `~/.cache/mermaid/mermaid.min.js`.

- [PDF de synthèse](./lieux_rap_mistral.pdf)
- [Source LaTeX](./lieux_rap_mistral.tex)
- [Pipeline Mermaid](./pipeline.mmd), également présent dans le notebook d'annotation

Les tableaux de recatégorisation et les couleurs de l'UMAP utilisent la nouvelle
grille de 13 catégories. Les coordonnées et la sélection des 200 mentions ne
changent pas. Les titres et accents du Beamer utilisent le bleu pétrole `#276A9B`,
sans modifier la palette des catégories de l'UMAP.
La durée de recatégorisation indiquée correspond à la dernière reprise,
qui a traité 14 939 formes après les 7 520 formes déjà sauvegardées.

Les résultats sont automatiques. La présentation distingue les filets NER de la
structuration analytique et explicite les échecs, les recouvrements de catégories,
les exclusions temporelles et l'absence de validation humaine.
Elle remercie ACSS-PSL et reprend la déclaration d'utilisation de l'IA de l'étude
d'autoportrait, adaptée à cette présentation.

## Article méthodologique

Le document de travail [Sonder et trier](./sonder_et_trier_article.pdf)
développe la réflexion sur les opérations de repérage et de classement et
illustre leur articulation avec les résultats du corpus complet : fréquences et
catégories, périodes, nuage de lieux et carte des similarités de profils.
Sa [source LaTeX](./sonder_et_trier_article.tex)
utilise la [bibliographie BibTeX](./sonder_et_trier_references.bib) et les chiffres
du corpus déjà générés dans `chiffres.tex`. Les références bibliographiques
comportent des DOI vérifiés auprès de Crossref ; les ISBN indiqués dans le fichier
BibTeX correspondent aux éditions signalées par Crossref.

Depuis ce dossier, compiler sans relancer les analyses :

```bash
tectonic sonder_et_trier_article.tex
```
