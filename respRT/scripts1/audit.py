import pandas as pd
import json
from pathlib import Path
import config

def process_file(file_path):
    df = pd.read_csv(file_path)

    log = {
        "file": file_path.name,
        "missing_columns": [],
        "duplicate_trials": False,
        "trial_gaps": [],
        "duplicate_timestamps": False,
        "n_rows_before": len(df),
        "n_rows_after": None
    }

    #### 1. REQUIRED COLUMNS CHECK ####
    required = [
        "trial", "side", "scheduled_timestamp_utc",
        "actual_onset_timestamp_utc", "response_timestamp_utc",
        "RT_seconds", "resp_status", "belt_force_at_onset"
    ]
    for col in required:
        if col not in df.columns:
            log["missing_columns"].append(col)

    #### 2. TRIAL UNIQUENESS & GAPS ####
    if df.trial.duplicated().any():
        log["duplicate_trials"] = True

    expected = set(range(df.trial.min(), df.trial.max() + 1))
    actual = set(df.trial.unique())
    gaps = sorted(list(expected - actual))
    if gaps:
        log["trial_gaps"] = gaps

    #### 3. BEHAVIORAL QUALITY FLAGS ####
    # Define "miss" and "false positive" based on your paradigm logic
    df["is_miss"] = df["resp_status"].eq("miss")

    # False positive example: response before stimulus onset
    # Modify depending on your design
    df["is_false_positive"] = (
        pd.to_datetime(df["response_timestamp_utc"])
        < pd.to_datetime(df["actual_onset_timestamp_utc"])
    )

    # Valid RT window (methodologically adjustable)
    df["is_rt_valid"] = df["RT_seconds"].between(0.150, 1.500)

    # Composite exclusion flag for RT-based models
    df["analysis_exclude"] = (
        df["is_miss"] |
        df["is_false_positive"] |
        (~df["is_rt_valid"])
    )

    #### 4. BELT/PHYSIO QUALITY FLAGS ####
    df["belt_missing"] = df["belt_force_at_onset"].isna()
    # Example: physiologically implausible belt values
    df["belt_outlier"] = (df["belt_force_at_onset"] < 0)

    # Composite belt exclusion
    df["exclude_belt"] = df["belt_missing"] | df["belt_outlier"]

    #### 5. OUTPUT ####
    log["n_rows_after"] = len(df)
    return df, log


def batch_process():
    for file in config.MATCHED_DIR.glob("*.csv"):
        df, log = process_file(file)
        df.to_csv(config.CLEAN_DIR / file.name, index=False)
        with open(config.LOG_DIR / (file.stem + "_log.json"), "w") as f:
            json.dump(log, f, indent=2)


if __name__ == "__main__":
    batch_process()
