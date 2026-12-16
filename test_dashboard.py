import unittest
from pathlib import Path
from analysis_engine import prepare
from dashboard import analyze,load_table

class DashboardTests(unittest.TestCase):
    def test_general(self):
        raw=load_table(b"date,city,revenue\n2025-01-01,Pune,900\n2025-01-31,Delhi,300\n2025-02-02,Pune,150\n2025-03-05,Mumbai,300\n")
        notes,plots,profile,missing,dups=analyze(prepare(raw))
        self.assertEqual((missing,dups),(0,0))
        self.assertEqual(plots[0][0],"line")
        self.assertEqual(plots[0][2].tolist(),[1200,150,300])
        self.assertEqual(plots[1][2]["Pune"],1050)
        self.assertIn("1,650"," ".join(notes))
        self.assertEqual(len(profile),3)

    def test_quality(self):
        df=prepare(load_table(b"kind;rate\na;1\na;1\nb;\n"))
        *_,missing,dups=analyze(df)
        self.assertEqual((missing,dups),(1,1))
        self.assertTrue(analyze(prepare(load_table(b"notes\none\ntwo\n")))[1])
        with self.assertRaises(ValueError):load_table(b"a,b\n")

    def test_full_dataset(self):
        data=prepare(load_table(Path("bank.csv").read_bytes()))
        notes,plots,summary,_,_=analyze(data)
        self.assertEqual(len(data),11162)
        self.assertEqual(len(summary),len(data.columns))
        self.assertTrue(any("K-means" in n for n in notes))
        self.assertTrue(any(p[0]=="scatter" for p in plots))
