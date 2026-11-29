"""Catálogo y lectura de reportes de cierre a través de la API."""

import os
import tempfile
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from api.main import app
from bankshield.insights import write_insight


class InsightsAPITests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = patch.dict(os.environ, BANKSHIELD_INSIGHTS_DIR=self.tmp.name)
        env.start()
        self.addCleanup(env.stop)
        self.client = TestClient(app)

    def test_missing_unknown_and_available(self):
        self.assertEqual(self.client.get("/api/insights/no_existe").status_code, 404)
        self.assertEqual(self.client.get("/api/insights/drift").status_code, 503)
        write_insight("drift", {"value": float("nan"), "items": [1, 2]})
        body = self.client.get("/api/insights/drift").json()
        self.assertIsNone(body["value"])
        self.assertEqual(body["schema_version"], 1)
        catalog = {item["name"]: item for item in self.client.get("/api/insights").json()["insights"]}
        self.assertTrue(catalog["drift"]["available"])
        self.assertFalse(catalog["text_topics"]["available"])


if __name__ == "__main__":
    unittest.main()
