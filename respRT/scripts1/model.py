import numpy as np
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

df = pd.read_csv(DATA_DIR / "master_trials_phase.csv")

# Valid trial mask
valid = (
    (~df["rt_outlier_any"]) &
    (df["resp_phase_rad"].notna())
)

df = df[valid].copy()

# Add circular regressors
df["sin_phase"] = np.sin(df["resp_phase_rad"])
df["cos_phase"] = np.cos(df["resp_phase_rad"])


import statsmodels.formula.api as smf

model = smf.mixedlm(
    formula="RT_seconds ~ sin_phase + cos_phase",
    data=df,
    groups=df["participant_id"]
)

result = model.fit(method='nm', maxiter=200)
print(result.summary())
