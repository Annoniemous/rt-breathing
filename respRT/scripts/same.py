import csv
import json
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path("to_fix")  # <-- change this

# -------------------------------------------------
# Helpers
# -------------------------------------------------
def parse_csv_time(s: str):
    if not s:
        return None
    return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)

def unix_to_utc(ts: float):
    return datetime.fromtimestamp(ts, tz=timezone.utc)

def get_csv_range(csv_path: Path):
    times = []
    with csv_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            for key in (
                "scheduled_timestamp_utc",
                "actual_onset_timestamp_utc",
                "response_timestamp_utc",
            ):
                t = parse_csv_time(row.get(key, ""))
                if t:
                    times.append(t)

    if not times:
        raise ValueError("No valid timestamps in CSV")

    return min(times), max(times)

def get_jsonl_range(jsonl_path: Path):
    times = []
    with jsonl_path.open(encoding="utf-8") as f:
        for line in f:
            obj = json.loads(line)
            times.append(unix_to_utc(obj["t_utc"]))

    if not times:
        raise ValueError("No timestamps in JSONL")

    return min(times), max(times)

# -------------------------------------------------
# Pair files by stem
# -------------------------------------------------
csv_files = {p.stem: p for p in DATA_DIR.glob("*.csv")}
jsonl_files = {p.stem: p for p in DATA_DIR.glob("*.jsonl")}

common_stems = sorted(csv_files.keys() & jsonl_files.keys())

if not common_stems:
    raise RuntimeError("No matching CSV/JSONL pairs found.")

# -------------------------------------------------
# Batch processing
# -------------------------------------------------
results = []

for stem in common_stems:
    csv_path = csv_files[stem]
    jsonl_path = jsonl_files[stem]

    try:
        csv_start, csv_end = get_csv_range(csv_path)
        jsonl_start, jsonl_end = get_jsonl_range(jsonl_path)

        overlap_start = max(csv_start, jsonl_start)
        overlap_end = min(csv_end, jsonl_end)

        overlap_exists = overlap_start <= overlap_end
        overlap_seconds = (
            (overlap_end - overlap_start).total_seconds()
            if overlap_exists
            else 0.0
        )

        results.append({
            "file": stem,
            "csv_start": csv_start,
            "csv_end": csv_end,
            "jsonl_start": jsonl_start,
            "jsonl_end": jsonl_end,
            "overlap": overlap_exists,
            "overlap_seconds": overlap_seconds,
        })

    except Exception as e:
        results.append({
            "file": stem,
            "error": str(e),
        })

# -------------------------------------------------
# Report
# -------------------------------------------------
print("\n=== Batch overlap report ===\n")

ok = 0
fail = 0
error = 0

for r in results:
    print(f"File pair: {r['file']}")

    if "error" in r:
        print(f"  ERROR: {r['error']}")
        error += 1
    else:
        print(f"  CSV:   {r['csv_start']} → {r['csv_end']}")
        print(f"  JSONL: {r['jsonl_start']} → {r['jsonl_end']}")
        print(f"  Overlap: {r['overlap']}")
        if r["overlap"]:
            print(f"  Overlap duration (s): {r['overlap_seconds']:.6f}")
            ok += 1
        else:
            fail += 1
    print()

print("=== Summary ===")
print(f"Pairs checked: {len(results)}")
print(f"With overlap:  {ok}")
print(f"No overlap:    {fail}")
print(f"Errors:        {error}")
