import unittest
from civic_ontology import prepare, audit
from civic_ontology.monitor import monitor


def page(doc="1", value="9h", scope="town", conditions="Saturday", rel="opens", **kwargs):
    ont = dict(version="1", relations={"opens": "Opening", "deadline": "Last day"})
    source = dict(id=doc, scope=scope, url="https://town.example/" + doc,
                  captured_at="2026-01-01", text="Counter " + value)
    batch, _ = prepare(ont, source)
    batch["claims"] = [dict(subject="Counter", relation=rel, object=value,
                            conditions=conditions, quote=source["text"])]
    return dict(report=audit(ont, source, batch), **kwargs)


def review(*pages, **kwargs):
    return monitor(pages, "2026-02-01", single=["opens"], clock=["opens"],
                   deadlines=["deadline"], **kwargs)


class Monitoring(unittest.TestCase):
    def test_recrawl(self):
        self.assertEqual(review(page())["counts"], {"recrawl_due": 1})
        self.assertEqual(review(page(verified_at="2026-01-30"))["counts"], {})
        self.assertIn("source_updated", review(page(updated_at="2026-01-31", interval_days=90))["counts"])

    def test_deadlines(self):
        for value, code in [("2026-01-31", "passed"), ("2026-02-01", "near"),
                            ("2026-02-15", "near"), ("May", "unclear")]:
            p = page(value=value, rel="deadline")
            self.assertIn("deadline_" + code, review(p)["counts"])
            p["archive"] = True
            self.assertNotIn("deadline_" + code, review(p)["counts"])
        result = review(page(value="2026-03-01", rel="deadline", interval_days=90))
        self.assertEqual(result["schedule"][0]["next_check"], "2026-02-15")

    def test_context(self):
        for p in (page("2", "09:00"), page("2", "10h", scope="other"),
                  page("2", "10h", conditions="Sunday"), page("2", "10h", archive=True)):
            self.assertNotIn("possible_conflict", review(page(), p)["counts"])
        p = page("2", "10h")
        self.assertIn("possible_conflict", review(page(), p)["counts"])
        p["validity"] = {p["report"]["items"][0]["id"]: {"through": "2026-01-31"}}
        self.assertNotIn("possible_conflict", review(page(), p)["counts"])
        with self.assertRaises(ValueError):
            review(page(), page())

    def test_link_states(self):
        def check(status, location=None, date="2026-02-01"):
            return dict(status=status, location=location, checked_at=date)
        targets = {"a": check(404), "b": check(403), "c": check(302, "/d"),
                   "d": check(301, "/c"), "e": check(503), "f": check(200),
                   "g": check(302, "/f"), "h": check(410, date="2025-01-01")}
        result = review(page(links=["a", "/a#same", "b", "c", "e", "f", "g", "h", "i"]),
                        checks={"https://town.example/" + k: v for k, v in targets.items()})
        self.assertEqual(result["links"], dict(missing=1, restricted=1, loop=1, unconfirmed=1,
                                              ok=1, redirected=1, recheck=1, unchecked=1))

    def test_group_by_scope_and_destination(self):
        checks = {"https://town.example/a": dict(status=410, checked_at="2026-01-31")}
        r = review(page(links=["a"]), page("2", links=["a"]),
                   page("3", scope="other", links=["a"]), checks=checks)
        self.assertEqual([x["references"] for x in r["targets"]], [2, 1])
        self.assertEqual(r["targets"][0]["documents"], ["1", "2"])
