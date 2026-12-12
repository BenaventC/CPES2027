# Synthèse Beamer — lieux du rap

La présentation porte exclusivement sur le pilote
`pilot_file_continue_v3_5000_10to4000w` : 5 000 chansons sélectionnées,
4 534 réussies, 8 837 occurrences et 3 031 formes brutes.

```bash
bash build.sh
```

Le build vérifie les fichiers du pilote, génère les chiffres et tableaux,
rend `pipeline.mmd` localement avec Chrome et Mermaid, puis compile
`lieux_rap_mistral.tex` avec Tectonic. Il ne relance aucune inférence GPU.
Il requiert le JSON final d'annotation du pilote dans `../data/results/` ;
ce fichier volumineux et les checkpoints restent locaux. Les CSV de synthèse,
les figures et le PDF sont conservés pour consulter les résultats sans relancer
l'annotation.
Python peut être sélectionné avec `PYTHON`; l'environnement `vllm312` est
utilisé par défaut. Chrome est recherché dans `~/.cache/puppeteer/chrome/`
et Mermaid dans `~/.cache/mermaid/mermaid.min.js`.

- [PDF de synthèse](./lieux_rap_mistral.pdf)
- [Source LaTeX](./lieux_rap_mistral.tex)
- [Pipeline Mermaid](./pipeline.mmd), également présent dans le notebook d'annotation
- [Rendu PNG](../images/pipeline_lieux_rap_pilot5000.png), visible dans ce notebook

Les tableaux de recatégorisation et les couleurs de l'UMAP utilisent la nouvelle
grille de 13 catégories. Les coordonnées et la sélection des 200 mentions ne
changent pas. Les titres et accents du Beamer utilisent le bleu pétrole `#276A9B`,
sans modifier la palette des catégories de l'UMAP.
Le suffixe `full` du CSV de recatégorisation désigne tous les termes
du **pilote**, pas les résultats de l'annotation complète du corpus.

Les résultats sont automatiques. La présentation distingue les filets NER de la
structuration analytique et explicite les échecs, les recouvrements de catégories,
les exclusions temporelles et l'absence de validation humaine.
Elle remercie ACSS-PSL et reprend la déclaration d'utilisation de l'IA de l'étude
d'autoportrait, adaptée à cette présentation.
