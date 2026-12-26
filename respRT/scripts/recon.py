import pandas as pd
import numpy as np
import os

# Directory setup
input_dir = './data/to_fix'
output_dir = './data/repaired'
os.makedirs(output_dir, exist_ok=True)

def repair_csv(path):
    df = pd.read_csv(path)
    
    # Detect offset columns
    has_offsets = all(col in df.columns for col in ["scheduled_offset_s", "actual_onset_offset_s", "response_offset_s"])
    
    # Parse timestamps
    df["scheduled_timestamp_utc"] = pd.to_datetime(df["scheduled_timestamp_utc"])
    df["response_timestamp_utc"] = pd.to_datetime(df["response_timestamp_utc"])
    df["actual_onset_timestamp_utc"] = pd.to_datetime(df["actual_onset_timestamp_utc"])
    
    # Compute onset difference
    onset_diff = (df["actual_onset_timestamp_utc"] - df["scheduled_timestamp_utc"]).dt.total_seconds()
    good_mask = onset_diff.abs() < 1.0
    if good_mask.any():
        onset_delay = np.median(onset_diff[good_mask])
    else:
        onset_delay = 0.01  # fallback reasonable default
    
    bad_mask = ~good_mask
    df.loc[bad_mask, "actual_onset_timestamp_utc"] = df.loc[bad_mask, "scheduled_timestamp_utc"] + pd.to_timedelta(onset_delay, unit='s')
    
    # Repair RT
    if has_offsets:
        df["RT_seconds"] = df["response_offset_s"] - df["scheduled_offset_s"]
    else:
        df["RT_seconds"] = (df["response_timestamp_utc"] - df["scheduled_timestamp_utc"]).dt.total_seconds() - onset_delay
    
    # Drop offset columns
    drop_cols = [c for c in ["scheduled_offset_s", "actual_onset_offset_s", "response_offset_s"] if c in df.columns]
    df = df.drop(columns=drop_cols)
    
    return df

# Batch process all CSVs starting with P and ending with .csv
for fname in os.listdir(input_dir):
    if fname.startswith('P') and fname.endswith('.csv'):
        in_path = os.path.join(input_dir, fname)
        out_path = os.path.join(output_dir, fname.replace('.csv', '_repaired.csv'))
        try:
            repaired_df = repair_csv(in_path)
            repaired_df.to_csv(out_path, index=False)
            print(f"Repaired and saved: {out_path}")
        except Exception as e:
            print(f"Error processing {fname}: {e}")

