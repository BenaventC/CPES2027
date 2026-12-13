# Sonder et trier, l'art de la pêche

*Une allégorie de la science des données et de la connaissance*

---

## La formule

> **Sonder et trier, l'art de la pêche.**

Trois mots qui jouent sur plusieurs registres : « sonder » et « trier » décrivent ce qu'on fait avec un filet ou une ligne, on plonge, on remonte, on sélectionne. Et la « pêche » désigne à la fois l'activité et l'entrain. La formule capture un métier qu'on confond souvent avec la simple collecte : la valeur n'est pas dans le volume pêché, mais dans la qualité du tri. Beaucoup sondent peu ; beaucoup trient mal ; peu font les deux avec méthode.

Ce document développe cette lecture à deux niveaux : d'abord comme description du traitement des données, puis comme réflexion épistémologique.

---

## I. Le sondage et le tri dans le traitement des données

### Sonder : l'exploration

Jeter la ligne dans un jeu de données qu'on ne connaît pas encore : distributions, valeurs manquantes, aberrations, structures latentes. C'est le moment où l'on ne cherche pas à confirmer une hypothèse, mais à découvrir ce que les données ont à dire.

C'est l'esprit de l'**analyse exploratoire des données (EDA)** telle que John Tukey l'a fondée : une démarche « activement incisive plutôt que passivement descriptive », centrée sur la découverte de l'inattendu. Tukey réagissait à la survalorisation des tests d'hypothèses (l'analyse « confirmatoire ») au profit de l'exploration. Sa définition de 1961 de l'analyse de données comme un tout, « procédures, interprétation, planification de la collecte », correspond au pêcheur complet : celui qui sonde *et* trie.

### Trier : le nettoyage et la sélection

Ce que le métier appelle **data wrangling** (nettoyage, *munging*, mise en forme) : dédupliquer, corriger, normaliser, choisir les variables, écarter le bruit. Ce n'est pas une tâche subalterne : wrangling et EDA consomment souvent **80 % du temps d'un data scientist**.

### Deux enseignements du domaine

1. **Le tri conditionne le sondage** : « garbage in, garbage out ». Un filet troué ne remonte que des illusions ; d'où la place centrale de la qualité des données avant tout modèle.
2. **Le sondage peut biaisé le tri** : explorer d'abord, confirmer ensuite sur des données neuves, sinon on ne pêche que ce que sa ligne était conçue pour attraper (surapprentissage, *p-hacking*). C'est la frontière exacte entre EDA et analyse confirmatoire que Tukey a posée.

### Références méthodologiques

- **John W. Tukey, *Exploratory Data Analysis* (Addison-Wesley, 1977)** — l'ouvrage fondateur de l'EDA.
- **John W. Tukey, « The Future of Data Analysis » (1962, *Annals of Mathematical Statistics*)** — le manifeste : la science des données est un art avant d'être une branche des mathématiques.
- **Hadley Wickham, « Tidy Data » (2014, *Journal of Statistical Software*)** et *R for Data Science* — la formalisation moderne du « tri » comme précondition de toute analyse.
- **Roger Peng & Elizabeth Matsui, *The Art of Data Science* (2015)** — le titre même assume la dimension artisanale que la formule capture.
- **CRISP-DM** — la structuration du sondage et du tri en étapes explicites (compréhension des données, préparation, modélisation).

---

## II. Lecture épistémologique

À un niveau plus profond, la formule décrit la connaissance comme un **acte matériel de prélèvement et de sélection**, non comme une contemplation.

### Le sondage : la connaissance comme intervention

Sonder, c'est d'abord nier l'idée que les données « se donnent » à voir. On ne lit pas la nature : on **interroge** un objet, avec un dispositif qui le modifie en le mesurant. Trois traditions convergent :

- **Bachelard** : « rien n'est donné, tout est construit ». Le fait scientifique est produit par l'instrument ; le sondage est ce moment de construction, avec ses partis pris, avant toute théorie.
- **Heisenberg et l'observabilité** : l'acte de mesurer perturbe ce qu'il mesure. Tout sondage découpe le réel selon les capacités de sa ligne.
- **Peirce et l'abduction** : le sondage est la phase abductive de l'inférence, on remonte quelque chose d'inattendu et l'on formule une hypothèse. C'est la logique de la découverte, ni déduction ni induction.

En science des données, c'est le moment où le chercheur découvre que ses données ne mesurent pas ce qu'il croyait, où la variable manquante dit plus que la présente, où le biais d'échantillonnage révèle une structure sociale. Le sondage produit du sens *avant* le test d'hypothèses.

### Le tri : la connaissance comme discrimination

Trier est peut-être le geste épistémologique le plus sous-estimé. Toute connaissance implique de **renoncer** : à des cas, des variables, un cadre.

- **Kant** : connaître, c'est déjà trier, l'entendement applique ses catégories avant de rencontrer le sensible. Le tri n'est pas postérieur à la perception, il en est la condition.
- **Kuhn** : le paradigme est un appareil de tri collectif ; il détermine ce qui compte comme anomalie, donc comme donnée intéressante. Changer de paradigme, c'est re-trier l'historique.
- **Bourdieu** : les catégories de classement sont des instruments de connaissance *et* de domination. En traitement de données, c'est la question des catégories administratives, des seuils, des étiquettes.

D'où une thèse forte : **la qualité d'une connaissance tient moins à la richesse de la collecte qu'à la rigueur des critères d'exclusion**. Une base de données est une théorie incarnée ; chaque colonne retenue, chaque filtre appliqué est une décision métaphysique déguisée en paramètre technique.

### L'aller-retour : le cercle herméneutique

On sonde pour savoir comment trier, on trie pour savoir quoi sonder ensuite. C'est le cercle herméneutique de Gadamer appliqué aux données : on n'accède au tout qu'à travers des prises, et chaque prise reconfigure la compréhension du tout. C'est aussi le cycle modélisation-échantillonnage : l'instrument d'aujourd'hui découle des hypothèses d'hier.

Deux conséquences :

1. **Toute donnée est déjà un tri, et tout tri déjà un sondage.** La séquence n'est qu'apparente : c'est la même opération vue sous deux angles, prélever et distinguer.
2. **La science n'est pas cumulative mais sélective.** Ce qui est écarté n'est pas moins « vrai », il est simplement jugé hors cadre. Il y a une épistémologie du rejet, presque jamais écrite, que la formule place au centre.

### En une phrase

> Connaître, c'est intervenir pour prélever et décider de ce qui compte ; l'objectivité n'est pas l'absence de gestes, mais la lucidité sur les siens.

Cette position est celle de **Ian Hacking** (*Representing and Intervening*, 1983) et de **Lorraine Daston & Peter Galison** (*Objectivity*, 2007) : les normes d'objectivité ont une histoire, et elles sont des manières de trier.

---

## Références

- Bachelard, G. — *Le Nouvel Esprit scientifique* (1934).
- Daston, L. & Galison, P. — *Objectivity* (2007).
- Gadamer, H.-G. — *Vérité et Méthode* (1960).
- Hacking, I. — *Representing and Intervening* (1983).
- Kant, E. — *Critique de la raison pure* (1781).
- Kuhn, T. — *La Structure des révolutions scientifiques* (1962).
- Peirce, C. S. — Écrits sur l'abduction et la logique de la découverte.
- Peng, R. & Matsui, E. — *The Art of Data Science* (2015).
- Tukey, J. W. — « The Future of Data Analysis » (1962) ; *Exploratory Data Analysis* (1977).
- Wickham, H. — « Tidy Data » (2014) ; *R for Data Science* (avec G. Grolemund, 2017).
- Bourdieu, P. — *La Distinction* (1979) ; *Raisons pratiques* (1994).