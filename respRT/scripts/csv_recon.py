import pandas as pd
from datetime import timedelta
from pathlib import Path

# =========================
# CONFIG
# =========================
INPUT_DIR  = Path("data/corrupted/raw")      # folder with participant CSVs
OUTPUT_DIR = Path("data/corrupted/cleaned")    # output folder
OUTPUT_DIR.mkdir(exist_ok=True)

MAX_ONSET_DEVIATION_SEC = 1.0   # threshold for corruption detection


# =========================
# PROCESS ONE FILE
# =========================
def process_participant_csv(csv_path: Path):
    df = pd.read_csv(csv_path)

    # --- parse timestamps ---
    for col in [
        "scheduled_timestamp_utc",
        "actual_onset_timestamp_utc",
        "response_timestamp_utc",
    ]:
        df[col] = pd.to_datetime(df[col], errors="coerce")

    # --- identify stimulus rows only ---
    stim_mask = df["side"].isin(["left", "right"])

    # --- compute onset deviation ---
    df["onset_deviation_sec"] = (
        df["actual_onset_timestamp_utc"] - df["scheduled_timestamp_utc"]
    ).dt.total_seconds()

    df["actual_onset_valid"] = (
        stim_mask &
        df["onset_deviation_sec"].abs().le(MAX_ONSET_DEVIATION_SEC)
    )

    # --- estimate latency from valid trials ---
    latency_vals = df.loc[df["actual_onset_valid"], "onset_deviation_sec"]

    if latency_vals.empty:
        raise RuntimeError(f"No valid onset timestamps in {csv_path.name}")

    latency_sec = latency_vals.median()
    latency = timedelta(seconds=latency_sec)

    # --- reconstruct actual_onset_timestamp_utc ---
    def repaired_onset(row):
        if row["actual_onset_valid"]:
            return row["actual_onset_timestamp_utc"]
        if pd.notna(row["scheduled_timestamp_utc"]):
            return row["scheduled_timestamp_utc"] + latency
        return pd.NaT

    df["actual_onset_timestamp_utc"] = df.apply(repaired_onset, axis=1)

    # --- define t0 (first scheduled stimulus) ---
    t0 = df.loc[stim_mask, "scheduled_timestamp_utc"].min()

    # --- compute offsets ---
    df["scheduled_offset_s"] = (
        df["scheduled_timestamp_utc"] - t0
    ).dt.total_seconds()

    df["actual_onset_offset_s"] = (
        df["actual_onset_timestamp_utc"] - t0
    ).dt.total_seconds()

    df["response_offset_s"] = (
        df["response_timestamp_utc"] - t0
    ).dt.total_seconds()

    # --- clean presentation ---
    df = df[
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

    # --- save ---
    out_path = OUTPUT_DIR / csv_path.name
    df.to_csv(out_path, index=False)

    print(f"✓ Processed {csv_path.name} | latency ≈ {latency_sec*1000:.2f} ms")


# =========================
# BATCH RUN
# =========================
def main():
    csv_files = sorted(INPUT_DIR.glob("*.csv"))
    if not csv_files:
        raise RuntimeError("No CSV files found.")

    for csv in csv_files:
        process_participant_csv(csv)


if __name__ == "__main__":
    main()
