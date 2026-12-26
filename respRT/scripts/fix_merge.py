import json
import pandas as pd
import numpy as np
from pathlib import Path

# ──────────────────────────── Configuration ────────────────────────────
DATA_DIR = Path("to_fix")            # directory with PXXX.csv and PXXX.jsonl
OUT_DIR = Path("aligned")
OUT_DIR.mkdir(exist_ok=True)

CSV_SUFFIX = ".csv"
JSONL_SUFFIX = ".jsonl"

# ──────────────────────────── Helpers ────────────────────────────
def load_jsonl(path):
    rows = []
    with path.open("r") as f:
        for line in f:
            try:
                rows.append(json.loads(line))
            except Exception:
                pass
    return pd.DataFrame(rows)

def interpolate_force(t, belt_t, belt_f):
    """
    Linear interpolation of belt force at time t.
    Returns None if t is outside belt range.
    """
    if t < belt_t[0] or t > belt_t[-1]:
        return None

    idx = np.searchsorted(belt_t, t)

    if idx == 0 or idx >= len(belt_t):
        return None

    t0, t1 = belt_t[idx - 1], belt_t[idx]
    f0, f1 = belt_f[idx - 1], belt_f[idx]

    if t1 == t0:
        return f0

    return f0 + (f1 - f0) * (t - t0) / (t1 - t0)

# ──────────────────────────── Batch processing ────────────────────────────
csv_files = sorted(DATA_DIR.glob(f"*{CSV_SUFFIX}"))

if not csv_files:
    raise RuntimeError("No CSV files found.")

for csv_path in csv_files:
    base = csv_path.stem
    jsonl_path = DATA_DIR / f"{base}{JSONL_SUFFIX}"

    if not jsonl_path.exists():
        print(f"[SKIP] No JSONL for {base}")
        continue

    print(f"[PROCESS] {base}")

    try:
        # ───── Load belt data ─────
        belt = load_jsonl(jsonl_path)
        if belt.empty or "t_utc" not in belt or "force" not in belt:
            print(f"  ⚠ Invalid belt data: {base}")
            continue

        belt["utc_dt"] = pd.to_datetime(belt["t_utc"], unit="s", utc=True)
        belt_anchor = belt["utc_dt"].iloc[0]
        belt["t_rel_sec"] = (belt["utc_dt"] - belt_anchor).dt.total_seconds()

        belt = belt.sort_values("t_rel_sec").reset_index(drop=True)
        belt_t = belt["t_rel_sec"].values
        belt_f = belt["force"].values

        # ───── Load CSV data ─────
        csv = pd.read_csv(csv_path)

        if "actual_onset_timestamp_utc" not in csv.columns:
            print(f"  ⚠ Missing onset column: {base}")
            continue

        csv["onset_dt"] = pd.to_datetime(
            csv["actual_onset_timestamp_utc"],
            utc=True,
            errors="coerce",
        )

        csv = csv.dropna(subset=["onset_dt"]).reset_index(drop=True)

        if csv.empty:
            print(f"  ⚠ No valid stimulus onsets: {base}")
            continue

        stim_anchor = csv["onset_dt"].iloc[0]
        csv["t_rel_sec"] = (csv["onset_dt"] - stim_anchor).dt.total_seconds()

        # ───── Align with interpolation ─────
        aligned_rows = []

        for _, stim in csv.iterrows():
            t = stim["t_rel_sec"]
            f_interp = interpolate_force(t, belt_t, belt_f)

            if f_interp is None:
                continue  # outside belt recording window

            aligned_rows.append({
                "trial": stim.get("trial"),
                "side": stim.get("side"),
                "stim_rel_sec": t,
                "belt_force_interp": f_interp,
                "RT_seconds": stim.get("RT_seconds"),
                "resp_status": stim.get("resp_status"),
            })

        if not aligned_rows:
            print(f"  ⚠ No aligned samples for {base}")
            continue

        aligned = pd.DataFrame(aligned_rows)

        # ───── Save ─────
        out_path = OUT_DIR / f"{base}_stim_belt_aligned.csv"
        aligned.to_csv(out_path, index=False)
        print(f"  ✓ Saved {out_path.name}")

    except Exception as e:
        print(f"  ❌ Failed {base}: {e}")

print("\nBatch interpolation complete.")
