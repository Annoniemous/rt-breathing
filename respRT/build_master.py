import json
import numpy as np
import pandas as pd
from pathlib import Path
from scipy.signal import butter, filtfilt, find_peaks, hilbert
from datetime import datetime, timezone

# -------------------------
# Directories
# -------------------------

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RT_DIR = DATA_DIR / "raw_rt"
PHASE_DIR = DATA_DIR / "raw_belt"

# -------------------------
# Helper: timestamp parsing
# -------------------------

def to_unix(ts):
    # expects '%Y-%m-%d %H:%M:%S.%f' in UTC
    if pd.isna(ts):
        return np.nan
    return (
        datetime
        .strptime(ts, "%Y-%m-%d %H:%M:%S.%f")
        .replace(tzinfo=timezone.utc)
        .timestamp()
    )

# -------------------------
# Belt loading + filtering
# -------------------------

def load_belt_jsonl(pid):
    path = PHASE_DIR / f"{pid}.jsonl"
    if not path.exists():
        raise FileNotFoundError(f"No belt file for {pid}")
    rows = []
    with open(path, "r") as f:
        for line in f:
            rows.append(json.loads(line))
    df = pd.DataFrame(rows).sort_values("t_utc").reset_index(drop=True)

    return df

def bandpass_filter(x, fs, low=0.05, high=1.0, order=4):
    nyq = 0.5 * fs
    b, a = butter(order, [low/nyq, high/nyq], btype="band")
    return filtfilt(b, a, x)

# -------------------------
# Phase extraction
# -------------------------

def compute_phase_model(t, x):
    dt = np.diff(t) # dt = time between consecutive samples
    fs = 1.0 / np.median(dt) # median(dt) = robust estimate of sampling interval

    # Remove slow drift + high-frequency noise to isolate breathing frequencies
    xf = bandpass_filter(x, fs) # fs = sampling frequency
    
    mad = np.median(np.abs(xf - np.median(xf))) # median absolute deviation (MAD) 
    # mad estimates amplitude variability
    # mad * 0.5 for peak prominence
    # troughs are found by flipping the signal (-xf), meaning deep valleys become peaks
    troughs, _ = find_peaks(-xf, prominence=mad * 0.5) 
    crests, _ = find_peaks(+xf, prominence=mad * 0.5)

    phase_deg = np.full_like(xf, np.nan, dtype=float)

    # Interpolation along a circular space
    # interp_wrap(270, 90, n) yields a smooth progression: 270º, 300º, 330º, 0º, 30º, 60º, 90º
    def interp_wrap(start, end, n):
        diff = (end - start) % 360
        return (start + np.linspace(0, diff, n)) % 360

    # trough (270°) -> crest (90°)
    for tr in troughs:
        cs = [c for c in crests if c > tr]
        if cs:
            C = cs[0]
            seg = np.arange(tr, C+1)
            phase_deg[seg] = interp_wrap(270, 90, len(seg))

    # crest -> trough
    for C in crests:
        ts = [tr for tr in troughs if tr > C]
        if ts:
            T = ts[0]
            seg = np.arange(C, T+1)
            phase_deg[seg] = np.linspace(90, 270, len(seg))

    phase_deg = phase_deg % 360
    return phase_deg, xf

def compute_hilbert_phase(t, x):
    """
    Returns phase in degrees [0,360), radians [0,2π),
    and amplitude envelope.
    """
    dt = np.diff(t)
    fs = 1.0 / np.median(dt)

    # narrow-ish band for respiration
    xf = bandpass_filter(x, fs)

    analytic = hilbert(xf)
    phase_rad = np.angle(analytic)            # [-π, π]
    phase_rad = np.mod(phase_rad, 2*np.pi)    # [0, 2π)
    phase_deg = np.degrees(phase_rad)         # [0, 360)

    amp = np.abs(analytic)
    return phase_deg, phase_rad, xf, amp

# -------------------------
# Interpolation
# -------------------------

def interp_at(t, y, target):
    # assumes t sorted
    k = np.searchsorted(t, target)
    if k == 0 or k >= len(t):
        return np.nan
    t0, t1 = t[k-1], t[k]
    y0, y1 = y[k-1], y[k]
    if t1 <= t0:
        return np.nan
    w = (target - t0) / (t1 - t0)
    return y0 * (1 - w) + y1 * w


def interp_phase_deg(t, phase, ts):
    k = np.searchsorted(t, ts)
    if k == 0 or k >= len(t):
        return np.nan

    p0, p1 = phase[k-1], phase[k]
    dt = (ts - t[k-1]) / (t[k] - t[k-1])  # interpolation weight

    # minimal angular difference
    diff = ((p1 - p0 + 180) % 360) - 180

    return (p0 + dt * diff) % 360

# -------------------------
# Outlier detection
# -------------------------

def detect_rt_outliers(df):
    df["rt_outlier_sd"] = False
    for pid, sub in df.groupby("p_id"):
        # use only hits for distribution
        hits = sub[sub["resp_status"] == "hit"]

        if len(hits) < 2:
            continue  # cannot compute SD

        mean_rt = hits["RT"].mean()
        sd_rt = hits["RT"].std(ddof=1)

        lower = mean_rt - 3 * sd_rt
        upper = mean_rt + 3 * sd_rt

        # identify outliers within hits
        outlier_hits = hits[(hits["RT"] < lower) | (hits["RT"] > upper)]
        outlier_indices = outlier_hits.index

        df.loc[outlier_indices, "rt_outlier_sd"] = True

    return df

# -------------------------
# Main builder
# -------------------------

