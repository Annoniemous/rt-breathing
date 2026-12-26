import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
MATCHED_DIR = DATA_DIR / "matched"
LOG_DIR = MATCHED_DIR / "logs"

PHYS_MIN = 0.150
PHYS_MAX = 2.000

def detect_rt_outliers(input_file="master_trials_initial.csv",
                       output_file="master_trials_outliers.csv"):
    
    inp = DATA_DIR / input_file
    out = DATA_DIR / output_file

    if not inp.exists():
        raise FileNotFoundError(f"Input file not found: {inp}")

    df = pd.read_csv(inp)

    # Step 1: Physiological cutoff flags
    df["rt_outlier_physiological"] = ~df["RT_seconds"].between(PHYS_MIN, PHYS_MAX)

    # Step 2: Participant-wise IQR trimming
    df["rt_outlier_iqr"] = False

    for pid, sub in df.groupby("participant_id"):
        q1 = sub["RT_seconds"].quantile(0.25)
        q3 = sub["RT_seconds"].quantile(0.75)
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr

        mask = (
            (df["participant_id"] == pid) &
            ((df["RT_seconds"] < lower) | (df["RT_seconds"] > upper))
        )
        df.loc[mask, "rt_outlier_iqr"] = True

    # Step 3: Combine
    df["rt_outlier_any"] = df["rt_outlier_physiological"] | df["rt_outlier_iqr"]

    # Save
    df.to_csv(out, index=False)

    # QC Summary
    total = len(df)
    any_out = df["rt_outlier_any"].sum()
    ratio = any_out / total * 100

    print("====================================")
    print(" RT Outlier Detection Summary")
    print("====================================")
    print(f"Input:   {inp.name}")
    print(f"Output:  {out.name}")
    print(f"Total trials: {total}")
    print(f"Outliers (any): {any_out}  ({ratio:.2f}%)")
    print("\nOutlier ratio by participant:")
    print(df.groupby("participant_id")["rt_outlier_any"].mean().round(3))
    print("====================================")

    # Optional QC log
    log_path = LOG_DIR / "rt_outlier_qc.txt"
    with open(log_path, "w") as f_out:
        f_out.write(f"Total trials: {total}\n")
        f_out.write(f"Outliers (any): {any_out} ({ratio:.2f}%)\n\n")
        f_out.write("Outlier ratio by participant:\n")
        for pid, val in df.groupby("participant_id")["rt_outlier_any"].mean().items():
            f_out.write(f"{pid}: {val:.3f}\n")

if __name__ == "__main__":
    detect_rt_outliers()
