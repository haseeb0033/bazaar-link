import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from link import assign, parse, read, reconcile
from evaluate import fixture, measure, pipeline


class Tests(unittest.TestCase):
    def test_units(self):
        self.assertEqual(parse("Cheeni 0.5kg"), parse("sugar 500gm"))
        self.assertNotEqual(parse("milk 1L"), parse("milk 2 x 500ml"))

    def test_uncertain_formats(self):
        for title in ["oil", "milk 1l + 50ml", "tea 0g", "123", "rice 2kg pack 3"]:
            self.assertIsNone(parse(title)[1])

    def test_global_assignment(self):
        scores = np.array([[.94, .91], [.93, .1], [.1, .2]])
        cols = assign(scores, .8)
        self.assertEqual(list(cols[:2]), [1, 0])
        self.assertGreaterEqual(cols[2], 2)

    def test_competing_rows(self):
        records = reconcile({"K": "Alpha milk 1l"}, {"1":"Alpha milk 1L", "2":"Alpha doodh 1000ml"})
        self.assertTrue(all(r["suggestion"] is None for r in records))

    def test_duplicate_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"data.csv"
            path.write_text("id,title\na,rice\na,oil\n")
            with self.assertRaises(ValueError):
                read(path)

    def test_cli(self):
        out = subprocess.check_output([sys.executable, "link.py", "catalog.csv", "incoming.csv"])
        self.assertEqual(json.loads(out), json.loads(Path("demo.json").read_text()))
        self.assertEqual([r["suggestion"] for r in json.loads(out)], ["S10", "M20", None, None, None])

    def test_no_write(self):
        catalog = {"K": "alpha salt 1kg"}
        before = catalog.copy()
        reconcile(catalog, {"A":"alpha namak 1kg"})
        self.assertEqual(before, catalog)

    def test_unseen_fixture(self):
        result = measure(pipeline, fixture(["Cedarport"]), .8)
        self.assertEqual(sum(result[x] for x in ("correct","wrong","deferred")), 13)
        self.assertGreater(result["correct"], 4)


class QualifierTests(unittest.TestCase):
    def test_bidirectional(self):
        plain = "Noor Doodh 1L"
        for suffix in [" UHT", " lactose-free", " کم چکنائی", " \u0301", " low fat"]:
            for a, b in [(plain, plain+suffix), (plain+suffix, plain)]:
                with self.subTest(a=a, b=b):
                    self.assertIsNone(reconcile({"a":a},{"b":b})[0]["suggestion"])

    def test_positive_controls(self):
        for suffix in ["", " UHT"]:
            a, b = "Noor milk 1000ml"+suffix, "Noor Doodh 1L"+suffix
            for left, right in [(a,b),(b,a)]:
                self.assertEqual(reconcile({"a":left},{"b":right})[0]["suggestion"], "a")
