"""Valor de cuentas, clustering, comunidades y minería de textos con datos sintéticos."""

from pathlib import Path
import tempfile
import unittest

import numpy as np

from mining_fixtures import complaints_frame, transactions_frame
from bankshield.models.customer_value import (abc_xyz, account_table, clv, compare_clustering, k_medoids,
                                              lrfm_matrix, rfm_scores)
from bankshield.models.graph_communities import complaint_communities, transaction_communities
from bankshield.models.text_topics import fit_topics, normalize_text, opinion_features, related_terms


class CustomerValueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        path = Path(cls.tmp.name) / "mart.parquet"
        transactions_frame().to_parquet(path)
        cls.accounts, cls.meta = account_table(path, min_transactions=10)
        cls.frame = abc_xyz(clv(rfm_scores(cls.accounts)))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_rfm_lrfm_clv_abc_xyz(self):
        frame = self.frame
        self.assertTrue((frame.frequency >= 10).all())
        self.assertTrue(set(frame.R).issubset({1, 2, 3, 4, 5}))
        self.assertTrue((frame.recency_days >= 0).all() and (frame.length_days >= 0).all())
        self.assertTrue(frame.clv_horizon.ge(0).all())
        self.assertTrue(set(frame.ABC) <= {"A", "B", "C"} and set(frame.XYZ) <= {"X", "Y", "Z"})
        top_share = frame[frame.ABC == "A"].monetary.sum() / frame.monetary.sum()
        self.assertLessEqual(top_share, 0.80 + frame.monetary.max() / frame.monetary.sum())

    def test_four_clustering_methods(self):
        result = compare_clustering(self.frame, sample_size=100, k_range=range(2, 4), min_samples=5)
        self.assertEqual(set(result["methods"]), {"kmeans", "hierarchical_ward", "k_medoids", "dbscan"})
        self.assertEqual(result["methods"]["kmeans"]["clusters"], 4)
        self.assertIn("grid", result["methods"]["dbscan"]["params"])
        self.assertTrue(all(-1 <= v <= 1 for v in result["agreement_ari"].values()))

    def test_k_medoids_returns_member_medoids(self):
        matrix = lrfm_matrix(self.frame)
        labels, medoids = k_medoids(matrix, 3)
        self.assertEqual(len(set(labels)), 3)
        self.assertTrue(all(labels[m] == i for i, m in enumerate(medoids)))


class CommunityTests(unittest.TestCase):
    def test_transaction_and_complaint_networks(self):
        tx = transaction_communities(transactions_frame(accounts=20))
        self.assertGreater(tx["louvain"]["communities"], 1)
        self.assertGreater(tx["louvain"]["modularity"], 0.5)
        complaints = complaint_communities(complaints_frame(), min_count=5)
        self.assertGreaterEqual(complaints["louvain"]["communities"], 2)
        self.assertTrue(complaints["visual"]["nodes"])
        self.assertTrue(complaints["strongest_relations"])


class TextTopicTests(unittest.TestCase):
    def test_pipeline_topics_related_terms_and_opinions(self):
        frame = complaints_frame()
        frame["text"] = frame.narrative_clean.map(normalize_text)
        self.assertNotIn("xxxx", frame.text.iloc[0])
        self.assertEqual(normalize_text("Paid <monto> on <fecha> to <censurado> bank"), "paid on to bank")
        models, tfidf, X = fit_topics(frame, n_topics=4)
        self.assertEqual(len(models["nmf"]["topics"]), 4)
        self.assertEqual(len(models["lda"]["topics"]), 4)
        self.assertAlmostEqual(sum(t["share"] for t in models["nmf"]["topics"]), 1.0, places=5)
        related = related_terms(tfidf, X, seeds=("mortgage", "debt"))
        self.assertIn("mortgage", related)
        opinions = opinion_features(frame)
        self.assertGreater(opinions["aspects"]["Atención al cliente"]["share"], 0.9)
        self.assertTrue(np.isfinite(opinions["negative_terms_per_100_words"]))


if __name__ == "__main__":
    unittest.main()
