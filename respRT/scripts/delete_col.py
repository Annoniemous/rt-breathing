import pandas as pd
from pathlib import Path

# === CONFIG ===
INPUT_DIR = Path("./data/raw_rt")  # change this
GLOB_PATTERN = "*.csv"                       # adjust if needed

def process_csv(path: Path):
    df = pd.read_csv(path)

    # rename column if it exists
    if "scheduled_timestamp_utc" in df.columns:
        df = df.rename(columns={"scheduled_timestamp_utc": "onset_timestamp_utc"})

    # drop column if it exists
    if "actual_onset_timestamp_utc" in df.columns:
        df = df.drop(columns=["actual_onset_timestamp_utc"])

    df.to_csv(path, index=False)

def batch_process(folder: Path, pattern="*.csv"):
    for csv_file in folder.glob(pattern):
        print(f"Processing: {csv_file.name}")
        process_csv(csv_file)

if __name__ == "__main__":
    batch_process(INPUT_DIR, GLOB_PATTERN)
