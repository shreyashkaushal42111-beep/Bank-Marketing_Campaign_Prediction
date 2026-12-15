"""Compare the hosted Python implementation against the original sklearn pipeline."""
from pathlib import Path
import json
import importlib.util
import numpy as np
import pandas as pd
import os

root=Path(__file__).resolve().parent
expected=json.loads((root/"expected.json").read_text())
os.chdir(root/"docs/app")
spec=importlib.util.spec_from_file_location("hosted","campaign.py")
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
data=pd.read_csv("bank.csv")
pred=mod.Predictor().predict_proba(data)[:,1]
np.testing.assert_allclose(pred,expected,atol=1e-12,rtol=0)
print("Verified",len(pred),"predictions")
