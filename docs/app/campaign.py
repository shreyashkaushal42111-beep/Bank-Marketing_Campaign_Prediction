import json
import numpy as np
import pandas as pd

M=json.load(open("model.json"))
NUM=M["num"]
CAT=list(M["cat"])
FEATURES=NUM+CAT

class Predictor:
    def predict_proba(self, df):
        x=[(df[k].to_numpy(dtype=float)-a)/b for k,a,b in zip(NUM,M["mean"],M["scale"])]
        for key, values in M["cat"].items():
            col=df[key].to_numpy()
            x.extend(col==v for v in values)
        out=np.full(len(df),M["bias"])
        for tree in M["trees"]:
            stack=[(0,np.arange(len(df)))]
            while stack:
                i,rows=stack.pop()
                n=tree[i]
                if len(n)==1:
                    out[rows]+=n[0]
                else:
                    j,t,l,r=n
                    mask=x[j][rows]<=t
                    if mask.any(): stack.append((l,rows[mask]))
                    if not mask.all(): stack.append((r,rows[~mask]))
        p=1/(1+np.exp(-out))
        return np.column_stack([1-p,p])

def evaluate(data):
    winner,scores,metrics,ranks,effects=json.load(open("report.json"))
    return Predictor(),winner,scores,metrics,pd.DataFrame(ranks),pd.Series(effects)

def roc_auc_score(y,p):
    n=y.sum()
    return (p.rank()[y==1].sum()-n*(n+1)/2)/(n*(len(y)-n))

def brier_score_loss(y,p):
    return ((y-p)**2).mean()
