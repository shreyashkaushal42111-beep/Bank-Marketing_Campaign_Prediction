import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from campaign import FEATURES, NUM, CAT


def score(frame, model, reference):
    df = frame.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]
    if df.columns.duplicated().any():
        raise ValueError("Use distinct column names.")
    missing = sorted(set(FEATURES)-set(df))
    if missing:
        raise ValueError("Missing columns — " + ", ".join(missing))
    if df.empty or df[FEATURES].isna().any().any():
        raise ValueError("Provide complete customer rows.")
    warnings = []
    for key in NUM:
        values = pd.to_numeric(df[key], errors='coerce')
        if not np.isfinite(values).all() or (values % 1 != 0).any():
            raise ValueError(f"Use whole numbers for {key}.")
        if key != 'balance' and (values < dict(age=1, previous=0, pdays=-1)[key]).any():
            raise ValueError(f"Invalid value in {key}.")
        if not values.between(reference[key].min(),reference[key].max()).all():
            warnings.append(key)
        df[key] = values
    for key in CAT:
        df[key] = df[key].astype(str).str.strip().str.lower()
        if df[key].eq('').any():
            raise ValueError(f"Blank {key}.")
        if not df[key].isin(reference[key]).all():
            warnings.append(key)
    df["model_score"] = model.predict_proba(df[FEATURES])[:,1]
    return df.sort_values("model_score", ascending=False, kind="stable"), warnings


def explain(model, row, reference):
    # Monte Carlo Shapley estimates using a fixed sample of background customers.
    rng = np.random.default_rng(42)
    paths, orders = [], []
    for values in reference[FEATURES].sample(64, random_state=42).values:
        path = values.copy()
        paths.append(path.copy())
        order = rng.permutation(len(FEATURES))
        orders.append(order)
        for j in order:
            path[j] = row[FEATURES[j]]
            paths.append(path.copy())
    probs = model.predict_proba(pd.DataFrame(paths, columns=FEATURES))[:,1].reshape(64,-1)
    changes = np.take_along_axis(np.diff(probs), np.argsort(orders,axis=1), axis=1)
    return probs[:,0].mean(), pd.Series(changes.mean(axis=0),index=FEATURES)


def answer(question, ranks, pct, effects, metrics, winner):
    top = ranks.head(round(len(ranks)*pct/100))
    rate = top.deposit.mean()
    responses = [
        ("conversion rate kitne deposit kitna conversion subscribers top leads customers budget conversion kya hai",
         f"In the top {pct}%, {int(top.deposit.sum())}/{len(top)} customers subscribed ({rate:.1%})."),
        ("lift kitna hai improvement versus random uplift",
         f"Historical lift for the top {pct}% was {rate/ranks.deposit.mean():.2f}x. Overall conversion was {ranks.deposit.mean():.1%}."),
        ("important features kaun se factors matter drivers ranking influence",
         "Top ranking factors — " + ", ".join(effects.nlargest(3).index)),
        ("best model performance roc auc average precision kaunsa algorithm",
         f"{winner} won on validation. Test ROC AUC {metrics['ROC AUC']:.3f}, average precision {metrics['Average precision']:.3f}.")]
    matrix = TfidfVectorizer(analyzer="char_wb", ngram_range=(3,5)).fit_transform([x[0] for x in responses]+[question.lower()])
    sim = (matrix[:-1] @ matrix[-1].T).toarray().ravel()
    return responses[sim.argmax()][1] if sim.max() >= .18 else "Try conversion, lift, important features or model performance."


def review_batch(ranked, limit):
    """Evaluate a sorted shortlist only when complete binary labels exist."""
    from sklearn.metrics import roc_auc_score, brier_score_loss

    if not 1 <= limit <= len(ranked):
        raise ValueError("Select at least one row within the file.")
    issues = []
    duplicates = ranked.duplicated(FEATURES).sum()
    if duplicates:
        issues.append(f"{duplicates} repeated feature profiles. Check for duplicate contacts.")
    if "customer_id" in ranked:
        ids = ranked.customer_id.fillna("").astype(str).str.strip()
        if ids.eq("").any() or ids.duplicated().any():
            issues.append("Missing or repeated customer IDs. Review before outreach.")
    if "deposit" not in ranked:
        return issues, {}
    y = ranked.deposit.astype(str).str.strip().str.lower().map(
        {"yes": 1, "no": 0, "1": 1, "0": 0})
    if y.isna().any():
        issues.append("Use yes/no or 1/0 for every deposit label to see performance.")
        return issues, {}
    metrics = {"Overall conversion": f"{y.mean():.1%}",
               "Shortlist conversion": f"{y.iloc[:limit].mean():.1%}",
               "Brier loss": f"{brier_score_loss(y, ranked.model_score):.3f}",
               "ROC AUC": "N/A"}
    if y.nunique() == 2:
        metrics["ROC AUC"] = f"{roc_auc_score(y, ranked.model_score):.3f}"
    return issues, metrics
