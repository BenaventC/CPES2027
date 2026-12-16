import ast
import csv
import json
import tempfile
import unittest
from pathlib import Path

import jsonschema
import nbformat
import pandas as pd
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = nbformat.read(ROOT / 'annotation_figurestyle_mistral.ipynb', as_version=4)
TEST_TEMP_ROOT = Path.home()


def charger_definitions():
    namespace = {}
    imports = next(cell.source for cell in NOTEBOOK.cells if cell.cell_type == 'code' and cell.source.startswith('from collections import Counter'))
    exec(imports, namespace)
    codes = next(cell.source for cell in NOTEBOOK.cells if cell.cell_type == 'code' and cell.source.startswith('FIGURES ='))
    namespace['FIGURES'] = ast.literal_eval(ast.parse(codes).body[0].value)
    namespace.update(
        MAX_FIGURES=8,
        RUN_ID='run-test',
        ANALYSIS_FIGURES=[
            'comparaison', 'métaphore', 'hyperbole', 'antithèse', 'parallélisme',
            'anaphore', 'allitération', 'assonance', 'paronomase', 'no_figure',
        ],
    )
    names = (
        'empreinte_json', 'construire_strophes', 'iterer_strophes', 'schema_annotations',
        'valider_annotations', 'indexer_checkpoint', 'strophes_a_traiter', 'exporter_resultats',
        'construire_prompt', 'classer_periode', 'parser_figures',
        'construire_matrice_cooccurrence', 'mesurer_associations_cooccurrence',
    )
    for cell in NOTEBOOK.cells:
        if cell.cell_type == 'code' and cell.source.startswith(tuple(f'def {name}(' for name in names)):
            exec(cell.source, namespace)
    return namespace


def annotation(code='no_figure', justification='La lecture est littérale.'):
    return {'figure': code, 'justification': justification}


def record(task):
    return {'run_id': 'run-test', **task, 'annotations': [annotation()], 'tentatives': 1}


