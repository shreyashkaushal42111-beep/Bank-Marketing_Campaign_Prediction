import unittest
from unittest.mock import Mock

import pandas as pd
from sklearn.preprocessing import LabelEncoder

from bank_marketing_app import predict_customer


class CustomerEncodingTests(unittest.TestCase):
    def test_single_customer_matches_training_features(self):
        customers = pd.DataFrame({
            "job": ["admin.", "student", "technician"],
            "housing": ["no", "yes", "no"],
            "balance": [0, 1500, -20],
        })
        categories = ["job", "housing"]
        training = pd.get_dummies(customers, columns=categories, drop_first=True)
        target = LabelEncoder().fit(["no", "yes"])
        model = Mock()
        model.predict.return_value = [1]
        model.predict_proba.return_value = [[0.2, 0.8]]

        for index, inputs in enumerate(customers.to_dict("records")):
            with self.subTest(inputs=inputs):
                predict_customer(inputs, model, target, training.columns, categories)
                expected = training.iloc[[index]].reset_index(drop=True)
                for method in (model.predict, model.predict_proba):
                    features = method.call_args.args[0]
                    pd.testing.assert_frame_equal(features, expected, check_dtype=False)
