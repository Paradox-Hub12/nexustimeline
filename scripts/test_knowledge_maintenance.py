#!/usr/bin/env python3
"""Synthetic regression tests; no live source or user data."""
import unittest
from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from audit_knowledge_maintenance import parse_catalog, events, review_queue
from screen_evidence import validate_claim

class MaintenanceTests(unittest.TestCase):
    def test_catalog_assignment(self):
        self.assertEqual(parse_catalog('window.NEXUS_CATALOG=[{"path":"movies/test/","date":"2027-01-01"}]; window.OTHER=[];')["movies/test/"]["date"], "2027-01-01")
    def test_duplicate_catalog(self):
        with self.assertRaises(AssertionError):
            parse_catalog('window.NEXUS_CATALOG=[{"path":"x"},{"path":"x"}];')
    def test_calendar_folding(self):
        raw = "BEGIN:VEVENT\r\nURL:https://example.com/movie/\r\nDTSTART;VALUE=DATE:20270101\r\nDESCRIPTION:Long\r\n  text\r\nEND:VEVENT\r\n"
        self.assertEqual(events(raw)["https://example.com/movie/"][0]["DESCRIPTION"], "Long text")
    def test_review_boundary(self):
        row = {"path":"movie/","date":"2027-01-03","last_reviewed":"2027-01-01","review_interval_days":2,"source":"https://example.com","related_routes":[],"register":"test.json"}
        self.assertEqual(review_queue([row], date(2027,1,2)), [])
        self.assertEqual(review_queue([row], date(2027,1,3))[0]["reasons"], ["source_review_due","release_passed_verify_status"])
    def test_claim_verification(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"movie").mkdir()
            (root/"movie/index.html").touch()
            claim = {"claim":"Synthetic example","screen_context":"Test scene","continuity":"Test world","spoiler_level":"major","source_urls":["https://example.com/a","https://example.org/b"],"source_access":"Synthetic full accounts","verification_status":"verified_screen_event","verification_method":"independent_specific_accounts","review_date":"2027-01-01","affected_routes":["/movie/"]}
            validate_claim(claim, root)
            for patch in ({"source_urls":["https://example.com/a"]},{"verification_method":""},{"spoiler_level":"unknown"},{"affected_routes":["/missing/"]}):
                bad=deepcopy(claim)
                bad.update(patch)
                with self.assertRaises(AssertionError): validate_claim(bad, root)

if __name__ == "__main__":
    unittest.main()
