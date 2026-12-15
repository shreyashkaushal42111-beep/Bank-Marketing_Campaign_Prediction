import unittest
import pandas as pd
from csv_chat import reply

class CSVChatTests(unittest.TestCase):
    def test_two_files(self):
        first=pd.read_csv("new_customers.csv").assign(model_score=[.4,.87,.43])
        second=first.iloc[:1].assign(balance=900,deposit="yes")
        self.assertIn("3 rows",reply(first,"kitne customers hain?"))
        self.assertIn("7,138.67",reply(first,"average balance"))
        self.assertIn("900",reply(second,"average balance"))
        self.assertIn("C102",reply(first,"Top 1 customer"))
        self.assertIn("87.0%",reply(first,"C102 ka score"))
        self.assertIn("1 rows",reply(first,"age 40 se zyada kitne"))
        self.assertIn("management: 12,641",reply(first,"job wise average balance"))
        self.assertIn("deposit column",reply(first,"conversion rate"))
        self.assertIn("100.0%",reply(second,"conversion rate"))
        self.assertIn("1 rows",reply(first,"score > 80% count"))
