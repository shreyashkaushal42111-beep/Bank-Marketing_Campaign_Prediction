"""Export the fitted histogram ensemble for static browser inference."""
import json
from pathlib import Path
import pandas as pd
from campaign import evaluate, NUM, CAT, FEATURES

data = pd.read_csv("bank.csv")
pipeline, winner, *_ = evaluate(data)
if winner != "Gradient boosting":
    raise RuntimeError("Browser exporter expects gradient boosting")
prep, clf = pipeline.steps[0][1], pipeline.steps[1][1]
scale, encoder = prep.named_transformers_["numeric"], prep.named_transformers_["category"]
trees = []
for (tree,) in clf._predictors:
    trees.append([[float(n["value"])] if n["is_leaf"] else
                  [int(n["feature_idx"]),float(n["num_threshold"]),int(n["left"]),int(n["right"])]
                  for n in tree.nodes])
model = dict(num=NUM, mean=scale.mean_.tolist(), scale=scale.scale_.tolist(),
             cat={k:v.tolist() for k,v in zip(CAT,encoder.categories_)},
             bias=clf._baseline_prediction.item(), trees=trees)
Path("docs/model.json").write_text(json.dumps(model,separators=(",",":")))
if "--check" in __import__("sys").argv:
    Path("expected.json").write_text(json.dumps(pipeline.predict_proba(data[FEATURES])[:,1].tolist()))

