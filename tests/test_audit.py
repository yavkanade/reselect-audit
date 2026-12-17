import csv
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from reselect_audit import CELLS, compare, read_csv, replay
from reselect_audit.__main__ import main
EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
class AuditTests(unittest.TestCase):
    def setUp(self):
        self.data = list(read_csv(EXAMPLES / "quick.csv"))
    def test_crossed_choices_and_sign(self):
        r = compare(self.data, "anchor")
        self.assertEqual(r["choices"]["A"], {"old": "blue", "new": "green", "training_items": 2})
        self.assertEqual(r["choices"]["B"]["new"], "blue")
        for field, expected in zip(CELLS, [15, 5, -6.25, -10]):
            self.assertAlmostEqual(r["cells"][field]["mean_pp"], expected)
    def test_selection_does_not_read_test_fold(self):
        decisions = compare(self.data, "anchor")["choices"]
        for row in self.data:
            if row["fold"] == "A":
                row["old"] = row["new"] = int(row["model"] == "green")
        after = compare(self.data, "anchor")["choices"]
        self.assertEqual(decisions["A"], after["A"])
        self.assertNotEqual(decisions["B"], after["B"])
    def test_unmodified_grader(self):
        for row in self.data:
            row["new"] = row["old"]
        for v in compare(self.data, "anchor")["changes"].values():
            self.assertEqual(v["mean_pp"], 0)
            self.assertEqual(v["ci95_pp"], [0, 0])
    def test_lexical_tie_and_order(self):
        for row in self.data:
            row["old"] = 0.5
        r = compare(self.data, "anchor")
        self.assertEqual(r, compare(reversed(self.data), "anchor"))
        self.assertTrue(all(v["old"] == "blue" for v in r["choices"].values()))
    def test_baseline_is_rescored(self):
        for row in self.data:
            row["old"] = 0
            row["new"] = int(row["model"] == "anchor")
        r = compare(self.data, "anchor")
        self.assertEqual(r["changes"]["scoring"]["mean_pp"], -100)
        self.assertEqual(r["changes"]["selection"]["mean_pp"], 0)
    def test_archive(self):
        r = replay(read_csv(EXAMPLES / "scorio_contrasts.csv"))
        self.assertEqual(r["n"], 118)
        self.assertEqual([f["n"] for f in r["folds"].values()], [29, 30, 29, 30])
        for k, v in zip(CELLS, [5.5974600793, 4.1954431563, 1.8879319423, -0.7747187393]):
            self.assertAlmostEqual(r["cells"][k]["mean_pp"], v)
        self.assertAlmostEqual(r["cells"]["new_new"]["ci95_pp"][0], -3.1529, places=3)
        change = r["changes"]
        self.assertAlmostEqual(
            change["selection"]["mean_pp"] + change["scoring"]["mean_pp"],
            change["total"]["mean_pp"],
        )
        self.assertAlmostEqual(change["reselect_after_rescoring"]["mean_pp"], -4.9701618957)
    def test_single_item_and_weighting(self):
        a = {"fold": "A", "item": "00", **dict.fromkeys(CELLS, 0)}
        b = {"fold": "B", "item": 0, **dict.fromkeys(CELLS, 1)}
        self.assertIsNone(replay([a])["cells"]["new_old"]["ci95_pp"])
        self.assertAlmostEqual(
            replay([a, b, dict(b, item=1)])["cells"]["new_old"]["mean_pp"], 200 / 3
        )
        for rows in ([], [a, a], [dict(a, new_new=2)]):
            with self.assertRaises(ValueError):
                replay(rows)
    def test_reject_bad_data(self):
        for change in (
            {"new": float("nan")},
            {"old": "inf"},
            {"old": 1.1},
            {"old": -0.1},
            {"item": " "},
            {"model": None},
            {"fold": ""},
            {"old": "x"},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                compare([dict(self.data[0], **change), *self.data[1:]], "anchor")
        for rows in (self.data[1:], self.data[:6], self.data + self.data, []):
            with self.assertRaises(ValueError):
                compare(rows, "anchor")
        with self.assertRaises(ValueError):
            compare(self.data, "unknown")
    def test_csv(self):
        self.assertEqual(self.data[0]["item"], "01")
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "data.csv"
            for bad in ("a,a\n1,2", "a,b\n1", "a\n1,2", 'a,b\n"1,2'):
                p.write_text(bad, encoding="utf8")
                with self.assertRaises((ValueError, csv.Error)):
                    list(read_csv(p))
    def test_cli(self):
        output = io.StringIO()
        with redirect_stdout(output):
            main(["compare", str(EXAMPLES / "quick.csv"), "--baseline", "anchor", "--json"])
        self.assertEqual(json.loads(output.getvalue())["n"], 4)
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as err:
            main(["replay", str(EXAMPLES / "quick.csv")])
        self.assertEqual(err.exception.code, 2)
