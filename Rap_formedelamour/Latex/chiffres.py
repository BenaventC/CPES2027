"""Génère chiffres.tex, les tableaux et pipeline.mmd à partir des résultats d'un run.

Usage : python chiffres.py [run]   (par défaut : « full » s'il existe, sinon le plus grand pilote)
"""
import re
import sys
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent
RESULTS = BASE.parent / 'data' / 'results'
PERFORMANCE = BASE.parent / 'data' / 'performance' / 'performance_runs.csv'
MODELE = 'Mistral Small 3.1 24B'

PIPELINE = '''---
config:
  theme: base
  themeVariables:
    primaryColor: "#FFFFFF"
    primaryTextColor: "#222222"
    primaryBorderColor: "#222222"
    lineColor: "#222222"
    secondaryColor: "#FFFFFF"
    tertiaryColor: "#FFFFFF"
    fontFamily: "Arial, sans-serif"
---
flowchart TB
    A["Corpus général · {corpus} morceaux"]
    B["P1 · Filtrage des solos · {solos} solos / {p1}"]
    X["Écartés : {indet} indéterminés, {exclus} exclus"]
    C["P2 · Score d'amour 0–4 · {amoureux} morceaux ≥ 3"]
    D["P3 · Sternberg et contexte · {p3} morceaux"]
    E["P4 · Popularité, IC bootstrap, triangle · {artistes} artistes"]
    A --> B --> C --> D --> E
    B -.-> X
'''


def choisir_run():
    if len(sys.argv) > 1:
        return sys.argv[1]
    if (RESULTS / 'p4_scores_par_quartile_full.csv').is_file():
        return 'full'
    pilotes = [int(m.group(1)) for f in RESULTS.glob('p4_scores_par_quartile_pilot*.csv')
               if (m := re.search(r'pilot(\d+)', f.name))]
    if not pilotes:
        raise SystemExit('Aucun résultat P4 : exécuter les notebooks avant de compiler.')
    return f'pilot{max(pilotes)}'


def nombre(valeur):
    return f'{int(valeur):,}'.replace(',', '\\,')


def decimal(valeur, chiffres=2):
    return f'{valeur:.{chiffres}f}'.replace('.', ',')


def lire(stem, run):
    return pd.read_csv(RESULTS / f'{stem}_{run}.csv', encoding='utf-8')


def tableau(chemin, entetes, lignes, alignement):
    corps = ' \\\\\n'.join(' & '.join(str(c) for c in ligne) for ligne in lignes)
    texte = (f'\\begin{{tabular}}{{{alignement}}}\n\\toprule\n{" & ".join(entetes)} \\\\\n\\midrule\n'
             f'{corps} \\\\\n\\bottomrule\n\\end{{tabular}}\n')
    (BASE / chemin).write_text(texte, encoding='utf-8')


def derniere_mesure(performance, etape, run):
    ligne = performance.loc[performance['etape'].eq(etape) & performance['run'].eq(run)].tail(1)
    return None if ligne.empty else ligne.iloc[0]


def espace_simple(valeur):
    return valeur.replace('\\,', ' ')


