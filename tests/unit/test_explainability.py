"""SHAP exacto, LIME y explicación HTTP de fraude y crédito con artefactos pequeños."""

import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd
from fastapi.testclient import TestClient
from sklearn.linear_model import LogisticRegression
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
import joblib

from api.main import app
from api.routers.credit import _load_scorer as load_credit
from api.routers.fraud import _load_scorer as load_fraud
from bankshield.explain import lime_explanation, permutation_importance_frame, shap_values
from bankshield.features.fraud import MODEL_FEATURES, build_fraud_feature_frame
from bankshield.insights import write_insight
from bankshield.models.credit import CreditConfig, train_credit
from bankshield.transforms.silver_credit import build_silver_credit
from tests.unit.test_api_credit import APPLICATION
from tests.unit.test_credit_pipeline import synthetic_bronze


def linear(frame):
    return 2.0 * frame["a"].to_numpy() - 1.0 * frame["b"].to_numpy() + 0.5 * frame["c"].to_numpy()


class ExplainMathTests(unittest.TestCase):
    def setUp(self):
        rng = np.random.default_rng(0)
        self.background = pd.DataFrame(rng.normal(size=(40, 3)), columns=["a", "b", "c"])
        self.instance = pd.DataFrame([{"a": 1.0, "b": 2.0, "c": -1.0}])

    def test_shap_matches_linear_closed_form_and_additivity(self):
        result = shap_values(linear, self.instance, self.background)
        mean = self.background.mean()
        expected = {"a": 2.0 * (1 - mean.a), "b": -1.0 * (2 - mean.b), "c": 0.5 * (-1 - mean.c)}
        for key, value in expected.items():
            self.assertAlmostEqual(result["values"][key], value, places=10)
        self.assertAlmostEqual(result["additivity_gap"], 0.0, places=10)

    def test_lime_signs_and_permutation_importance(self):
        lime = lime_explanation(linear, self.instance, self.background, samples=800)
        self.assertGreater(lime["weights"]["a"], 0)
        self.assertLess(lime["weights"]["b"], 0)
        target = linear(self.background)
        importance = permutation_importance_frame(linear, self.background, target,
                                                  lambda y, p: -np.mean((y - p) ** 2), repeats=2)
        self.assertEqual(importance["importances"][0]["feature"], "a")


class ExplainAPITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = tempfile.TemporaryDirectory()
        root = Path(cls.work.name)
        synthetic_bronze().to_csv(root / "c.csv", index=False)
        build_silver_credit(root / "c.csv", root / "c.parquet", root / "q.json")
        train_credit(root / "c.parquet", root / "q.json", CreditConfig(max_iter=20), root / "credit")
        cls.credit_model = root / "credit" / "model.joblib"
        rng = np.random.default_rng(1)
        raw = pd.DataFrame({"type": rng.choice(["TRANSFER", "CASH_OUT", "PAYMENT"], 300),
                            "amount": rng.gamma(2, 1000, 300), "oldbalanceOrg": rng.gamma(2, 1000, 300)})
        label = ((raw.type == "TRANSFER") & (raw.amount > raw.oldbalanceOrg)).astype(int)
        features = build_fraud_feature_frame(raw)
        pipeline = Pipeline([("prep", ColumnTransformer([("t", OneHotEncoder(handle_unknown="ignore"), ["type"])],
                                                        remainder="passthrough")),
                             ("model", LogisticRegression(max_iter=500))]).fit(features, label)
        cls.fraud_model = root / "fraud.joblib"
        joblib.dump({"artifact_version": 1, "pipeline": pipeline, "threshold": 0.5, "feature_columns": list(MODEL_FEATURES),
                     "metadata": {"source": {"sha256": "fixture"}}}, cls.fraud_model)
        credit_background = pd.read_parquet(root / "c.parquet").head(12)
        cls.insights = root / "insights"
        with patch.dict(os.environ, BANKSHIELD_INSIGHTS_DIR=str(cls.insights)):
            write_insight("explainability", {"backgrounds": {
                "fraud": raw.head(15).to_dict("records"),
                "credit": credit_background[list(APPLICATION)].replace({np.nan: None}).to_dict("records")}})

    @classmethod
    def tearDownClass(cls):
        cls.work.cleanup()

    def setUp(self):
        for cache in (load_credit, load_fraud):
            cache.cache_clear()
            self.addCleanup(cache.cache_clear)
        env = patch.dict(os.environ, {"BANKSHIELD_CREDIT_MODEL": str(self.credit_model),
                                      "BANKSHIELD_FRAUD_MODEL": str(self.fraud_model),
                                      "BANKSHIELD_INSIGHTS_DIR": str(self.insights)})
        env.start()
        self.addCleanup(env.stop)
        self.client = TestClient(app)

    def test_fraud_explanation_is_additive(self):
        body = self.client.post("/api/explain/fraud", json={"type": "TRANSFER", "amount": 5000.0, "oldbalanceOrg": 10.0}).json()
        self.assertEqual({row["feature"] for row in body["shap"]}, {"type", "amount", "oldbalanceOrg"})
        total = body["base_value"] + sum(row["effect"] for row in body["shap"])
        self.assertAlmostEqual(total, body["prediction"], places=8)
        self.assertIn(body["label"], ("Alto riesgo", "Bajo riesgo"))
        self.assertFalse(body["causal"])

    def test_credit_explanation_and_validation(self):
        response = self.client.post("/api/explain/credit", json=APPLICATION)
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(len(body["shap"]), 8)
        self.assertEqual(self.client.post("/api/explain/credit", json={**APPLICATION, "extra": 1}).status_code, 422)

    def test_missing_background_returns_503(self):
        with patch.dict(os.environ, BANKSHIELD_INSIGHTS_DIR=str(Path(self.work.name) / "vacio")):
            response = self.client.post("/api/explain/fraud", json={"type": "TRANSFER", "amount": 1.0, "oldbalanceOrg": 1.0})
        self.assertEqual(response.status_code, 503)


if __name__ == "__main__":
    unittest.main()
