import unittest
import json
from unittest.mock import patch

from categorisation_lieux_rap_mistral import classifier_lot, collecter_termes, valider_reponse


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

    @patch("categorisation_lieux_rap_mistral.requests.post")
    def test_truncated_batch_is_split_and_single_failure_is_recorded(self, post):
        def repondre(*args, **kwargs):
            lot = json.loads(kwargs["json"]["messages"][1]["content"])
            reponse = unittest.mock.Mock()
            if len(lot) > 1 or lot[0]["id"] == 2:
                choix = {"finish_reason": "length"}
            else:
                choix = {"finish_reason": "stop", "message": {"content": json.dumps({
                    "classifications": [{"id": lot[0]["id"], "categorie": "FRANCE", "justification": "Lieu."}]
                })}}
            reponse.json.return_value = {"choices": [choix]}
            return reponse

        post.side_effect = repondre
        resultat = classifier_lot(
            [{"id": 1, "mention": "Paris"}, {"id": 2, "mention": "Autre"}],
            "consigne", "http://localhost", {}, "modele",
        )
        self.assertEqual([ligne["id"] for ligne in resultat], [1, 2])
        self.assertEqual(resultat[0]["categorie"], "FRANCE")
        self.assertEqual(resultat[1]["categorie"], "ECHEC_TECHNIQUE")
        self.assertEqual(resultat[1]["erreur"], "length")
        self.assertEqual(post.call_count, 3)

    @patch("categorisation_lieux_rap_mistral.requests.post")
    def test_other_finish_reasons_are_not_silently_skipped(self, post):
        post.return_value.json.return_value = {"choices": [{"finish_reason": "content_filter"}]}
        with self.assertRaisesRegex(ValueError, "content_filter"):
            classifier_lot([{"id": 1, "mention": "Paris"}], "consigne", "http://localhost", {}, "modele")


if __name__ == "__main__":
    unittest.main()
