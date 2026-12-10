 Nous sommes vraiment désolées, nous venons tout juste de nous rendre compte que nous vous avons envoyé le mauvais mail nous en sommes vraiment confuses, il se trouve que nous avions préparé un premier mail avec des prompt avant le week-end. Ce week-end, nous avons modifié nos prompts et préparer un autre mail à vous envoyer aujourd'hui. Sans le faire exprès, nous avons cliqué sur le mauvais brouillon (l'ancien) et avons envoyé le mauvais mail. Nous nous en excusons et espérons surtout que cela n'a pas été trop couteux en terme d'éxécution. Vous trouverez dans ce mail la bonne version de nos prompts en pièce jointe, ainsi que quelques explications supplémentaires. Nous vous confirmons que le csv envoyé tout à l'heure par we transfer est celui sur lequel il faut annoter. 

    Prompt 1 : identification et exclusion des featurings, duos, groupes et collectifs, afin de ne conserver que les morceaux interprétés par des artistes individuels.
    Prompt 2 : annotation du score général d’amour (love_score, de 0 à 4).
    Prompt 3 : annotation des trois dimensions de la théorie triangulaire de Sternberg (intimacy, passion, commitment) et du contexte amoureux (love_context).
    Prompt 4 : recherche des années de naissance manquantes à l’aide d’un LLM disposant d’un accès à Internet, avec des sources vérifiables.

Le deuxième prompt sera appliqué au corpus filtré obtenu à l’issue du premier prompt. Les troisième et quatrième prompts seront ensuite appliqués à partir des résultats du deuxième, en ciblant uniquement les morceaux dans lesquels l’amour est présent et les artistes concernés dont l’année de naissance reste inconnue.

Pour la série de notebooks actuelle, seuls les prompts 1 à 3 sont dans le périmètre ; le prompt 4 est exclu.
Le prompt 1 part du corpus général `Rap/corpus.csv`.