import json
from pathlib import Path
import unittest

from civic_ontology import audit, changes, counts, prepare


def example(i):
    return json.loads((Path(__file__).parents[1] / f"examples/captures/{i}.json").read_text())


class TestReview(unittest.TestCase):
    def setUp(self):
        self.data = example(1)
        self.batch = self.data["batch"]
        self.row = self.batch["claims"][0]

    def test_change(self):
        diff = changes(audit(**self.data), audit(**example(2)))
        self.assertEqual(len(diff["added"]), 1)
        self.assertEqual(len(diff["no_longer_observed"]), 1)

    def test_scope_and_integrity(self):
        for section, key in [("source", "scope"), ("source", "id"), ("source", "text"),
                             ("ontology", "version"), ("batch", "schema")]:
            data = example(1)
            data[section][key] += "!"
            with self.assertRaises(ValueError):
                audit(**data)

    def test_rejections(self):
        for patch, reason in [({"quote": "fiction"}, "quote_mismatch"),
                              ({"relation": "invented"}, "unknown_relation"),
                              ({"start": -1}, "quote_mismatch"),
                              ({"object": ""}, "incomplete_claim"),
                              ({"quote_sha256": "bad"}, "quote_digest")]:
            self.batch["claims"] = [dict(self.row, **patch)]
            self.assertEqual(counts(audit(**self.data))["reject_" + reason], 1)

    def test_conditional_and_duplicate(self):
        self.batch["claims"] += [self.row, dict(self.row, conditions="winter")]
        report = audit(**self.data)
        self.assertEqual(counts(report)["claim"], 2)
        self.assertEqual(report["duplicates"], 1)
        self.assertFalse(report["publishable"])

    def test_wrong_semantics_still_require_review(self):
        self.row["object"] = "23:00"
        report = audit(**self.data)
        self.assertEqual(report["status"], "needs_review")
        self.assertEqual(counts(report)["time_not_in_quote"], 1)
        for time in ("9h", "9 h 00", "09:00"):
            self.row["object"] = time
            self.assertEqual(counts(audit(**self.data))["time_not_in_quote"], 0)

    def test_unicode_repeated(self):
        self.data["source"]["text"] = "Été 🚌 ici ici"
        envelope, request = prepare(self.data["ontology"], self.data["source"])
        self.assertNotIn("url", request)
        row = dict(relation="opens", quote="ici")
        self.data["batch"] = dict(envelope, claims=[row, dict(row, start=6)])
        result = counts(audit(**self.data))
        self.assertEqual(result["reject_ambiguous_quote"], 1)
        self.assertEqual(result["mention"], 1)
        self.assertEqual(result["claim"], 0)

    def test_replay(self):
        self.assertEqual(audit(**self.data), audit(**self.data))
        self.assertEqual(changes(audit(**self.data), audit(**self.data))["unchanged"], 1)

    def test_cross_scope_diff(self):
        report = audit(**self.data)
        other = audit(**self.data)
        other["source"]["scope"] = "other"
        with self.assertRaises(ValueError):
            changes(report, other)