def main():
    run = choisir_run()
    corpus = pd.read_csv(BASE.parent.parent / 'corpus.csv', usecols=['doc_id'])
    p1 = lire('p1_annotations', run)
    solos, indet, exclus = (len(lire(nom, run)) for nom in ('p1_solos', 'p1_indetermines', 'p1_exclus'))
    p2 = lire('p2_annotations', run)
    repartition = lire('p2_repartition_love_score', run)
    p3 = lire('p3_annotations', run)
    distribution = lire('p3_distribution_scores', run)
    quartiles = lire('p4_scores_par_quartile', run)
    ic = lire('p4_scores_par_quartile_ic', run)
    top = lire('p4_top_artistes', run)
    ternaire = lire('p4_amour_ternaire_artistes', run)
    performance = pd.read_csv(PERFORMANCE, encoding='utf-8')

    n_amoureux = int(repartition.loc[repartition['love_score'] >= 3, 'nombre_morceaux'].sum())
    n_p2 = int(repartition['nombre_morceaux'].sum())
    libelle = 'Run complet' if run == 'full' else f'Pilote de {nombre(len(p1))} morceaux'
    macros = {
        'runlabel': run, 'runtitle': libelle, 'modele': MODELE,
        'nCorpus': nombre(len(corpus)), 'nPun': nombre(len(p1)),
        'nSolos': nombre(solos), 'nIndet': nombre(indet), 'nExclus': nombre(exclus),
        'nErrUn': nombre(int(p1['statut'].eq('erreur').sum())),
        'nPdeux': nombre(len(p2)), 'nErrDeux': nombre(int(p2['statut'].eq('erreur').sum())),
        'nAmoureux': nombre(n_amoureux), 'pctAmoureux': decimal(100 * n_amoureux / n_p2, 1),
        'nPtrois': nombre(len(p3)), 'nErrTrois': nombre(int(p3['statut'].eq('erreur').sum())),
        'nArtistes': nombre(len(ternaire)), 'nJoints': nombre(int(quartiles['morceaux'].sum())),
    }
    (BASE / 'chiffres.tex').write_text(
        '\n'.join(f'\\newcommand{{\\{nom}}}{{{valeur}}}' for nom, valeur in macros.items()) + '\n', encoding='utf-8')

    tableau('tab_p2.tex', ['Score', 'Morceaux', 'Part (\\%)'],
            [(int(r.love_score), nombre(r.nombre_morceaux), decimal(r.proportion_pct, 1)) for r in repartition.itertuples()], 'rrr')
    tableau('tab_p3.tex', ['Score', 'Intimité', 'Passion', 'Engag.'],
            [(int(r.score), decimal(r.Intimité_pct, 1), decimal(r.Passion_pct, 1), decimal(r.Engagement_pct, 1))
             for r in distribution.itertuples()], 'rrrr')
    fusion = quartiles.merge(ic, on='quartile')
    tableau('tab_p4.tex', ['Quartile', 'Morceaux', 'Degré moyen', 'IC 95 \\%', 'Part $\\geq 3$ (\\%)', 'IC 95 \\%'],
            [(r.quartile, nombre(r.morceaux), decimal(r.love_score_moyen),
              f'[{decimal(r.love_score_ic_bas)} ; {decimal(r.love_score_ic_haut)}]',
              decimal(r.part_amoureux, 1), f'[{decimal(r.part_amoureux_ic_bas, 1)} ; {decimal(r.part_amoureux_ic_haut, 1)}]')
             for r in fusion.itertuples()], 'lrrcrc')
    tableau('tab_top.tex', ['Artiste', 'Pages vues', 'Morc.', 'Degré', 'Part $\\geq 3$'],
            [(str(r.artist).replace('&', '\\&'), nombre(r.pageviews), int(r.morceaux), decimal(r.love_score_moyen),
              decimal(r.part_amoureux, 0)) for r in top.head(8).itertuples()], 'lrrrr')

    lignes_perf = []
    for etape, nom in (('p1', 'P1 filtrage'), ('p2', 'P2 score d\'amour'), ('p3', 'P3 Sternberg')):
        mesure = derniere_mesure(performance, etape, run)
        if mesure is not None:
            lignes_perf.append((nom, nombre(mesure['items_total']), int(mesure['batch_size']), int(mesure['concurrence']),
                                decimal(mesure['elapsed_seconds'] / 60, 1), decimal(mesure['items_per_second'])))
    tableau('tab_perf.tex', ['Étape', 'Morceaux', 'Lot', 'Requêtes en parallèle', 'Durée (min)', 'Morceaux/s'], lignes_perf, 'lrrrrr')

    (BASE / 'pipeline.mmd').write_text(PIPELINE.format(
        corpus=espace_simple(macros['nCorpus']), p1=espace_simple(macros['nPun']), solos=espace_simple(macros['nSolos']),
        indet=espace_simple(macros['nIndet']), exclus=espace_simple(macros['nExclus']), p2=espace_simple(macros['nPdeux']),
        amoureux=espace_simple(macros['nAmoureux']), p3=espace_simple(macros['nPtrois']),
        artistes=espace_simple(macros['nArtistes'])), encoding='utf-8')
    print(f'Chiffres générés pour le run « {run} ».')


if __name__ == '__main__':
    main()
