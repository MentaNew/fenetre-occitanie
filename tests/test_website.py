"""The site build: numbers come from records/, and a record that contradicts itself stops the build. No network."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from website import build


class SiteBuildTest(unittest.TestCase):
    def test_tables_are_read_from_the_record(self):
        d = build.load()
        self.assertEqual([r["name"] for r in d["forecast"]],
                         ["Timestral-209M (Ours)", "Calendar 8-Week", "Calendar 52-Week", "Seasonal-Naive (t - 168 h)"])
        self.assertEqual(len(d["decision"]), 6)
        record = build.TEAM_README.read_text(encoding="utf-8")
        for row in d["forecast"] + d["decision"]:
            for key, value in row.items():
                if key != "name":
                    self.assertIn(f"{value:,.1f}", record, f"{row['name']}.{key}")

    def test_headline_is_derived_from_the_tables_and_stated_by_the_record(self):
        h = build.load()["headline"]
        self.assertEqual((h["pinball_gain_pct"], h["regret_saved_mw"]), (45.3, 204.2))

    def test_a_record_that_contradicts_itself_stops_the_build(self):
        text = build.TEAM_README.read_text(encoding="utf-8").replace("| 322.7 |", "| 300.0 |")
        with tempfile.TemporaryDirectory() as tmp:
            altered = Path(tmp) / "readme.md"
            altered.write_text(text, encoding="utf-8")
            with mock.patch.object(build, "TEAM_README", altered), self.assertRaises(ValueError):
                build.load()

    def test_build_writes_every_page_and_only_deletes_its_own_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "site"
            names = build.build(out)
            self.assertEqual(names, ["index.html", "demo.html", "results.html", "role.html", "limits.html"])
            for n in names:
                self.assertIn("Recorded, not live.", (out / n).read_text(encoding="utf-8"))
            self.assertIn("2,771.7", (out / "results.html").read_text(encoding="utf-8"))
            self.assertTrue((out / "screenshots" / "human-approval-gate.png").is_file())
            build.build(out)  # a rebuild replaces its own output
            foreign = Path(tmp) / "not-a-site"
            foreign.mkdir()
            with self.assertRaises(SystemExit):
                build.build(foreign)


if __name__ == "__main__":
    unittest.main()
