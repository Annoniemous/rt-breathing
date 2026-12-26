import pandas as pd
from pathlib import Path

# ================= CONFIG =================
DATA_DIR = Path("data/raw")  # <-- change this
RT_COL = "RT_seconds"
MAX_RT = 5.0  # seconds; adjust to your task
# ==========================================


import numpy as np

import pandas as pd
import numpy as np


def reconstruct_rt(df: pd.DataFrame, max_rt: float = 5.0) -> pd.DataFrame:
    df = df.copy()

    # --- timestamps ---
    onset_ts = pd.to_datetime(
        df.get("actual_onset_timestamp_utc"),
        errors="coerce",
        utc=True,
    )
    response_ts = pd.to_datetime(
        df.get("response_timestamp_utc"),
        errors="coerce",
        utc=True,
    )

    rt_from_ts = (response_ts - onset_ts).dt.total_seconds()

    # --- offsets ---
    rt_from_onset_offset = (
        df["response_offset_s"] - df["actual_onset_offset_s"]
        if {"response_offset_s", "actual_onset_offset_s"}.issubset(df.columns)
        else pd.Series(np.nan, index=df.index)
    )

    rt_from_scheduled_offset = (
        df["response_offset_s"] - df["scheduled_offset_s"]
        if {"response_offset_s", "scheduled_offset_s"}.issubset(df.columns)
        else pd.Series(np.nan, index=df.index)
    )

    # --- sanity masks ---
    valid_ts = rt_from_ts.between(0, max_rt)
    valid_onset_offset = rt_from_onset_offset.between(0, max_rt)
    valid_sched_offset = rt_from_scheduled_offset.between(0, max_rt)

    # --- final RT ---
    final_rt = pd.Series(np.nan, index=df.index)

    final_rt[valid_ts] = rt_from_ts[valid_ts]
    final_rt[~valid_ts & valid_onset_offset] = rt_from_onset_offset[~valid_ts & valid_onset_offset]
    final_rt[~valid_ts & ~valid_onset_offset & valid_sched_offset] = rt_from_scheduled_offset[
        ~valid_ts & ~valid_onset_offset & valid_sched_offset
    ]

    df["RT_seconds"] = final_rt
    return df






def batch_process(directory: Path):
    csv_files = sorted(directory.glob("*.csv"))

    if not csv_files:
        raise RuntimeError(f"No CSV files found in {directory}")

    print(f"\nFound {len(csv_files)} CSV files\n")

    for csv_path in csv_files:
        df = pd.read_csv(csv_path)

        if RT_COL not in df.columns:
            print(f"[SKIP] {csv_path.name} — no RT column")
            continue

        df = reconstruct_rt(df)
        df.to_csv(csv_path, index=False)

        print(f"[FIXED] {csv_path.name}")



if __name__ == "__main__":
    batch_process(DATA_DIR)
