import unittest
import pandas as pd
from campaign import evaluate, FEATURES
from intelligence import score, explain, answer


class NewCustomers(unittest.TestCase):
    def test_external(self):
        data = pd.read_csv('bank.csv')
        model, winner, _, metrics, ranks, effects = evaluate(data)
        new = pd.read_csv('new_customers.csv')
        self.assertTrue(new.merge(data,on=FEATURES).empty)
        out, warnings = score(new,model,data)
        self.assertEqual(warnings,['job'])
        self.assertEqual(len(out),3)
        self.assertTrue(out.model_score.between(0,1).all())
        self.assertTrue(out.model_score.is_monotonic_decreasing)
        for _, row in out.iterrows():
            base, changes = explain(model,row,data)
            self.assertAlmostEqual(base+changes.sum(),row.model_score)
        self.assertRaises(ValueError,score,new.drop(columns='age'),model,data)
        self.assertRaises(ValueError,score,new.assign(balance='bad'),model,data)
        self.assertIn('371',answer('Top leads ka conversion kitna hai?', ranks,20,effects,metrics,winner))
        print(out[['customer_id','model_score']])

    def test_review(self):
        from intelligence import review_batch
        df = pd.read_csv('new_customers.csv').assign(model_score=[.9,.6,.2])
        self.assertEqual(review_batch(df, 1), ([], {}))
        labeled = df.assign(deposit=['yes','no','no'])
        issues, report = review_batch(labeled, 1)
        self.assertEqual(report['ROC AUC'], '1.000')
        self.assertEqual(report['Shortlist conversion'], '100.0%')
        self.assertEqual(review_batch(df.assign(deposit=0), 2)[1]['ROC AUC'], 'N/A')
        issues, report = review_batch(pd.concat([df,df]).assign(deposit='?'), 2)
        self.assertEqual(len(issues), 3)
        self.assertFalse(report)
