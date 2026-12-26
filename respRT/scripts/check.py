import pandas as pd
from pathlib import Path
import numpy as np

# ================= CONFIG =================
DATA_DIR = Path("data/raw")  # <-- change this
MAX_RT = 5.0            # seconds
RT_TOL = 0.01           # 10 ms tolerance
OFFSET_TOL = 0.01       # 10 ms tolerance
# ==========================================


def validate_file(csv_path: Path) -> dict:
    df = pd.read_csv(csv_path)

    report = {
        "file": csv_path.name,
        "rows": len(df),
        "timestamp_order_errors": 0,
        "negative_rt": 0,
        "rt_too_large": 0,
        "rt_timestamp_mismatch": 0,
        "rt_offset_mismatch": 0,
        "offset_order_errors": 0,
        "unfixable_rows": 0,
    }

    # Parse timestamps
    df["actual_onset_timestamp_utc"] = pd.to_datetime(
        df["actual_onset_timestamp_utc"], errors="coerce", utc=True
    )
    df["response_timestamp_utc"] = pd.to_datetime(
        df["response_timestamp_utc"], errors="coerce", utc=True
    )

    for _, row in df.iterrows():
        if row.get("resp_status") == "false_positive":
            continue

        rt = row.get("RT_seconds")

        onset_ts = row.get("actual_onset_timestamp_utc")
        resp_ts = row.get("response_timestamp_utc")

        onset_off = row.get("actual_onset_offset_s")
        resp_off = row.get("response_offset_s")

        # --- RT sanity ---
        if pd.isna(rt):
            report["unfixable_rows"] += 1
            continue

        if rt < 0:
            report["negative_rt"] += 1

        if rt > MAX_RT:
            report["rt_too_large"] += 1

        # --- Timestamp ordering ---
        if pd.notna(onset_ts) and pd.notna(resp_ts):
            if resp_ts < onset_ts:
                report["timestamp_order_errors"] += 1
            else:
                rt_ts = (resp_ts - onset_ts).total_seconds()
                if abs(rt_ts - rt) > RT_TOL:
                    report["rt_timestamp_mismatch"] += 1

        # --- Offset ordering ---
        if pd.notna(onset_off) and pd.notna(resp_off):
            if resp_off < onset_off:
                report["offset_order_errors"] += 1
            else:
                rt_off = resp_off - onset_off
                if abs(rt_off - rt) > OFFSET_TOL:
                    report["rt_offset_mismatch"] += 1

    return report


def run_audit(directory: Path):
    csv_files = sorted(directory.glob("*.csv"))
    all_reports = []

    print(f"\nAuditing {len(csv_files)} CSV files...\n")

    for csv in csv_files:
        rep = validate_file(csv)
        all_reports.append(rep)

        problems = sum(
            v for k, v in rep.items()
            if k not in {"file", "rows"}
        )

        status = "OK" if problems == 0 else "ISSUES"
        print(f"[{status}] {csv.name} — {problems} issues")

    # Summary table
    audit_df = pd.DataFrame(all_reports)
    print("\n=== SUMMARY ===")
    print(audit_df.drop(columns=["file"]).sum())

    return audit_df


if __name__ == "__main__":
    run_audit(DATA_DIR)
