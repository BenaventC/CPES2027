import unittest

from categorisation_lieux_rap_mistral import collecter_termes, valider_reponse


class CategorisationTests(unittest.TestCase):
    def test_preserve_raw_variants_and_exclude_failures(self):
        annotations = [
            {"doc_id": 1, "statut": "ok", "entities": [
                {"mention": "Paris", "label": "LIEU_REEL", "normalized_place": "Paris"},
                {"mention": "Paris", "label": "LIEU_REEL"},
                {"mention": "paris", "label": "LIEU_REEL"},
                {"mention": " Paris ", "label": "LIEU_REEL"},
            ]},
            {"doc_id": 2, "statut": "echec", "entities": None},
        ]
        termes = {t["mention"]: t for t in collecter_termes(annotations)}
        self.assertEqual(set(termes), {"Paris", "paris", " Paris "})
        self.assertEqual(termes["Paris"]["occurrences"], 2)
        self.assertEqual(termes["Paris"]["chansons"], 1)

    def test_response_reordered_to_requested_ids(self):
        lignes = [
            {"id": 2, "categorie": "FRANCE", "justification": "Ville française."},
            {"id": 1, "categorie": "LIEU_GENERIQUE", "justification": "Type d'espace."},
        ]
        resultat = valider_reponse({"classifications": lignes}, [1, 2])
        self.assertEqual([ligne["id"] for ligne in resultat], [1, 2])

    def test_invalid_or_incomplete_classification_fails(self):
        valide = {"id": 1, "categorie": "FRANCE", "justification": "Ville française."}
        for lignes in [
            [], [valide, valide], [{**valide, "id": True}],
            [{**valide, "categorie": "INVENTE"}], [{**valide, "justification": ""}],
        ]:
            with self.subTest(lignes=lignes), self.assertRaises(ValueError):
                valider_reponse({"classifications": lignes}, [1])


if __name__ == "__main__":
    unittest.main()