def build_master():
    rt_files = sorted(RT_DIR.glob("P*.csv"))
    if not rt_files:
        raise RuntimeError("No behaviour files found.")

    master_list = []

    for f in rt_files:
        pid = f.stem.split("_")[0]   # e.g. "P001"
        beh = pd.read_csv(f)

        # parse and convert timestamps to unix
        beh["onset_unix"] = beh["onset_timestamp_utc"].apply(to_unix)
        beh["response_unix"] = beh["response_timestamp_utc"].apply(to_unix)
        
        beh["p_id"] = pid
        beh["RT"] = beh["RT_seconds"]

        # load belt
        belt = load_belt_jsonl(pid)
        t = belt["t_utc"].to_numpy()
        x = belt["force"].to_numpy()

        # PEAK/TROUGH MODEL
        phase_deg, xf = compute_phase_model(t, x)

        # HILBERT MODEL
        phase_deg_hilb, phase_rad_hilb, xf_hilb, amp_hilb = compute_hilbert_phase(t, x)

        # interpolate features at onset + mid
        onset_phase = []
        mid_phase = []
        force_onset = []
        force_mid = []
        inhale_onset = []
        inhale_mid = []
        hilbert_onset = []
        hilbert_mid = []
        amp_onset = []
        amp_mid = []

        for _, row in beh.iterrows():
            onset = row["onset_unix"]

            if np.isnan(onset):
                pod = pmd = fod = fmd = np.nan
                inhale_o = inhale_m = np.nan
                hilb_o = hilb_m = np.nan
                amp_o = amp_m = np.nan

            else:
                pod = interp_phase_deg(t, phase_deg, onset)
                fod = interp_at(t, xf, onset)
                hilb_o = interp_phase_deg(t, phase_deg_hilb, onset)
                amp_o = interp_at(t, amp_hilb, onset)

                if np.isnan(pod):
                    inhale_o = np.nan
                else:
                    inhale_o = "inhale" if (pod >= 270 or pod < 90) else "exhale"

                if np.isnan(row["RT"]):
                    pmd = fmd = hilb_m = amp_m = inhale_m = np.nan
                else:
                    mid = onset + row["RT"] / 2
                    pmd = interp_phase_deg(t, phase_deg, mid)
                    fmd = interp_at(t, xf, mid)
                    hilb_m = interp_phase_deg(t, phase_deg_hilb, mid)
                    amp_m = interp_at(t, amp_hilb, mid)

                    if np.isnan(pmd):
                        inhale_m = np.nan
                    else:
                        inhale_m = "inhale" if (pmd >= 270 or pmd < 90) else "exhale"

            onset_phase.append(pod)
            mid_phase.append(pmd)
            force_onset.append(fod)
            force_mid.append(fmd)
            inhale_onset.append(inhale_o)
            inhale_mid.append(inhale_m)
            hilbert_onset.append(hilb_o)
            hilbert_mid.append(hilb_m)
            amp_onset.append(amp_o)
            amp_mid.append(amp_m)


        beh["onset_phase_deg"] = onset_phase
        beh["mid_phase_deg"] = mid_phase
        beh["belt_force_onset"] = force_onset
        beh["belt_force_mid"] = force_mid
        beh["inhale_exhale_onset"] = inhale_onset
        beh["inhale_exhale_mid"] = inhale_mid
        beh["onset_phase_deg_hilbert"] = hilbert_onset
        beh["mid_phase_deg_hilbert"]   = hilbert_mid
        beh["amp_onset_hilbert"] = amp_onset
        beh["amp_mid_hilbert"]   = amp_mid

        # circular encoding
        beh["onset_phase_rad"] = np.deg2rad(beh["onset_phase_deg"])
        beh["mid_phase_rad"] = np.deg2rad(beh["mid_phase_deg"])
        beh["onset_phase_sin"] = np.sin(beh["onset_phase_rad"])
        beh["onset_phase_cos"] = np.cos(beh["onset_phase_rad"])
        beh["mid_phase_sin"] = np.sin(beh["mid_phase_rad"])
        beh["mid_phase_cos"] = np.cos(beh["mid_phase_rad"])

        # circular encoding (Hilbert phase)
        beh["onset_phase_rad_hilbert"] = np.deg2rad(beh["onset_phase_deg_hilbert"])
        beh["mid_phase_rad_hilbert"]   = np.deg2rad(beh["mid_phase_deg_hilbert"])

        beh["onset_phase_sin_hilbert"] = np.sin(beh["onset_phase_rad_hilbert"])
        beh["onset_phase_cos_hilbert"] = np.cos(beh["onset_phase_rad_hilbert"])
        beh["mid_phase_sin_hilbert"]   = np.sin(beh["mid_phase_rad_hilbert"])
        beh["mid_phase_cos_hilbert"]   = np.cos(beh["mid_phase_rad_hilbert"])

        master_list.append(beh)

    master = pd.concat(master_list, ignore_index=True)
    master = detect_rt_outliers(master)

    # select final columns in correct order
    cols = [
        "p_id", "trial",
        "RT", "side", 
        "onset_phase_deg", "mid_phase_deg",
        "inhale_exhale_onset", "inhale_exhale_mid",
        "belt_force_onset", "belt_force_mid",
        "onset_phase_sin", "onset_phase_cos",
        "mid_phase_sin", "mid_phase_cos",
        "onset_phase_deg_hilbert",
        "mid_phase_deg_hilbert",
        "onset_phase_sin_hilbert",
        "onset_phase_cos_hilbert",
        "mid_phase_sin_hilbert",
        "mid_phase_cos_hilbert",
        "amp_onset_hilbert",
        "amp_mid_hilbert",
        "rt_outlier_sd"
    ]
    master = master[cols]

    out_path = DATA_DIR / "master_trials.csv"
    master.to_csv(out_path, index=False)
    print(f"Master trials written to {out_path}")

if __name__ == "__main__":
    build_master()
