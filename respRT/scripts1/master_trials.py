import json
import numpy as np
import pandas as pd
from pathlib import Path
from scipy.signal import butter, filtfilt, find_peaks

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"


def load_belt_jsonl(path):
    rows = []
    with open(path, "r") as f:
        for line in f:
            rows.append(json.loads(line))
    df = pd.DataFrame(rows)
    df = df.sort_values("t_utc")
    df = df.reset_index(drop=True)
    return df


def bandpass_filter(x, fs, low=0.05, high=1.0, order=4):
    nyq = 0.5 * fs
    b, a = butter(order, [low / nyq, high / nyq], btype='band')
    return filtfilt(b, a, x)


def compute_phase_for_participant(pid, master_sub):
    """
    Wrapped respiratory phase extraction at belt-sample resolution (0–360°),
    then interpolation to trial timestamps.
    """
    belt_path = RAW_DIR / f"{pid}.jsonl"
    if not belt_path.exists():
        raise FileNotFoundError(f"Belt file not found: {belt_path}")

    # Load belt time series
    df = load_belt_jsonl(belt_path)
    t = df["t_utc"].to_numpy()
    x = df["force"].to_numpy()

    # Estimate sampling rate
    dt = np.diff(t)
    if len(dt) == 0 or np.any(dt <= 0):
        raise RuntimeError(f"Invalid or insufficient timestamps for participant {pid}")

    fs = 1.0 / np.median(dt)

    # Filter belt
    xf = bandpass_filter(x, fs)

    # --- Wrapped Phase Model (trough=270°, crest=90°) ---

    # Detect troughs & crests
    # Using median absolute deviation for robust prominence
    mad = np.median(np.abs(xf - np.median(xf)))
    troughs, _ = find_peaks(-xf, prominence=mad * 0.5)
    crests, _ = find_peaks(+xf, prominence=mad * 0.5)

    phase_deg = np.zeros_like(xf, dtype=float)

    # interpolation helper
    def interp_wrap(start_deg, end_deg, n):
        diff = (end_deg - start_deg) % 360
        return (start_deg + np.linspace(0, diff, n)) % 360

    # trough → crest: 270 → 90 wrapped
    for tr in troughs:
        cs = [c for c in crests if c > tr]
        if not cs:
            continue
        C = cs[0]
        seg = np.arange(tr, C + 1)
        phase_deg[seg] = interp_wrap(270, 90, len(seg))

    # crest → trough: 90 → 270 linear
    for C in crests:
        ts = [tr for tr in troughs if tr > C]
        if not ts:
            continue
        T = ts[0]
        seg = np.arange(C, T + 1)
        phase_deg[seg] = np.linspace(90, 270, len(seg))

    # fill edges (naive but avoids undefined leading/trailing)
    nz = np.where(np.diff(phase_deg) != 0)[0]
    if len(nz) > 0:
        first = nz[0]
        last = nz[-1]
        # before first defined
        phase_deg[:first] = np.linspace(
            (phase_deg[first] - 180) % 360,
            phase_deg[first],
            first
        )
        # after last defined
        phase_deg[last:] = np.linspace(
            phase_deg[last],
            (phase_deg[last] + 180) % 360,
            len(phase_deg) - last
        )

    phase_deg = phase_deg % 360

    # --- Interpolate to trial timestamps ---

    out = []
    for idx, row in master_sub.iterrows():
        tr = row["onset_unix"]

        k = np.searchsorted(t, tr)

        if k == 0 or k >= len(t):
            out.append((np.nan, np.nan, np.nan))
            continue

        t0, t1 = t[k - 1], t[k]
        p0, p1 = phase_deg[k - 1], phase_deg[k]

        if t1 <= t0:
            out.append((np.nan, np.nan, np.nan))
            continue

        w = (tr - t0) / (t1 - t0)
        phi = (p0 * (1 - w) + p1 * w) % 360

        inhale_exhale = "inhale" if phi < 180 else "exhale"
        phi_rad = np.deg2rad(phi)

        out.append((phi, phi_rad, inhale_exhale))

    return pd.DataFrame(
        out,
        index=master_sub.index,
        columns=["resp_phase_deg", "resp_phase_rad", "inhale_exhale"]
    )


def compute_resp_phase():
    master_path = DATA_DIR / "master_trials_outliers.csv"
    df = pd.read_csv(master_path)

    results = []
    for pid, sub in df.groupby("participant_id"):
        phase_df = compute_phase_for_participant(pid, sub)
        results.append(phase_df)

    phase = pd.concat(results).sort_index()
    merged = pd.concat([df, phase], axis=1)

    out_path = DATA_DIR / "master_trial.csv"
    merged.to_csv(out_path, index=False)
    print(f"Respiratory phase computed. Output: {out_path}")


if __name__ == "__main__":
    compute_resp_phase()
