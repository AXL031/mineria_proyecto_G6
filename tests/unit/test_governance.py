"""PSI/KS, decisión de reentrenamiento, registro de modelos y auditoría HTTP."""

import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd
from fastapi.testclient import TestClient

from api.main import app
from bankshield.governance import (compare_frames, model_registry, psi_categorical, psi_numeric,
                                   retraining_decision)
from bankshield.insights import write_insight
from scripts.retrain_pipeline import plan


class DriftTests(unittest.TestCase):
    def test_psi_detects_shift_and_stability(self):
        rng = np.random.default_rng(0)
        reference = rng.normal(0, 1, 5000)
        self.assertLess(psi_numeric(reference, rng.normal(0, 1, 5000)), 0.1)
        self.assertGreater(psi_numeric(reference, rng.normal(1.5, 1, 5000)), 0.25)
        self.assertGreater(psi_categorical(["a"] * 90 + ["b"] * 10, ["a"] * 30 + ["b"] * 70), 0.25)

    def test_compare_frames_and_decision(self):
        rng = np.random.default_rng(1)
        ref = pd.DataFrame({"x": rng.normal(size=2000), "t": rng.choice(["a", "b"], 2000)})
        cur = pd.DataFrame({"x": rng.normal(2, 1, 2000), "t": rng.choice(["a", "b"], 2000)})
        rows = compare_frames(ref, cur, ["x"], ["t"])
        decision = retraining_decision(rows, {"reference": 0.8, "latest": 0.5})
        self.assertTrue(decision["retrain_recommended"])
        self.assertEqual(len(decision["reasons"]), 2)
        self.assertFalse(retraining_decision([r for r in rows if r["feature"] == "t"])["retrain_recommended"])

    def test_registry_hashes_models(self):
        with tempfile.TemporaryDirectory() as tmp:
            models = Path(tmp) / "artifacts/models/demo"
            models.mkdir(parents=True)
            (models / "model.joblib").write_bytes(b"abc")
            (models / "metrics.json").write_text(json.dumps({"selected_model": "x", "test": {"auc": 0.9}}))
            registry = model_registry(Path(tmp) / "artifacts/models")
            entry = registry["models"][0]
            self.assertEqual(entry["model_id"], "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
            self.assertEqual(entry["metrics"]["test_metrics"], {"auc": 0.9})


class AuditAPITests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = patch.dict(os.environ, BANKSHIELD_AUDIT_LOG=str(Path(self.tmp.name) / "audit.jsonl"),
                         BANKSHIELD_INSIGHTS_DIR=self.tmp.name)
        env.start()
        self.addCleanup(env.stop)
        self.client = TestClient(app)

    def test_requests_are_audited_without_bodies(self):
        self.client.get("/api/insights")
        self.client.get("/api/insights/no_existe")
        response = self.client.get("/api/audit?limit=5")
        body = response.json()
        self.assertEqual(body["by_status"].get("404"), 1)
        self.assertIn("/api/insights/{name}", body["by_path"])
        self.assertNotIn("body", body["events"][0])
        self.assertTrue(response.headers["X-Request-ID"])

    def test_monitoring_status_and_retrain_plan(self):
        self.assertEqual(self.client.get("/api/monitoring/status").status_code, 503)
        write_insight("drift", {"paysim": {"decision": {"retrain_recommended": True, "reasons": ["x"]}}})
        write_insight("model_registry", {"models": [{"module": "fraud", "model_id": "abc", "modified_utc": "t"}]})
        status = self.client.get("/api/monitoring/status").json()
        self.assertTrue(status["decision"]["retrain_recommended"])
        steps = plan()
        self.assertTrue(steps["retrain"])
        self.assertIn("scripts/monitor_drift.py", steps["commands"][-2])


if __name__ == "__main__":
    unittest.main()
