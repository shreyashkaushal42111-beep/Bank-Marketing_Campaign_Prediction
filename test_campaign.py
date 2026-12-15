import unittest
import pandas as pd
from campaign import evaluate, FEATURES


class CampaignTests(unittest.TestCase):
    def test_evaluation(self):
        data = pd.read_csv('bank.csv')
        model, winner, scores, metrics, ranks, effects = evaluate(data)
        self.assertTrue(set(FEATURES).isdisjoint({'deposit','campaign','duration','contact','month','day'}))
        self.assertEqual(winner, max(scores, key=scores.get))
        self.assertTrue(ranks.score.is_monotonic_decreasing)
        self.assertTrue(ranks.score.between(0,1).all())
        self.assertEqual(len(ranks), 2233)
        self.assertGreater(metrics['ROC AUC'], .65)
        self.assertEqual(len(model.predict_proba(data[FEATURES].head(1).assign(job='new'))), 1)
