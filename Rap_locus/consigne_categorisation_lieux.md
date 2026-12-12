# Catégorisation analytique des lieux du rap

Classifie chaque **mention brute distincte** dans une seule catégorie :

- `LIEU_GENERIQUE` : type d'espace non nommé (cité, banlieue, rue, quartier,
  ghetto, prison…), sans localisation précise. Une cité nommée est en revanche
  une entité géographique. Les usages figurés non spatiaux sont indéterminés.
- `FRANCE` : entité géographique française, y compris territoires ultramarins,
  codes et alias départementaux, villes et quartiers nommés, Paname, etc.
- `AMERIQUES` : Amérique du Nord, centrale, du Sud et Caraïbes hors France.
- `AFRIQUE` : Afrique hors pays du Moyen-Orient.
- `MOYEN_ORIENT` : Turquie, Chypre, Syrie, Liban, Israël, Palestine, Jordanie,
  Irak, Iran, péninsule Arabique et Égypte.
- `ASIE` : Asie hors Moyen-Orient et Russie ; inclut Afghanistan et Caucase
  (Arménie, Azerbaïdjan, Géorgie).
- `EUROPE` : Europe hors France, Russie et pays attribués au Moyen-Orient/Asie.
- `RUSSIE` : Russie entière, dont Moscou, Saint-Pétersbourg et Sibérie.
- `OCEANIE` : Australie, Nouvelle-Zélande et îles du Pacifique hors France.
- `ESPACE_TRANSNATIONAL` : espace terrestre nommé planétaire ou traversant
  plusieurs régions de la grille (Terre, monde, Méditerranée, Atlantique…).
- `LIEU_CELESTE` : lieu astronomique réel (Lune, Mars, système solaire…).
- `LIEU_IMAGINAIRE` : lieu fictionnel, mythique ou religieux, incluant paradis
  et enfer quand ils désignent effectivement ces lieux. Une localité réelle
  évoquée dans une fiction reste géographique.
- `INDETERMINE` : mention ambiguë, non spatiale, lieu inconnu ou impossible à
  affecter sans inventer une localisation.

Les informations d'annotation fournies sont **automatiques et faillibles** :
elles sont des indices, pas une vérité. En particulier, ne classe pas « cité »
comme imaginaire sur la seule foi d'une ancienne étiquette. Le nom normalisé
sert seulement d'indice ; il ne remplace jamais la mention brute et ne fusionne
pas les variantes.

Pour une mention polysémique, prends en compte les exemples de contexte.
Si plusieurs localisations incompatibles restent plausibles, utilise
`INDETERMINE`. N'invente jamais une localisation à partir du seul artiste.
Préserve exactement chaque identifiant fourni, sans ajout ni omission.

Réponds uniquement en JSON :

```json
{"classifications": [
  {"id": 0, "categorie": "FRANCE", "justification": "Alias courant de Paris."}
]}
```

Une classification par identifiant, justification concise et non vide.

## Utilisation

Le script `categorisation_lieux_rap_mistral.py` utilise exclusivement un endpoint
local vLLM, à température zéro. Le pilote (`--limit 20`) précède le run complet.
Un checkpoint signé par le corpus, la consigne et le modèle permet la reprise ;
un CSV final n'est écrit qu'après vérification de la couverture totale.

La nouvelle catégorisation est exportée séparément dans `data/results/`, avec
son modèle, sa justification, les fréquences et les anciens labels. Le notebook
conserve ces labels sous `categorie_annotation` et emploie `categorie` pour la
nouvelle grille. La sélection des 200 mentions, le TF-IDF et les coordonnées UMAP
ne changent pas. Les couleurs et la légende utilisent la nouvelle catégorie.
