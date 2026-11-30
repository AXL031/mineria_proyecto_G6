"""Las siete páginas de cierre se dibujan con reportes sintéticos servidos por la API real."""

from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import requests
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from mining_fixtures import complaints_frame, credit_frame, transactions_frame
from api.main import app
from bankshield.insights import write_insight
from bankshield.models.association_algorithms import compare_algorithms, evaluate_rule

ROOT = Path(__file__).resolve().parents[2]
PAGES = ["00_como_funciona.py", "08_asociaciones.py", "09_valor_clientes.py", "10_comunidades.py", "11_topicos.py",
         "12_modelos.py", "13_explicabilidad.py", "14_monitoreo.py"]


class InsightPagesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.env = {**os.environ, "BANKSHIELD_INSIGHTS_DIR": str(root / "insights"),
                   "BANKSHIELD_AUDIT_LOG": str(root / "audit.jsonl")}
        tx = transactions_frame(accounts=150)
        tx["partition"] = np.select([tx.step < 300, tx.step < 400, tx.step < 700], ["train", "validation", "test"], "stress")
        tx.to_parquet(root / "tx.parquet")
        complaints_frame(800).to_parquet(root / "complaints.parquet")
        credit = credit_frame(900)
        credit.to_csv(root / "credit.csv", index=False)
        credit.assign(row_id=range(len(credit))).to_parquet(root / "credit.parquet")
        run = lambda *args: subprocess.run([sys.executable, *args], cwd=ROOT, env=cls.env, check=True,
                                           capture_output=True)
        run("scripts/build_customer_value.py", "--input", str(root / "tx.parquet"), "--sample-size", "120")
        run("scripts/build_graph_communities.py", "--transactions", str(root / "tx.parquet"),
            "--complaints", str(root / "complaints.parquet"), "--min-count", "5")
        run("scripts/build_text_topics.py", "--input", str(root / "complaints.parquet"), "--topics", "4")
        run("scripts/build_model_insights.py", "--bronze", str(root / "credit.csv"), "--silver", str(root / "credit.parquet"),
            "--d1", str(root / "tx.parquet"))
        run("scripts/monitor_drift.py", "--d1", str(root / "tx.parquet"), "--complaints", str(root / "complaints.parquet"),
            "--fraud-model", str(root / "no-model.joblib"), "--models-dir", str(root / "models"))
        baskets = Counter({("type=TRANSFER", "isFraud=true"): 5, ("type=TRANSFER", "isFraud=false"): 20,
                           ("type=PAYMENT", "isFraud=false"): 75})
        result = compare_algorithms(baskets, 0.01, 3, 0.1, 1.0)
        rules = result.pop("rules")
        for rule in rules:
            rule["test"] = evaluate_rule(rule, baskets)
        with patch.dict(os.environ, cls.env):
            write_insight("associations_comparison", {**result, "total_rules": len(rules), "top_rules": rules,
                                                      "fraud_rules": [r for r in rules if r["consequent"] == "isFraud=true"],
                                                      "unaggregated_sample": {k: result[k] for k in ("transactions", "min_count", "runs", "agreement")},
                                                      "config": {"comparison_min_support": 0.01, "comparison_min_confidence": 0.1,
                                                                 "comparison_min_lift": 1.0, "comparison_max_len": 3},
                                                      "conclusion": "Iguales.", "limitations": ["Sintético."]})
            write_insight("explainability", {"fraud": {"error": "No disponible: sintético"},
                                             "credit": {"error": "No disponible: sintético"},
                                             "methods": {"shap": "x"}, "limitations": ["Sintético."], "backgrounds": {}})

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        env = patch.dict(os.environ, self.env)
        env.start()
        self.addCleanup(env.stop)
        self.client = TestClient(app)

    def fake_request(self, method, url, timeout=None, **kwargs):
        path = url.split("8000", 1)[-1]
        response = self.client.request(method, path, **kwargs)
        result = requests.Response()
        result.status_code = response.status_code
        result._content = response.content
        return result

    def test_every_page_renders_without_exceptions(self):
        for page in PAGES:
            with self.subTest(page=page), patch("requests.request", side_effect=self.fake_request):
                at = AppTest.from_file(str(ROOT / "dashboard/pages" / page), default_timeout=60).run()
                self.assertFalse(at.exception, f"{page}: {at.exception}")
                self.assertFalse([e.value for e in at.error], f"{page}: {[e.value for e in at.error]}")

    def test_explanation_displays_numeric_and_categorical_features_together(self):
        def request(method, url, **kwargs):
            if "/api/explain/" not in url:
                return self.fake_request(method, url, **kwargs)
            response = requests.Response()
            response.status_code = 200
            response._content = json.dumps({
                "shap": [{"feature": "amount", "value": 125.0, "effect": 0.12},
                         {"feature": "type", "value": "TRANSFER", "effect": -0.02}],
                "lime": [{"feature": "amount", "effect": 0.10}],
                "prediction": 0.25, "base_value": 0.15, "label": "Bajo riesgo",
            }).encode("utf-8")
            return response

        with patch("requests.request", side_effect=request):
            with self.assertNoLogs("streamlit.dataframe_util", level="INFO"):
                at = AppTest.from_file(str(ROOT / "dashboard/pages/13_explicabilidad.py")).run()
        self.assertFalse(at.exception)
        self.assertFalse(at.error)
        self.assertEqual(len(at.metric), 6)

    def test_every_page_has_usage_guide(self):
        from bankshield.ui import PAGE_GUIDES
        for page in sorted((ROOT / "dashboard/pages").glob("[01][0-9]_*.py")):
            if page.name == "00_como_funciona.py":
                continue
            content = page.read_text(encoding="utf-8-sig")
            marker = 'page_intro("' if 'page_intro("' in content else 'page_guide("'
            key = content.split(marker, 1)[1].split('"', 1)[0]
            self.assertIn(key, PAGE_GUIDES, page.name)

    def test_motion_respects_reduced_motion(self):
        from bankshield.ui import design_css
        css = design_css()
        self.assertIn("bs-rise", css)
        self.assertLess(css.index("bs-rise"), css.index("@media (prefers-reduced-motion"))

    def test_navigation_lists_new_sections(self):
        content = (ROOT / "dashboard/app.py").read_text(encoding="utf-8")
        for page in PAGES:
            self.assertIn(f"pages/{page}", content)


if __name__ == "__main__":
    unittest.main()
