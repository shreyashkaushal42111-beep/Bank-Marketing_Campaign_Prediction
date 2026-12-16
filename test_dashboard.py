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

class CrossFilterTests(unittest.TestCase):
    def setUp(self):
        self.frame=prepare(load_table(b"date,city,revenue\n2025-01-01,Pune,900\n2025-01-31,Delhi,300\n2025-02-02,Pune,150\n2025-03-05,Mumbai,300\n"))
        self.charts=analyze(self.frame)[1]

    def test_cross_filter(self):
        from dashboard import mark_filter,apply_marks,redraw
        marks={1:mark_filter(self.charts[1],0)}
        pune=apply_marks(self.frame,marks)
        self.assertEqual(pune.revenue.sum(),1050)
        self.assertEqual(redraw(self.charts[0],pune)[2].tolist(),[900,150])
        marks[0]=mark_filter(self.charts[0],0)
        self.assertEqual(apply_marks(self.frame,marks).revenue.tolist(),[900])
        self.assertEqual(apply_marks(self.frame,marks,1).revenue.tolist(),[900,300])
        self.assertEqual(len(apply_marks(self.frame,{})),4)

    def test_histogram(self):
        from dashboard import mark_filter,apply_marks,redraw
        hist=self.charts[2]
        seen=[]
        for i,n in enumerate(hist[2]):
            sub=apply_marks(self.frame,{2:mark_filter(hist,i)})
            self.assertEqual(len(sub),n)
            seen.extend(sub.index.tolist())
            self.assertEqual(redraw(hist,sub)[2].sum(),n)
        self.assertEqual(sorted(seen),list(range(4)))

    def test_scatter(self):
        from dashboard import mark_filter,apply_marks
        frame=prepare(load_table(b"age,balance\n"+b"".join(f"{i},{i*i}\n".encode() for i in range(20))))
        chart=next(c for c in analyze(frame)[1] if c[0]=="scatter")
        self.assertEqual(apply_marks(frame,{0:mark_filter(chart,2)}).index.tolist(),[chart[2].index[2]])
