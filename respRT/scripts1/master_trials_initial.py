import os
import re
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
REPAIRED_DIR = DATA_DIR / "repaired"
LOG_DIR = REPAIRED_DIR / "logs"

os.makedirs(LOG_DIR, exist_ok=True)

def extract_participant_id(filename: str) -> str:
    """
    Extracts participant ID from filenames like 'P001_repaired.csv'.
    Returns e.g. 'P001'.
    """
    # Regex: P + 3 digits + optional suffix
    m = re.match(r"(P\d{3})", filename)
    if not m:
        raise ValueError(f"Cannot extract participant ID from: {filename}")
    return m.group(1)

def build_master():
    matched_files = sorted(REPAIRED_DIR.glob("P*_repaired.csv"))
    if not matched_files:
        raise FileNotFoundError(f"No matched files found in: {REPAIRED_DIR}")

    print(f"Found {len(matched_files)} matched files:")
    for f in matched_files:
        print("  -", f.name)

    dfs = []
    for f in matched_files:
        pid = extract_participant_id(f.name)

        # Load CSV
        df = pd.read_csv(f)

        # Add participant_id column
        df.insert(0, "participant_id", pid)

        # Basic validation
        expected_cols = [
            "participant_id", "trial", "side",
            "onset_timestamp_utc",
            "response_timestamp_utc", "RT_seconds", "resp_status",
            "onset_unix", "belt_force_at_onset"
        ]
        missing = [c for c in expected_cols if c not in df.columns]
        if missing:
            print(f"[WARN] {f.name} is missing columns: {missing}")

        dfs.append(df)

    # Concatenate all participants
    master = pd.concat(dfs, ignore_index=True)

    # Sorting: participant then trial
    if "trial" in master.columns:
        master = master.sort_values(by=["participant_id", "trial"], ascending=True)

    # Output
    master_path = DATA_DIR / "master_trials_initial.csv"
    master.to_csv(master_path, index=False)
    print(f"\nMaster file written to: {master_path}")

    # QC summary
    participants = master["participant_id"].unique()
    print("\nQC Summary:")
    print("Participants:", len(participants))
    print(master.groupby("participant_id")["trial"].max())

    # Optional: log participants to file
    with open(LOG_DIR / "master_participants.txt", "w") as f_out:
        for pid in participants:
            f_out.write(pid + "\n")

if __name__ == "__main__":
    build_master()
