"""Exercise the installed renderer with the real OpenAEO scorer."""

import base64
import csv
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]


class BuyerReportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.dump("brand", {"brand": "Lark", "domain": "lark.example", "aliases": ["Lark App"]})
        self.dump(
            "report",
            {
                "engines": ["alpha", "beta"],
                "actions": [
                    {
                        "action": "Explain pricing",
                        "why": "Buyer uncertainty",
                        "check": "Repeat the question.",
                        "ids": ["p01"],
                    }
                ],
            },
        )
        (self.root / "prompts.md").write_text(
            "| p01 | Which app? | best | buyer |\n| p02 | Which tool? | best | category |\n| b01 | Is Lark free? | branded | buyer |\n",
            encoding="utf-8",
        )
        for engine, keys in [
            ("alpha", ["p01", "p02", "b01"]),
            ("beta", ["p01", "p02"]),
            ("partial", ["p01"]),
        ]:
            folder = self.root / "answers" / engine
            folder.mkdir(parents=True)
            for q in keys:
                (folder / f"{q}.md").write_text(
                    "Lark App. </template><script>oops()</script> https://lark.example/path",
                    encoding="utf-8",
                )
        self.call("score_answers")
        self.output = self.root / "report.html"

    def call(self, script, ok=True):
        result = subprocess.run(
            [sys.executable, "-I", str(SCRIPTS / (script + ".py")), str(self.root)],
            capture_output=True,
            check=False,
            text=True,
        )
        self.assertEqual(result.returncode == 0, ok, result.stderr)
        return result.stderr

    def dump(self, key, data):
        (self.root / (key + ".json")).write_text(json.dumps(data), encoding="utf-8")

    def review(self):
        data = json.loads((self.root / "results.json").read_text(encoding="utf-8"))
        for a in data["answers"]:
            a["recommended"] = ["Lark App"] if a["engine"] != "beta" else []
        self.dump("results", data)
        self.call("score_answers")

    def test_review_gate(self):
        self.assertIn("Finish recommendation review", self.call("render_report", False))
        self.assertFalse(self.output.exists())

    def test_evidence(self):
        self.review()
        self.dump(
            "search",
            [
                {
                    "query_id": "Q01",
                    "query_tested": "Which app?",
                    "engine": "search",
                    "serp_results": [{"url": "https://lark.example/path"}],
                }
            ],
        )
        self.call("render_report")
        page = self.output.read_text(encoding="utf-8")
        self.assertIn("2<small> / 4</small>", page)
        self.assertIn("Additional samples", page)
        self.assertIn("Search results", page)
        self.assertIn("Branded checks", page)
        self.assertNotIn("<script>oops()", page)
        self.assertIn("&lt;script&gt;oops()", page)
        payload = re.search('data:text/csv;base64,([^"]+)', page)[1]
        rows = list(csv.DictReader(io.StringIO(base64.b64decode(payload).decode("utf-8-sig"))))
        self.assertEqual(len(rows), 7)
        self.assertFalse((self.root / "report.md").exists())
        self.assertNotIn("%%REPORT%%", page)

    def test_bad_reference(self):
        self.review()
        self.dump("report", {"actions": [{"action": "A", "why": "B", "check": "C", "ids": ["p99"]}]})
        self.assertIn("Unknown evidence ID", self.call("render_report", False))


if __name__ == "__main__":
    unittest.main()
