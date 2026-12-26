import os
import json
import pandas as pd
import numpy as np
import config
from pathlib import Path


repaired_dir = config.DATA_DIR / "repaired"
jsonl_dir = config.DATA_DIR / "raw_belt"
output_dir = config.MATCHED_DIR

def match_belt_to_trials(csv_path, jsonl_path, out_path):
    # --- Load belt JSONL ---
    belt = []
    with open(jsonl_path, 'r') as f:
        for line in f:
            belt.append(json.loads(line))
    
    belt_df = pd.DataFrame(belt)
    
    # Ensure sorted by time (just in case)
    belt_df = belt_df.sort_values('t_utc')
    
    belt_t = belt_df['t_utc'].values.astype(float)   # Unix seconds (float)
    belt_f = belt_df['force'].values.astype(float)
    
    # --- Load repaired trial CSV ---
    df = pd.read_csv(csv_path, parse_dates=['scheduled_timestamp_utc',
                                            'actual_onset_timestamp_utc',
                                            'response_timestamp_utc'])
    
    # --- Convert trial onset time to Unix epoch ---
    df['onset_unix'] = df['actual_onset_timestamp_utc'].astype('int64') / 1e9
    
    # --- Interpolate belt force at stimulus onset ---
    df['belt_force_at_onset'] = np.interp(df['onset_unix'], belt_t, belt_f)
    
    # --- Save merged file ---
    df.to_csv(out_path, index=False)
    print(f"Saved matched file → {out_path}")

for csv_file in repaired_dir.glob('P*_repaired.csv'):
    pid = csv_file.stem.split('_')[0]  # e.g. 'P006'
    jsonl_file = jsonl_dir / f"{pid}.jsonl"
    
    if jsonl_file.exists():
        out_file = output_dir / f"{pid}_matched.csv"
        match_belt_to_trials(csv_file, jsonl_file, out_file)
    else:
        print(f"⚠ No belt JSONL found for {pid}")





