import os
os.makedirs("data/matched/resp_qc", exist_ok=True)

import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
from scipy.signal import butter, filtfilt, find_peaks

EXCLUDE_PIDS = ["P007", "P016"]

def load_belt_jsonl(path):
    rows = []
    with open(path, "r") as f:
        for line in f:
            rows.append(json.loads(line))
    df = pd.DataFrame(rows).sort_values("t_utc")
    return df

def bandpass(x, fs, low=0.05, high=1.0, order=4):
    nyq = 0.5 * fs
    b, a = butter(order, [low/nyq, high/nyq], btype='band')
    return filtfilt(b, a, x)


def detect_resting_peaks(xf, fs):
    mad = np.median(np.abs(xf - np.median(xf)))
    peaks, props = find_peaks(
        xf,
        distance=int(fs * 1.5),
        width=(int(fs*0.3), int(fs*3.0)),
        prominence=mad * 0.8
    )
    return peaks


def qc_plots_for_participant(pid, master_df, raw_dir, out_dir="data/matched/resp_qc"):
    # Load belt data
    belt_path = Path(raw_dir) / f"{pid}.jsonl"
    if not belt_path.exists():
        print(f"[WARN] No belt file for {pid}")
        return
    
    belt = load_belt_jsonl(belt_path)
    t = belt["t_utc"].to_numpy()
    x = belt["force"].to_numpy()
    
    # Estimate Fs
    dt = np.diff(t)
    fs = 1 / np.median(dt)
    
    # Filter & peaks
    xf = bandpass(x, fs)
    peaks = detect_resting_peaks(xf, fs)
    
    # Grab participant trials
    sub = master_df[master_df["participant_id"] == pid]
    
    # Plot 1 — Belt trace + peaks
    plt.figure(figsize=(12,4))
    plt.plot(t, x, alpha=0.4, label="raw")
    plt.plot(t, xf, alpha=0.8, label="filtered")
    plt.scatter(t[peaks], xf[peaks], color='red', s=15, label="peaks")
    plt.title(f"{pid} — Belt Trace + Peaks")
    plt.xlabel("Time (s, UTC)")
    plt.ylabel("Force")
    plt.legend()
    plt.tight_layout()
    plt.savefig(f"{out_dir}/{pid}_trace.png", dpi=150)
    plt.close()
    
    # Plot 2 — BPM histogram
    if "resp_freq_bpm" in sub.columns:
        bpm = sub["resp_freq_bpm"].dropna()
        plt.figure(figsize=(4,3))
        plt.hist(bpm, bins=20)
        plt.title(f"{pid} — Resp BPM")
        plt.xlabel("BPM")
        plt.ylabel("Count")
        plt.tight_layout()
        plt.savefig(f"{out_dir}/{pid}_bpm.png", dpi=150)
        plt.close()
    
    # Plot 3 — Phase histogram
    if "resp_phase_rad" in sub.columns:
        phase = sub["resp_phase_rad"].dropna()
        if len(phase) > 0:
            plt.figure(figsize=(4,3))
            plt.hist(phase, bins=24)
            plt.title(f"{pid} — Phase (radians)")
            plt.xlabel("Radians")
            plt.tight_layout()
            plt.savefig(f"{out_dir}/{pid}_phase.png", dpi=150)
            plt.close()

    # Plot 4 — inhale/exhale proportions
    if "inhale_exhale" in sub.columns:
        counts = sub["inhale_exhale"].value_counts()
        plt.figure(figsize=(4,3))
        counts.plot(kind="bar")
        plt.title(f"{pid} — Inhale/Exhale Count")
        plt.tight_layout()
        plt.savefig(f"{out_dir}/{pid}_inhale_exhale.png", dpi=150)
        plt.close()
    
    print(f"[OK] QC for {pid} saved -> {out_dir}")


def qc_all(master_csv="master_trials_phase.csv", raw_dir="data/raw", out_dir="data/matched/resp_qc"):
    df = pd.read_csv(master_csv)
    pids = df["participant_id"].unique()
    for pid in pids:
        if pid in EXCLUDE_PIDS:
            print(f"[SKIP] {pid} excluded from QC.")
            continue
        qc_plots_for_participant(pid, df, raw_dir, out_dir)

