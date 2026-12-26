"""Optional suite, independent of the offline Docker image."""
import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from fastapi.testclient import TestClient

import monitor
from business import ad_query
from retrieval import grade, fuse, passages
from live_agents import workflow


class Benchmarks(unittest.TestCase):
    def test_no_target_features(self):
        row = dict(pre_text=["a"], post_text=["b"], table=[["period"], ["2024"]],
                   qa={"answer": "confidential", "gold_inds": {"text_0": "confidential"}})
        self.assertNotIn("confidential", str(passages(row)))

    def test_partial_support(self):
        result = grade(["x", "a"], {"a", "b"})
        self.assertEqual(result, {"recall5": .5, "all_evidence5": 0, "mrr5": .5})
        self.assertEqual(fuse([["a", "b"], ["b"]])[0], "b")

    def test_query_allowlist(self):
        with sqlite3.connect(":memory:") as db:
            with self.assertRaises(ValueError):
                ad_query(db, "show age by customer")

    def test_retry_is_bounded(self):
        with patch("live_agents.decide", side_effect=["BOTH", "UNKNOWN", "UNKNOWN"]):
            s = workflow().invoke({"question": "profit?", "docs": {"text_0": "profit 4"}})
        self.assertFalse(s["accepted"])
        self.assertEqual(s["tries"], 2)

    def test_telemetry(self):
        with TemporaryDirectory() as tmp, patch.object(monitor, "ROOT", Path(tmp)):
            with TestClient(monitor.app) as c:
                self.assertEqual(c.get("/reports/unknown").status_code, 404)
                self.assertEqual(c.get("/reports/ads").status_code, 503)
                path = Path(tmp)/"ads.json"
                path.write_text("garbage")
                self.assertEqual(c.get("/reports/ads").status_code, 503)
                path.write_text('{"results":{"n":3}}')
                response = c.get("/reports/ads")
                self.assertEqual(response.json(), {"n": 3})
                self.assertIn("x-request-id", response.headers)
                self.assertIn("benchmark_requests_total", c.get("/metrics").text)
