"""Run from the project folder: python3 -m unittest discover tests"""
import json, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check_bills, update_bills as u

def fx(name):
    return json.loads((ROOT / "tests/fixtures" / name).read_text())

REAL = {"slug": "epic", "bill_number": "S. 832", "congress": 119, "is_sample": False}

class Parse(unittest.TestCase):
    def test_numbers(self):
        for text, want in [("S. 832", ("s", "832")), ("H.R. 1492", ("hr", "1492")), ("HR 1", ("hr", "1")),
                           ("H.J. Res. 5", ("hjres", "5")), ("S.J.Res. 12", ("sjres", "12"))]:
            self.assertEqual(u.parse_number(text), want)
    def test_rejects_what_cannot_become_law(self):
        for text in ["H. Res. 53", "S. Con. Res. 7", "Sample H.R. 001", "", None]:
            with self.assertRaises(ValueError): u.parse_number(text)

class Facts(unittest.TestCase):
    def stage(self, name): return u.stage_of(fx(name)["actions"], [])
    def test_real_bills(self):
        self.assertEqual(self.stage("s832a.json"), "committee")
        self.assertEqual(self.stage("hr1492a.json"), "committee")
        self.assertEqual(self.stage("hr1a.json"), "law")
        self.assertEqual(self.stage("s5a.json"), "law")
    def test_partway(self):
        a = fx("s5a.json")["actions"]
        self.assertEqual(u.stage_of([x for x in a if x["actionDate"] <= "2025-01-20"], []), "passed-one")
        self.assertEqual(u.stage_of([x for x in a if x["actionDate"] <= "2025-01-23"], []), "passed-both")
        self.assertEqual(u.stage_of([x for x in a if x["actionDate"] <= "2025-01-06"], []), "introduced")
    def test_failed_vote_is_not_passage(self):
        a = [{"actionDate": "2025-05-01", "actionCode": "9000", "text": "Failed of passage/not agreed to in House: On passage Failed."}]
        self.assertEqual(u.stage_of(a, []), "introduced")
    def test_timeline(self):
        t = u.timeline(fx("s832a.json")["actions"]).split("\n")
        self.assertEqual(t, ["March 4, 2025 | Introduced in Senate", "March 4, 2025 | Read twice and referred to the Committee on Finance."])
        t = u.timeline(fx("s5a.json")["actions"]).split("\n")
        self.assertEqual(t[-1], "January 29, 2025 | Became Public Law No: 119-1.")
        self.assertEqual(len(t), len(set(t)))
        self.assertLess(len(t), 10)
    def test_timeline_keeps_latest_even_if_minor(self):
        a = [x for x in fx("s5a.json")["actions"] if x["actionDate"] <= "2025-01-17"]
        self.assertIn("Cloture on the measure invoked", u.timeline(a).split("\n")[-1])

class Run(unittest.TestCase):
    def fetch(self, path):
        return fx("s832a.json" if path.endswith("actions") else "s832.json")
    def test_updates_and_skips_samples(self):
        out, bad = u.update([REAL, {"slug": "x", "is_sample": True}], {}, self.fetch, "2026-12-25")
        self.assertEqual(bad, [])
        self.assertEqual(list(out), ["epic"])
        self.assertEqual(out["epic"]["stage"], "committee")
        self.assertEqual(out["epic"]["status_checked"], "2026-12-25")
        self.assertEqual(out["epic"]["congress_gov_url"], "https://www.congress.gov/bill/119th-congress/senate-bill/832")
    def test_failure_keeps_old_facts_and_other_bills(self):
        def fetch(path):
            if "/9" in path: raise OSError("down")
            return self.fetch(path)
        old = {"b": {"stage": "introduced", "status_checked": "2026-01-01"}, "gone": {"stage": "law"}}
        out, bad = u.update([{**REAL, "slug": "b", "bill_number": "S. 9"}, REAL], old, fetch, "2026-12-25")
        self.assertEqual(out["b"], old["b"]); self.assertIn("epic", out); self.assertNotIn("gone", out)
        self.assertEqual(len(bad), 1)
    def test_empty_history_is_a_failure(self):
        out, bad = u.update([REAL], {}, lambda p: {"bill": {}, "actions": []}, "2026-12-25")
        self.assertEqual(out, {}); self.assertEqual(len(bad), 1)
    def test_error_never_shows_key(self):
        def fetch(path): raise OSError("https://api.congress.gov/x?api_key=SECRET")
        self.assertNotIn("SECRET", str(u.update([REAL], {}, fetch, "d")[1]))

