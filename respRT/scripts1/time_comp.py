import pandas as pd
import json
from pathlib import Path

# --- CONFIG ---
csv_dir = Path("./data/raw_rt")
jsonl_dir = Path("./data/raw_belt")

def get_csv_time_range(path):
    df = pd.read_csv(path)
    # We assume onset_timestamp_utc is representative of trial time span,
    # otherwise could also include response_timestamp_utc.
    times = pd.to_datetime(df["onset_timestamp_utc"])
    return times.min(), times.max()

def get_jsonl_time_range(path):
    t_values = []
    with open(path, "r") as f:
        for line in f:
            try:
                obj = json.loads(line)
                t_values.append(pd.to_datetime(obj["t_utc"], unit="s"))
            except Exception:
                pass
    if not t_values:
        return None, None
    return min(t_values), max(t_values)

def ranges_overlap(a_start, a_end, b_start, b_end):
    return max(a_start, b_start) <= min(a_end, b_end)

# --- MAIN ---
csv_files = sorted(csv_dir.glob("P*.csv"))
jsonl_files = sorted(jsonl_dir.glob("P*.jsonl"))

# Index JSONL by participant prefix (assuming P###...)
jsonl_map = {f.stem: f for f in jsonl_files}

results = []

for csv_file in csv_files:
    pid = csv_file.stem  # e.g. "P001"
    
    if pid not in jsonl_map:
        results.append((pid, "NO_JSONL_FILE", None))
        continue
    
    jsonl_file = jsonl_map[pid]
    
    csv_min, csv_max = get_csv_time_range(csv_file)
    belt_min, belt_max = get_jsonl_time_range(jsonl_file)
    
    if csv_min is None or belt_min is None:
        results.append((pid, "EMPTY_OR_INVALID", None))
        continue
    
    overlap = ranges_overlap(csv_min, csv_max, belt_min, belt_max)
    results.append((pid, "OVERLAP" if overlap else "NO_OVERLAP",
                    (csv_min, csv_max, belt_min, belt_max)))

# --- REPORT ---
print("\n=== OVERLAP CHECK RESULTS ===")
for pid, status, detail in results:
    print(f"{pid}: {status}")
    if detail:
        cmin, cmax, bmin, bmax = detail
        print(f"  CSV   range:  {cmin}  →  {cmax}")
        print(f"  JSONL range:  {bmin}  →  {bmax}")