class FigureStyleTests(unittest.TestCase):
    def setUp(self):
        self.ns = charger_definitions()
        self.data = pd.DataFrame([
            {
                'source_row': 0, 'doc_id': 'A', 'artist': 'Artiste', 'title': 'Titre',
                'year': '2020', 'lyrics': '[Couplet 1]\nUn\nDeux\nTrois\n\n[Refrain]\nQuatre',
            },
            {'source_row': 1, 'doc_id': 'B', 'artist': 'Artiste', 'title': 'Autre', 'year': '', 'lyrics': 'Cinq'},
        ])

    def test_decoupage_en_strophes_entieres(self):
        self.data.loc[1, 'lyrics'] = '\n'.join(f'Ligne {i}' for i in range(12))
        tasks = list(self.ns['iterer_strophes'](self.data))
        self.assertEqual([task['task_id'] for task in tasks], ['A:S1', 'A:S2', 'B:S1'])
        self.assertEqual([line['ligne_source'] for line in tasks[0]['lignes']], [2, 3, 4])
        self.assertEqual(len(tasks[2]['lignes']), 12)
        self.ns['PROMPT'] = 'Strophe : {strophe_json}'
        prompt = self.ns['construire_prompt'](tasks[2])
        self.assertEqual(json.loads(prompt.removeprefix('Strophe : ')), [f'Ligne {i}' for i in range(12)])

    def test_periodes_de_sortie_et_annee_inconnue(self):
        classer = self.ns['classer_periode']
        cas = {
            '1999': 'Avant 2000',
            '2000': '2000–2009',
            '2009': '2000–2009',
            '2010': '2010–2019',
            '2019': '2010–2019',
            '2020': '2020 et après',
            '': 'Année inconnue',
            'indisponible': 'Année inconnue',
        }
        for annee, periode in cas.items():
            with self.subTest(annee=annee):
                self.assertEqual(classer(annee), periode)

    def test_definition_complete_de_la_paronomase_dans_le_prompt(self):
        prompt = (ROOT / 'prompt_figures_lots.txt').read_text(encoding='utf-8')
        self.assertIn('dans une même phrase ou un même vers', prompt)
        self.assertIn("à l'orthographe", prompt)
        self.assertIn('aux sens différents', prompt)

    def test_occurrences_preservees_et_no_figure_exclusive(self):
        parser = self.ns['parser_figures']
        figures = [
            {'figure': 'métaphore', 'justification': 'Première image.'},
            {'figure': 'métaphore', 'justification': 'Deuxième image.'},
        ]
        self.assertEqual(parser(json.dumps(figures, ensure_ascii=False)), ['métaphore', 'métaphore'])
        self.assertEqual(
            parser(json.dumps([annotation()], ensure_ascii=False)),
            ['no_figure'],
        )
        with self.assertRaises(ValueError):
            parser(json.dumps([annotation(), annotation('hyperbole')], ensure_ascii=False))

    def test_cooccurrence_binaire_par_strophe(self):
        construire = self.ns['construire_matrice_cooccurrence']
        presence, cooccurrence = construire([
            ['anaphore', 'anaphore', 'métaphore'],
            ['anaphore'],
            ['no_figure'],
        ])
        self.assertEqual(presence['anaphore'].tolist(), [1, 1, 0])
        self.assertEqual(cooccurrence.loc['anaphore', 'anaphore'], 2)
        self.assertEqual(cooccurrence.loc['anaphore', 'métaphore'], 1)
        self.assertNotIn('no_figure', cooccurrence.columns)

    def test_mesures_association_tiennent_compte_des_frequences_marginales(self):
        presence, cooccurrence = self.ns['construire_matrice_cooccurrence']([
            ['anaphore', 'métaphore'],
            ['anaphore'],
            ['no_figure'],
        ])
        associations = self.ns['mesurer_associations_cooccurrence'](presence, cooccurrence)
        paire = associations.loc[
            (
                associations['figure_1'].eq('anaphore')
                & associations['figure_2'].eq('métaphore')
            )
            | (
                associations['figure_1'].eq('métaphore')
                & associations['figure_2'].eq('anaphore')
            )
        ].iloc[0]
        self.assertEqual(paire['strophes_ensemble'], 1)
        self.assertAlmostEqual(paire['lift'], 1.5)
        self.assertAlmostEqual(paire['jaccard_pct'], 50.0)
        self.assertAlmostEqual(paire['phi'], 0.5)

    def test_validation_de_la_liste_et_des_justificatifs(self):
        valider = self.ns['valider_annotations']
        schema = self.ns['schema_annotations']()
        valid = {'figures': [annotation(code) for code in self.ns['FIGURES'][:8]]}
        self.assertEqual(valider(valid), valid)
        jsonschema.validate(valid, schema)
        occurrences = {'figures': [
            annotation('métaphore', 'Première image.'),
            annotation('métaphore', 'Autre image.'),
        ]}
        self.assertEqual(valider(occurrences), occurrences)
        jsonschema.validate(occurrences, schema)
        invalid = [
            {'figures': []},
            {'figures': [annotation(code) for code in self.ns['FIGURES'][:9]]},
            {'figures': [annotation('no_figure'), annotation('hyperbole')]},
            {'figures': [annotation('hyperbole'), annotation('hyperbole')]},
            {'figures': [annotation('figure_inconnue')]},
            {'figures': [annotation(justification='  ')]},
            {'figures': [annotation(justification='x' * 241)]},
        ]
        for value in invalid:
            with self.subTest(value=value), self.assertRaises(ValueError):
                valider(value)
        with self.assertRaises(jsonschema.ValidationError):
            jsonschema.validate(invalid[1], schema)

    def test_checkpoint_reprise_et_export_ordonne(self):
        tasks = list(self.ns['iterer_strophes'](self.data))
        with tempfile.TemporaryDirectory(dir=TEST_TEMP_ROOT) as directory:
            directory = Path(directory)
            checkpoint = directory / 'checkpoint.jsonl'
            output = directory / 'strophes.csv'
            with checkpoint.open('w', encoding='utf-8') as stream:
                for task in reversed(tasks):
                    entry = record(task)
                    if task['task_id'] == 'A:S1':
                        entry['annotations'] = [
                            annotation('métaphore', 'Première image.'),
                            annotation('métaphore', 'Autre image.'),
                        ]
                    stream.write(json.dumps(entry, ensure_ascii=False) + '\n')
            self.ns.update(CHECKPOINT=checkpoint, STANZAS_OUTPUT=output)
            index = self.ns['indexer_checkpoint'](checkpoint)
            self.assertEqual(list(self.ns['strophes_a_traiter'](self.data, index)), [])
            count, counts, songs = self.ns['exporter_resultats'](self.data, index)
            self.assertEqual(count, 3)
            self.assertEqual(counts['no_figure'], 2)
            self.assertEqual(counts['métaphore'], 1)
            self.assertEqual(songs['no_figure'], {'A', 'B'})
            with output.open(encoding='utf-8-sig', newline='') as stream:
                rows = list(csv.DictReader(stream))
            self.assertNotIn('strophe', rows[0])
            self.assertNotIn('lyrics', rows[0])
            self.assertEqual([row['document_id'] for row in rows], ['A', 'A', 'B'])
            self.assertEqual(len(json.loads(rows[0]['figures_json'])), 2)
            self.assertEqual((rows[0]['ligne_debut'], rows[0]['ligne_fin'], rows[0]['nombre_vers']), ('2', '4', '3'))
            changed = self.data.copy()
            changed.loc[0, 'lyrics'] += '\nChangement'
            with self.assertRaises(ValueError):
                list(self.ns['strophes_a_traiter'](changed, index))
            incompatible = record(tasks[0])
            incompatible['run_id'] = 'ancien-pilote-par-vers'
            checkpoint.write_text(json.dumps(incompatible, ensure_ascii=False) + '\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'Checkpoint incompatible'):
                self.ns['indexer_checkpoint'](checkpoint)
            checkpoint.write_text(json.dumps(record(tasks[0]), ensure_ascii=False) + '\n', encoding='utf-8')
            with checkpoint.open('a', encoding='utf-8') as stream:
                stream.write(json.dumps(record(tasks[0]), ensure_ascii=False) + '\n')
            with self.assertRaises(ValueError):
                self.ns['indexer_checkpoint'](checkpoint)

    def test_remplacement_uniquement_apres_validation(self):
        source = next(
            cell.source for cell in NOTEBOOK.cells
            if cell.cell_type == 'code' and cell.source.startswith('if N_SAMPLE is not None and n_failed_strophes:')
        )
        with tempfile.TemporaryDirectory(dir=TEST_TEMP_ROOT) as directory:
            root = Path(directory)
            stage, final = root / 'stage', root / 'final'
            stage.mkdir()
            final.mkdir()
            files = {
                name: stage / filename for name, filename in (
                    ('CHECKPOINT', 'checkpoint_pilot2000.jsonl'), ('REJETS', 'rejets_pilot2000.jsonl'),
                    ('STANZAS_OUTPUT', 'strophes_pilot2000.csv'), ('ERRORS_OUTPUT', 'erreurs_pilot2000.csv'),
                    ('STATS_OUTPUT', 'stats_pilot2000.csv'), ('REPORT_OUTPUT', 'report_pilot2000.json'),
                    ('FIGURE_OUTPUT', 'figures_pilot2000.png'),
                )
            }
            for name in ('CHECKPOINT', 'ERRORS_OUTPUT', 'STATS_OUTPUT'):
                files[name].write_text('nouveau', encoding='utf-8')
            files['STANZAS_OUTPUT'].write_text('id\n1\n', encoding='utf-8')
            files['REPORT_OUTPUT'].write_text('{"status": "incomplete"}', encoding='utf-8')
            Image.new('RGB', (1, 1)).save(files['FIGURE_OUTPUT'])
            ancien_checkpoint = final / 'annotation_figurestyle_mistral_checkpoint_pilot.jsonl'
            anciens_rejets = final / 'annotation_figurestyle_mistral_rejets_pilot.jsonl'
            ancien_checkpoint.write_text('ancien', encoding='utf-8')
            anciens_rejets.write_text('ancien rejet', encoding='utf-8')
            self.ns.update(files)
            self.ns.update(
                N_SAMPLE=2000, n_failed_strophes=0, n_strophes_total=1, RUN_LABEL='pilot2000',
                FINAL_RESULTS=final, FINAL_PERFORMANCE=final, FINAL_IMAGES=final,
            )
            with self.assertRaises(ValueError):
                exec(source, self.ns)
            self.assertEqual(ancien_checkpoint.read_text(), 'ancien')
            self.assertTrue(anciens_rejets.exists())
            files['REPORT_OUTPUT'].write_text('{"status": "completed"}', encoding='utf-8')
            exec(source, self.ns)
            self.assertEqual((final / 'checkpoint_pilot2000.jsonl').read_text(), 'nouveau')
            self.assertEqual(ancien_checkpoint.read_text(), 'ancien')
            self.assertTrue(anciens_rejets.exists())
            self.assertFalse((final / 'rejets_pilot2000.jsonl').exists())

    def test_ancien_pilote_supprime_apres_validation_complete_des_analyses(self):
        source = next(
            cell.source for cell in NOTEBOOK.cells
            if cell.cell_type == 'code' and cell.source.startswith('ANALYSIS_OUTPUTS_TO_VALIDATE = [')
        )
        with tempfile.TemporaryDirectory(dir=TEST_TEMP_ROOT) as directory:
            project = Path(directory) / 'project'
            results = project / 'data' / 'results'
            performance = project / 'data' / 'performance'
            images = project / 'images'
            for path in (results, performance, images):
                path.mkdir(parents=True)

            old_checkpoint = results / 'annotation_figurestyle_mistral_checkpoint_pilot.jsonl'
            old_checkpoint.write_text('ancien pilote', encoding='utf-8')
            namespace = {
                **self.ns,
                'ANALYSIS_PROJECT': project,
                'ANALYSIS_RESULTS': results,
                'ANALYSIS_PERFORMANCE': performance,
                'ANALYSIS_IMAGES': images,
                'ANALYSIS_RUN_LABEL': 'pilot2000',
                'ANALYSIS_N_SAMPLE': 2000,
                'ANALYSIS_PARTIAL': False,
                'ANALYSIS_PERIODS': ['Avant 2000', '2000–2009', '2010–2019', '2020 et après', 'Année inconnue'],
                'ANALYSIS_FIGURES': [
                    'comparaison', 'métaphore', 'hyperbole', 'antithèse', 'parallélisme',
                    'anaphore', 'allitération', 'assonance', 'paronomase', 'no_figure',
                ],
            }
            namespace['ANALYSIS_REPORT_PATH'] = performance / 'annotation_figurestyle_mistral_report_pilot2000.json'
            namespace['ANALYSIS_STROPHES_PATH'] = results / 'annotation_figurestyle_mistral_strophes_pilot2000.csv'
            namespace['ANALYSIS_GLOBAL_STATS_PATH'] = performance / 'stats_globales_annotation_figurestyle_mistral_pilot2000.csv'
            namespace['ANALYSIS_PERIOD_STATS_PATH'] = performance / 'stats_periode_annotation_figurestyle_mistral_pilot2000.csv'
            namespace['ANALYSIS_FIGURE_STATS_PATH'] = performance / 'stats_figures_annotation_figurestyle_mistral_pilot2000.csv'
            namespace['ANALYSIS_COOCCURRENCE_PATH'] = results / 'cooccurrence_strophes_annotation_figurestyle_mistral_pilot2000.csv'
            namespace['ANALYSIS_ASSOCIATIONS_PATH'] = results / 'cooccurrence_associations_annotation_figurestyle_mistral_pilot2000.csv'
            namespace['ANALYSIS_UMAP_PATH'] = results / 'umap_figures_annotation_figurestyle_mistral_pilot2000.csv'
            namespace['ANALYSIS_PERIOD_FIGURE_PATH'] = images / 'stats_periode_annotation_figurestyle_mistral_pilot2000.png'
            namespace['ANALYSIS_COOCCURRENCE_FIGURE_PATH'] = images / 'cooccurrence_phi_annotation_figurestyle_mistral_pilot2000.png'
            namespace['ANALYSIS_UMAP_FIGURE_PATH'] = images / 'umap_figures_annotation_figurestyle_mistral_pilot2000.png'

            namespace['ANALYSIS_REPORT_PATH'].write_text(
                json.dumps({'status': 'completed', 'requested_songs': 2000}), encoding='utf-8',
            )
            namespace['ANALYSIS_STROPHES_PATH'].write_text('document_id,year\nA,2020\n', encoding='utf-8')
            (results / 'annotation_figurestyle_mistral_stats_pilot2000.csv').write_text('figure\n', encoding='utf-8')
            pd.DataFrame([{'Indicateur': 'Chansons retenues', 'Valeur': 2000}]).to_csv(
                namespace['ANALYSIS_GLOBAL_STATS_PATH'], index=False,
            )
            pd.DataFrame({'Période': namespace['ANALYSIS_PERIODS']}).to_csv(
                namespace['ANALYSIS_PERIOD_STATS_PATH'], index=False,
            )
            pd.DataFrame({'Figure': namespace['ANALYSIS_FIGURES']}).to_csv(
                namespace['ANALYSIS_FIGURE_STATS_PATH'], index=False,
            )
            pd.DataFrame(0, index=range(9), columns=range(9)).to_csv(namespace['ANALYSIS_COOCCURRENCE_PATH'])
            pd.DataFrame({'figure_1': ['a'] * 36, 'figure_2': ['b'] * 36}).to_csv(
                namespace['ANALYSIS_ASSOCIATIONS_PATH'], index=False,
            )
            pd.DataFrame({'Figure': ['a', 'b', 'c']}).to_csv(namespace['ANALYSIS_UMAP_PATH'], index=False)
            for path in (
                namespace['ANALYSIS_PERIOD_FIGURE_PATH'],
                namespace['ANALYSIS_COOCCURRENCE_FIGURE_PATH'],
                images / 'annotation_figurestyle_mistral_figures_pilot2000.png',
            ):
                Image.new('RGB', (1, 1)).save(path)

            with self.assertRaises(FileNotFoundError):
                exec(source, namespace)
            self.assertTrue(old_checkpoint.exists())

            Image.new('RGB', (1, 1)).save(namespace['ANALYSIS_UMAP_FIGURE_PATH'])
            exec(source, namespace)
            self.assertFalse(old_checkpoint.exists())


if __name__ == '__main__':
    unittest.main()
