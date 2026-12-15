"""Train on historical customer data and evaluate a fixed outreach budget."""
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score, average_precision_score, brier_score_loss
from sklearn.inspection import permutation_importance

NUM = ['age','balance','pdays','previous']
CAT = ['job','marital','education','default','housing','loan','poutcome']
FEATURES = NUM + CAT


def evaluate(data):
    y = data.deposit.eq('yes').astype(int)
    X = data[FEATURES]
    train, test = train_test_split(X.index, stratify=y, random_state=42, test_size=.2)
    train, val = train_test_split(train, stratify=y.loc[train], random_state=42, test_size=.25)
    models, scores = {}, {}
    for name, estimator in [
        ('Logistic regression', LogisticRegression(max_iter=500)),
        ('Gradient boosting', HistGradientBoostingClassifier(max_iter=100,
            max_leaf_nodes=15, learning_rate=.07, l2_regularization=2, random_state=42))
    ]:
        prep = ColumnTransformer([
            ('numeric', StandardScaler(), NUM),
            ('category', OneHotEncoder(handle_unknown='ignore', sparse_output=False), CAT)
        ])
        model = make_pipeline(prep, estimator).fit(X.loc[train], y.loc[train])
        models[name] = model
        scores[name] = average_precision_score(y.loc[val], model.predict_proba(X.loc[val])[:,1])
    winner = max(scores, key=scores.get)
    model = models[winner]
    xt, yt = X.loc[test], y.loc[test]
    p = model.predict_proba(xt)[:,1]
    metrics = {'ROC AUC':roc_auc_score(yt,p), 'Average precision':average_precision_score(yt,p),
               'Brier loss':brier_score_loss(yt,p)}
    importance = permutation_importance(model, xt, yt, scoring='average_precision',
                                        n_repeats=3, random_state=42)
    ranks = pd.DataFrame({'score':p,'deposit':yt}).sort_values('score',ascending=False)
    return model, winner, scores, metrics, ranks, pd.Series(importance.importances_mean,index=FEATURES)


if __name__ == '__main__':
    model, winner, scores, metrics, ranks, effects = evaluate(pd.read_csv('bank.csv'))
    top = ranks.head(round(len(ranks)*.2))
    print(winner, scores, metrics, len(ranks), ranks.deposit.mean(), len(top), top.deposit.mean())
    print(effects.nlargest(3))
