import json
import numpy as np
import pandas as pd
from pathlib import Path
from scipy.signal import butter, filtfilt, find_peaks, welch
import matplotlib.pyplot as plt

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "raw"

def debug_belt(pid):
    path = DATA_DIR / f"{pid}.jsonl"
    if not path.exists():
        print(f"[ERROR] Missing file for {pid}")
        return

    # Load
    rows = []
    with open(path) as f:
        for line in f:
            rows.append(json.loads(line))
    df = pd.DataFrame(rows).sort_values("t_utc")

    # Check basic structure
    print(f"Loaded {len(df)} samples for {pid}")
    if len(df) == 0:
        print("[EMPTY] No data in file.")
        return

    t = df["t_utc"].to_numpy()
    x = df["force"].to_numpy()

    # Estimate sampling rate
    dt = np.diff(t)
    fs = 1.0 / np.median(dt)
    print(f"Estimated Fs: {fs:.2f} Hz")

    # Plot raw segment
    plt.figure(figsize=(12,3))
    plt.plot(t - t[0], x, lw=0.7)
    plt.title(f"{pid} raw belt signal")
    plt.xlabel("Time (s)")
    plt.ylabel("Force")
    plt.show()

    # Filter
    def bandpass(x, fs, low=0.05, high=1.0, order=4):
        nyq = 0.5 * fs
        b, a = butter(order, [low/nyq, high/nyq], btype='band')
        return filtfilt(b, a, x)

    xf = bandpass(x, fs)

    # Peak detection sweeps
    configs = [
        {"name":"baseline", "distance":int(fs*1.5), "prom":0.3},
        {"name":"loose",    "distance":int(fs*1.0), "prom":0.1},
        {"name":"tight",    "distance":int(fs*2.0), "prom":0.5},
    ]

    print("\nPeak detection attempts:")
    for cfg in configs:
        mad = np.median(np.abs(xf - np.median(xf)))
        peaks, _ = find_peaks(
            xf,
            distance=cfg["distance"],
            prominence=mad * cfg["prom"]
        )
        print(f"{cfg['name']}: peaks={len(peaks)}")

    # Plot filtered + baseline peaks
    mad = np.median(np.abs(xf - np.median(xf)))
    peaks, _ = find_peaks(
        xf,
        distance=int(fs*1.5),
        prominence=mad*0.3
    )

    plt.figure(figsize=(12,3))
    plt.plot(t - t[0], xf, lw=0.7, label="filtered")
    plt.plot((t[peaks]-t[0]), xf[peaks], 'ro', label="peaks")
    plt.title(f"{pid} filtered + peaks")
    plt.xlabel("Time (s)")
    plt.legend()
    plt.show()

    # Spectral check
    f, pxx = welch(x, fs, nperseg=min(4096, len(x)))
    plt.figure(figsize=(6,4))
    plt.semilogy(f, pxx)
    plt.xlim(0, 1.0)
    plt.title(f"{pid} PSD (should see bump ~0.1-0.5 Hz)")
    plt.xlabel("Frequency (Hz)")
    plt.ylabel("PSD")
    plt.show()
