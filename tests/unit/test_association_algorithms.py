"""Apriori, FP-Growth y ECLAT deben coincidir en conjuntos y conteos."""

from collections import Counter
import unittest

from bankshield.models.association_algorithms import (
    apriori, compare_algorithms, derive_rules, eclat, evaluate_rule, expand_sample, fp_growth)

BASKETS = Counter({("a=1", "b=1", "c=1"): 5, ("a=1", "b=1"): 3, ("a=2", "c=1"): 4,
                   ("b=1", "c=1"): 2, ("a=1", "c=2"): 1})


class AssociationAlgorithmTests(unittest.TestCase):
    def test_three_algorithms_agree(self):
        reference, _ = apriori(BASKETS, 2, 3)
        for miner in (fp_growth, eclat):
            result, _ = miner(BASKETS, 2, 3)
            self.assertEqual(result, reference)
        self.assertEqual(reference[("a=1", "b=1")], 8)
        self.assertNotIn(("a=1", "a=2"), reference)

    def test_rules_metrics(self):
        itemsets, _ = apriori(BASKETS, 1, 3)
        rules = derive_rules(itemsets, sum(BASKETS.values()), 0.5, 1.0)
        rule = next(r for r in rules if r["antecedent"] == ["a=1"] and r["consequent"] == "b=1")
        self.assertAlmostEqual(rule["confidence"], 8 / 9)
        self.assertAlmostEqual(rule["support"], 8 / 15)
        self.assertAlmostEqual(rule["lift"], (8 / 9) / (10 / 15))
        self.assertAlmostEqual(evaluate_rule(rule, BASKETS)["confidence"], 8 / 9)

    def test_compare_reports_agreement_and_unaggregated_sample(self):
        result = compare_algorithms(BASKETS, 0.1, 3, 0.5, 1.0)
        self.assertTrue(all(v["same_counts"] for v in result["agreement"].values()))
        sample = expand_sample(BASKETS, 200)
        self.assertEqual(len(sample), 200)
        unaggregated = compare_algorithms(sample, 0.1, 3, 0.5, 1.0)
        self.assertTrue(all(v["same_counts"] for v in unaggregated["agreement"].values()))


if __name__ == "__main__":
    unittest.main()