class Check(unittest.TestCase):
    STUDY = {"title": "Do Drug Prices Matter?", "author": "Jane Roe", "year": 2024, "source_type": "Journal article",
             "key_finding": "x", "url": "https://doi.org/10.1/abc", "is_sample": False}
    def bill(self, **k):
        b = {**REAL, "title": "EPIC Act", "introduced_year": 2025, "topic": "health", "congress_gov_url": "https://www.congress.gov/bill/119th-congress/senate-bill/832",
             "last_checked": "2026-12-25", "studies": [self.STUDY]}
        for f in check_bills.TEXT: b[f] = "x | none" if f.startswith("arguments") else "x"
        return {**b, **k}
    def look(self, doi): return {"title": ["Do drug prices matter?"], "author": [{"family": "Roe"}], "issued": {"date-parts": [[2024]]}}
    def test_good(self): self.assertEqual(check_bills.check([self.bill()], self.look), [])
    def test_shipped_file(self):
        # Studies need the internet, so check_bills.py itself checks them. This covers everything else.
        bills = [b for b in json.loads((ROOT / "bills.json").read_text())]
        real = check_bills.study_problem
        check_bills.study_problem = lambda s, lookup: None
        try: self.assertEqual(check_bills.check(bills, None), [])
        finally: check_bills.study_problem = real
    def test_bad(self):
        s = self.STUDY
        for b in [self.bill(arguments_against=""), self.bill(topic="nope"), self.bill(similar_slugs="missing"),
                  self.bill(congress_gov_url="https://www.congress.gov/"), self.bill(bill_number="H. Res. 5"),
                  self.bill(studies=[{**s, "url": "https://example.com/"}]), self.bill(studies=[{**s, "is_sample": True}]),
                  self.bill(studies=[{**s, "year": 2019}]), self.bill(studies=[{**s, "author": "John Doe"}]),
                  self.bill(studies=[{**s, "title": "Another paper entirely"}])]:
            self.assertEqual(len(check_bills.check([b], self.look)), 1)
        self.assertTrue(check_bills.check([self.bill(), self.bill()], self.look))
    def test_many_lookups_share_requests(self):
        asked, real = [], check_bills.get_json
        check_bills.get_json = lambda req: asked.append(req.full_url) or {"message": {"items": [{"DOI": "10.1/A1"}]}}
        try: found = check_bills.crossref_many([f"10.1/a{i}" for i in range(45)])
        finally: check_bills.get_json = real
        self.assertEqual((len(asked), list(found)), (2, ["10.1/a1"]))
    def test_special_hyphens_match(self): self.assertEqual(check_bills.words("Fentanyl\u2010related"), "fentanyl related")
    def test_evidence_labels(self):
        for line, bad in {"A | bill": 0, "A | none": 0, "A | Jane Roe 2024": 0, "A": 1, "A | ": 1, "A | Doe 2020": 1, "A | Jane Roe 2024; Doe 2020": 1, "| none": 1}.items():
            self.assertEqual(len(check_bills.check([self.bill(arguments_for=line)], self.look)), bad, line)
        self.assertTrue(list(check_bills.evidence_problems({"studies": [self.STUDY, self.STUDY]})))
        self.assertEqual(len(check_bills.check([self.bill(research_summary="")], self.look)), 1)
    def test_unknown_doi(self):
        self.assertEqual(len(check_bills.check([self.bill()], lambda d: None)), 1)

if __name__ == "__main__": unittest.main()
