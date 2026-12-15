import json
import unittest

from toxicity_gemma4b import DIMENSIONS, parse_response, prepare_prompt, select_pilot


def make_row(index, words):
    return {
        "source_row_index": index,
        "doc_id": str(index),
        "artist": "",
        "title": "",
        "year": "",
        "word_count": words,
        "lyrics": "mot " * words,
    }


class ToxicityScoringTests(unittest.TestCase):
    def test_strict_json_scores_must_cover_all_dimensions(self):
        response = json.dumps({dimension: 4.5 for dimension in DIMENSIONS})
        self.assertEqual(
            parse_response(response),
            {dimension: 4.5 for dimension in DIMENSIONS},
        )
        with self.assertRaises(ValueError):
            parse_response('{"toxicity": 2}')

    def test_scores_outside_zero_to_ten_are_rejected(self):
        scores = {dimension: 2 for dimension in DIMENSIONS}
        scores["threat"] = 11
        with self.assertRaises(ValueError):
            parse_response(json.dumps(scores))

    def test_chat_template_batch_encoding_is_reduced_to_integer_token_ids(self):
        class FakeTokenizer:
            def apply_chat_template(self, messages, tokenize, add_generation_prompt):
                return {"input_ids": [2, 105, 107], "attention_mask": [1, 1, 1]}

        self.assertEqual(prepare_prompt(FakeTokenizer(), "paroles"), [2, 105, 107])

    def test_pilot_is_deterministic_and_includes_short_and_long_edges(self):
        rows = [make_row(index, 100) for index in range(120)]
        rows += [make_row(120 + index, index + 1) for index in range(6)]
        rows += [make_row(130 + index, 4001 + index) for index in range(6)]

        first = select_pilot(rows)
        second = select_pilot(rows)
        self.assertEqual(
            [(row["source_row_index"], row["pilot_stratum"]) for row in first],
            [(row["source_row_index"], row["pilot_stratum"]) for row in second],
        )
        self.assertEqual(len(first), 11)
        self.assertEqual(sum(row["pilot_stratum"] == "short_edge" for row in first), 5)
        self.assertEqual(sum(row["pilot_stratum"] == "long_edge" for row in first), 5)


if __name__ == "__main__":
    unittest.main()
