import pandas as pd
from datetime import timedelta

# ----------------------------
# Parameters (tune if needed)
# ----------------------------
CSV_IN  = "P006.csv"
CSV_OUT = "P006_cleaned.csv"

# anything larger than this is definitely broken
MAX_ONSET_DEVIATION_SEC = 1.0


# ----------------------------
# Load
# ----------------------------
df = pd.read_csv(CSV_IN)

# parse timestamps
for col in [
    "scheduled_timestamp_utc",
    "actual_onset_timestamp_utc",
    "response_timestamp_utc",
]:
    df[col] = pd.to_datetime(df[col], errors="coerce")


# ----------------------------
# Identify valid actual onsets
# ----------------------------
df["onset_deviation_sec"] = (
    df["actual_onset_timestamp_utc"] - df["scheduled_timestamp_utc"]
).dt.total_seconds()

df["actual_onset_valid"] = (
    df["onset_deviation_sec"].abs() <= MAX_ONSET_DEVIATION_SEC
)


# ----------------------------
# Estimate audio latency
# ----------------------------
valid_latency = df.loc[
    df["actual_onset_valid"], "onset_deviation_sec"
]

if valid_latency.empty:
    raise RuntimeError("No valid onset timestamps available to estimate latency.")

latency_sec = valid_latency.median()
latency = timedelta(seconds=latency_sec)

print(f"Estimated audio latency: {latency_sec*1000:.2f} ms")


# ----------------------------
# Construct best_onset_utc
# ----------------------------
def compute_best_onset(row):
    if row["actual_onset_valid"]:
        return row["actual_onset_timestamp_utc"]
    if pd.notna(row["scheduled_timestamp_utc"]):
        return row["scheduled_timestamp_utc"] + latency
    return pd.NaT


df["best_onset_utc"] = df.apply(compute_best_onset, axis=1)


# ----------------------------
# Sanity checks
# ----------------------------
# best_onset should be monotonic (ignoring NaTs)
if not df["best_onset_utc"].dropna().is_monotonic_increasing:
    print("⚠️ Warning: best_onset_utc is not strictly monotonic")

# RT recomputed from best_onset (diagnostic only)
df["RT_from_best_onset_sec"] = (
    df["response_timestamp_utc"] - df["best_onset_utc"]
).dt.total_seconds()


# ----------------------------
# Save
# ----------------------------
df.to_csv(CSV_OUT, index=False)

print(f"Cleaned file written to: {CSV_OUT}")
