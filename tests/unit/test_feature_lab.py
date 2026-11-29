"""Técnicas de preparación, selección, reducción, balanceo y comparación de modelos."""

import unittest

import numpy as np
import pandas as pd

from mining_fixtures import credit_frame, transactions_frame
from bankshield.models import feature_lab as lab


class FeatureLabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = credit_frame()
        cls.raw = pd.concat([raw, raw.head(5)], ignore_index=True)
        cls.frame = lab.add_features(raw)
        cls.train, cls.test = lab.split(cls.frame)
        cls.numeric = lab.NUMERIC + lab.ENGINEERED

    def test_quality_detects_duplicates_and_outliers(self):
        quality = lab.data_quality(self.raw)
        self.assertEqual(quality["duplicates"], 5)
        self.assertIn("person_emp_length", quality["missing"])
        self.assertIn("iqr_outliers", quality["outliers"]["person_income"])

    def test_collinearity_drops_one_of_each_pair(self):
        result = lab.collinearity(self.train, self.numeric)
        for pair in result["pairs"]:
            self.assertTrue(pair["left"] in result["dropped"] or pair["right"] in result["dropped"])
        self.assertTrue(set(result["vif_after"]).isdisjoint(result["dropped"]))

    def test_selection_dimensionality_scaling_outliers(self):
        numeric = [c for c in self.numeric if c not in lab.collinearity(self.train, self.numeric)["dropped"]]
        selection = lab.importance_selection(self.train, self.test, numeric, lab.CATEGORICAL, keep=5)
        self.assertEqual(len(selection["selected"]), 5)
        dims = lab.dimensionality(self.train, self.test, numeric, lab.CATEGORICAL)
        self.assertLessEqual(dims["pca_components_90"], dims["input_dimensions"])
        self.assertIn("qda_numeric", dims)
        scaling = lab.scaling_and_encoding(self.train, self.test, numeric, lab.CATEGORICAL)
        self.assertEqual(set(scaling["scaling"]), {"none", "standard", "minmax"})
        outliers = lab.outlier_treatment(self.train, self.test, numeric, lab.CATEGORICAL)
        self.assertIn("logistic_winsorized", outliers)

    def test_balancing_strategies(self):
        X = np.vstack([np.random.default_rng(0).normal(size=(90, 2)), np.random.default_rng(1).normal(2, 1, size=(10, 2))])
        y = np.array([0] * 90 + [1] * 10)
        for adaptive in (False, True):
            Xb, yb = lab.smote(X, y, adaptive=adaptive)
            self.assertEqual(int(yb.sum()), 90)
            self.assertEqual(len(Xb), 180)
        result = lab.balancing(self.train, self.test, lab.NUMERIC, lab.CATEGORICAL)
        self.assertEqual(set(result["strategies"]), {"sin_balanceo", "class_weight", "undersampling",
                                                     "oversampling", "smote", "adasyn"})
        self.assertAlmostEqual(result["strategies"]["smote"]["train_positive_rate"], 0.5)

    def test_model_comparisons(self):
        result = lab.compare_classifiers(self.train, self.test, lab.NUMERIC, lab.CATEGORICAL, svm_rows=300)
        self.assertIn(result["selected_by_cv"], result["models"])
        self.assertTrue({"logistic_regression", "naive_bayes", "random_forest", "svm_rbf"} <= set(result["models"]))
        frame = transactions_frame(accounts=60)
        frame["partition"] = np.where(frame.step < 400, "train", "test")
        regression = lab.compare_regressors(frame, train_rows=400, test_rows=200)
        self.assertTrue({"ridge", "lasso", "elastic_net", "random_forest", "reference_median_by_type"} <= set(regression["models"]))


if __name__ == "__main__":
    unittest.main()
