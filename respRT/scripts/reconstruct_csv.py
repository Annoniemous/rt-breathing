import pandas as pd
from pathlib import Path

# -------------------------
# Paths
# -------------------------
ALIGNED_DIR = Path("aligned")      # *_stim_belt_aligned.csv
STIM_DIR    = Path("to_fix")    # original corrupted stimulus CSVs
OUT_DIR     = Path("reconstructed")
OUT_DIR.mkdir(exist_ok=True)

# -------------------------
# Helper
# -------------------------
def extract_base_utc(pid):
    stim_file = STIM_DIR / f"{pid}.csv"
    aligned_file = ALIGNED_DIR / f"{pid}_stim_belt_aligned.csv"

    stim = pd.read_csv(stim_file)
    aligned = pd.read_csv(aligned_file)

    # Ensure numeric trials
    stim["trial"] = pd.to_numeric(stim["trial"], errors="coerce")
    aligned["trial"] = pd.to_numeric(aligned["trial"], errors="coerce")

    # Identify first trial robustly
    first_trial = aligned["trial"].min()

    stim_t1 = stim.loc[stim["trial"] == first_trial]
    aligned_t1 = aligned.loc[aligned["trial"] == first_trial]

    if stim_t1.empty or aligned_t1.empty:
        raise ValueError(
            f"{pid}: Cannot find matching first trial "
            f"(trial={first_trial}) in both files"
        )

    stim_t1 = stim_t1.iloc[0]
    aligned_t1 = aligned_t1.iloc[0]

    scheduled_utc = pd.to_datetime(stim_t1["scheduled_timestamp_utc"])
    stim_rel_sec = aligned_t1["stim_rel_sec"]

    base_utc = scheduled_utc - pd.to_timedelta(stim_rel_sec, unit="s")
    return base_utc



# -------------------------
# Main loop
# -------------------------
for aligned_file in ALIGNED_DIR.glob("*_stim_belt_aligned.csv"):
    pid = aligned_file.stem.replace("_stim_belt_aligned", "")
    stim_file = STIM_DIR / f"{pid}.csv"

    if not stim_file.exists():
        print(f"⚠️ Missing stimulus CSV for {pid}")
        continue

    print(f"🔧 Processing {pid}")

    base_utc = extract_base_utc(pid)
    aligned = pd.read_csv(aligned_file)

    # Offsets
    aligned["scheduled_offset_s"] = aligned["stim_rel_sec"]
    aligned["actual_onset_offset_s"] = aligned["stim_rel_sec"]
    aligned["response_offset_s"] = aligned["stim_rel_sec"] + aligned["RT_seconds"]

    # Absolute timestamps
    aligned["scheduled_timestamp_utc"] = base_utc + pd.to_timedelta(
        aligned["scheduled_offset_s"], unit="s"
    )
    aligned["actual_onset_timestamp_utc"] = aligned["scheduled_timestamp_utc"]
    aligned["response_timestamp_utc"] = base_utc + pd.to_timedelta(
        aligned["response_offset_s"], unit="s"
    )

    out = aligned[
        [
            "trial",
            "side",
            "scheduled_timestamp_utc",
            "actual_onset_timestamp_utc",
            "response_timestamp_utc",
            "RT_seconds",
            "resp_status",
            "scheduled_offset_s",
            "actual_onset_offset_s",
            "response_offset_s",
        ]
    ]

    outfile = OUT_DIR / f"{pid}_reconstructed.csv"
    out.to_csv(outfile, index=False)

    print(f"✅ Saved {outfile}")
