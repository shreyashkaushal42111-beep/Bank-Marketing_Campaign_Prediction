import unittest
import pandas as pd
from analysis_engine import prepare, schema, execute


class AnalystTests(unittest.TestCase):
    def test_new_schema(self):
        table=prepare(pd.DataFrame(dict(city=["Pune","Pune","Delhi"],sales=["200","125","45"])))
        self.assertIn("sales",schema(table))
        result=execute(table,"SELECT city, SUM(sales) AS revenue FROM customers GROUP BY city HAVING SUM(sales)>100")
        self.assertIn("Pune | 325",result)
        self.assertNotIn("Delhi",result)
        self.assertIn("3",execute(table,"SELECT COUNT(*) FROM customers"))
        self.assertIn("1",execute(table.head(1),"SELECT COUNT(*) FROM customers"))

    def test_read_only(self):
        import sqlite3
        table=pd.DataFrame({"amount":[1]})
        for sql in ["DROP TABLE customers","SELECT 1","SELECT * FROM sqlite_master","SELECT * FROM customers; DELETE FROM customers","SELECT randomblob(100) FROM customers"]:
            with self.assertRaises((ValueError,sqlite3.Error)):
                execute(table,sql)
