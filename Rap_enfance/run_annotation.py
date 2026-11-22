"""Exécution batch de l'annotation enfance — réutilise les cellules du carnet.

Usage : python run_annotation.py [N | full]
  N     pilote sur N chansons (défaut 25)
  full  corpus complet

Reprise : les annotations sont écrites au fil de l'eau dans un JSONL ;
relancer le script saute les chansons déjà annotées avec succès.
"""
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import pandas as pd
from tqdm.auto import tqdm

PROJECT_DIR = Path(__file__).resolve().parent
NOTEBOOK = PROJECT_DIR / 'annotations_enfance_mistral.ipynb'

# ---- Réutilisation des cellules du carnet (une seule source de vérité) ----
nb = json.load(open(NOTEBOOK, encoding='utf-8'))
cellules = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']


def cellule(marqueur):
    """Renvoie la première cellule de code contenant le marqueur."""
    return next(s for s in cellules if marqueur in s)


ns: dict = {}
for marqueur in ('PARAMÈTRES À RÉGLER', 'def numeroter_paroles', 'CATEGORIES = ',
                 'def contrainte_pour', 'reponse = requests.get', 'def valider_annotation',
                 'def annoter_chanson', 'def retrouver_citations'):
    exec(cellule(marqueur), ns)

CATEGORIES = ns['CATEGORIES']
RESULTS_DIR, PERF_DIR, IMAGES_DIR = ns['RESULTS_DIR'], ns['PERF_DIR'], ns['IMAGES_DIR']
numeroter_paroles = ns['numeroter_paroles']
annoter_chanson = ns['annoter_chanson']
retrouver_citations = ns['retrouver_citations']

# ---- Sélection ----
corpus = pd.read_csv(ns['CSV_PROPRE'], encoding='utf-8')
arg = sys.argv[1] if len(sys.argv) > 1 else '25'
if arg == 'full':
    selection = corpus.reset_index(drop=True)
    label = f'full_{len(selection)}'
else:
    selection = corpus.sample(n=int(arg), random_state=ns['SEED']).reset_index(drop=True)
    label = f'pilot_{len(selection)}'
print(f'Sélection : {len(selection)} chansons | label : {label}', flush=True)

# ---- Reprise depuis le JSONL ----
JSONL = RESULTS_DIR / f'mistral_enfance_annotations_{label}.jsonl'
faits: dict = {}
if JSONL.exists():
    with open(JSONL, encoding='utf-8') as f:
        for ligne in f:
            r = json.loads(ligne)
            if r['statut'] == 'ok':
                faits[r['row_id']] = r
    print(f'Reprise : {len(faits)} chansons déjà annotées dans {JSONL.name}', flush=True)

numerotees = [numeroter_paroles(p) for p in selection['lyrics']]
a_faire = [i for i in range(len(selection))
           if int(selection.loc[i, 'row_id']) not in faits]
print(f'À annoter : {len(a_faire)} chansons', flush=True)

# ---- Boucle d'annotation (écriture incrémentale) ----
debut_run = time.perf_counter()
if a_faire:
    with open(JSONL, 'a', encoding='utf-8') as sortie, \
         ThreadPoolExecutor(max_workers=ns['MAX_WORKERS']) as pool, \
         tqdm(total=len(a_faire), desc='Annotation', unit='chansons',
              mininterval=30, file=sys.stdout) as barre:
        futures = {pool.submit(annoter_chanson, numerotees[i][0], len(numerotees[i][1]),
                               selection.loc[i, 'title']): i for i in a_faire}
        for futur in as_completed(futures):
            i = futures[futur]
            annotation, statut, erreur, essais, secondes = futur.result()
            ligne = selection.loc[i]
            r = {'row_id': int(ligne['row_id']), 'artist': ligne['artist'],
                 'title': ligne['title'], 'year': ligne['year'],
                 'n_words': int(ligne['n_words']), 'n_lignes': len(numerotees[i][1]),
                 'annotation': annotation, 'statut': statut, 'erreur': erreur,
                 'essais': essais, 'secondes': round(secondes, 2)}
            sortie.write(json.dumps(r, ensure_ascii=False, default=str) + '\n')
            sortie.flush()
            faits[r['row_id']] = r if statut == 'ok' else faits.get(r['row_id'], r)
            barre.update(1)
duree_run = max(time.perf_counter() - debut_run, 1e-9)

# ---- Assemblage dans l'ordre de la sélection ----
resultats = [faits[int(selection.loc[i, 'row_id'])] for i in range(len(selection))
             if int(selection.loc[i, 'row_id']) in faits]
manquants = len(selection) - len(resultats)
echecs = [r for r in resultats if r['statut'] != 'ok']
print(f'{len(resultats)} résultats | {len(echecs)} échec(s) | {manquants} manquant(s)', flush=True)

# ---- Performance ----
if a_faire:
    debit = len(a_faire) / duree_run * 60
    perf = pd.DataFrame([{
        'label': label, 'modele': ns['MODEL'], 'chansons': len(a_faire),
        'echecs': len(echecs), 'duree_s': round(duree_run, 1),
        'chansons_par_min': round(debit, 2), 'max_workers': ns['MAX_WORKERS'],
        'max_tokens': ns['MAX_TOKENS'], 'seed': ns['SEED'],
        'extrapolation_corpus_complet_h': round(len(corpus) / debit / 60, 2),
    }])
    perf.to_csv(PERF_DIR / f'mistral_enfance_{label}_report.csv', index=False)
    print(perf.T.to_string(header=False), flush=True)

# ---- Exports (mêmes formats que le carnet, sections 7 à 9) ----
index_par_rowid = {int(selection.loc[i, 'row_id']): i for i in range(len(selection))}
plat = []
for r in resultats:
    lignes_chanson = numerotees[index_par_rowid[r['row_id']]][1]
    citations = retrouver_citations(r['annotation'], lignes_chanson)
    r['citations'] = citations
    r['incertains'] = r['annotation']['incertains']
    for cat, items in citations.items():
        for item in items:
            plat.append({'row_id': r['row_id'], 'artist': r['artist'], 'title': r['title'],
                         'year': r['year'], 'categorie': cat, 'ligne': item['ligne'],
                         'citation': item['citation'], 'incertain': cat in r['incertains']})
df_plat = pd.DataFrame(plat)
with open(RESULTS_DIR / f'mistral_enfance_annotations_{label}.json', 'w', encoding='utf-8') as f:
    json.dump(resultats, f, indent=2, ensure_ascii=False, default=str)
df_plat.to_csv(RESULTS_DIR / f'mistral_enfance_citations_{label}.csv', index=False, encoding='utf-8')
print(f'{len(df_plat)} citations exportées.', flush=True)

# ---- Contrôles et figures (cellules du carnet, sections 8 et 9) ----
ns.update(resultats=resultats, echecs=echecs, df_plat=df_plat, label=label)
exec(cellule('sans_annotation'), ns)
exec(cellule('def nouvelle_figure'), ns)
exec(cellule('couverture_categories_'), ns)
exec(cellule('volume_citations_categories_'), ns)
exec(cellule('cooccurrences_categories_'), ns)
print('Terminé.', flush=True)
