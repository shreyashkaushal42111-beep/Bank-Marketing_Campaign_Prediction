"""Log aggregate metrics only. Install requirements-tracking.txt first."""
import os
import mlflow
import pandas as pd
from campaign import evaluate

mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "sqlite:///campaign.db"))
mlflow.set_experiment("Campaign Lab")
model, winner, scores, metrics, ranks, effects = evaluate(pd.read_csv("bank.csv"))
with mlflow.start_run(run_name=winner) as run:
    mlflow.log_params(dict(winner=winner, seed=42, split="60/20/20", test_size=len(ranks)))
    mlflow.log_metrics(metrics)
    mlflow.log_metrics({"validation AP " + k:v for k,v in scores.items()})
    mlflow.log_metric("lift at 20 percent",ranks.head(round(len(ranks)*.2)).deposit.mean()/ranks.deposit.mean())
    print(run.info.run_id)
