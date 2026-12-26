from pathlib import Path

directory = Path("data/raw")  # change if needed

for file in directory.glob("audireact_*.csv"):
    parts = file.stem.split("_")
    
    if len(parts) < 2:
        print(f"Skipping (unexpected format): {file.name}")
        continue

    participant_id = parts[1]
    new_name = file.with_name(f"{participant_id}.csv")

    if new_name.exists():
        print(f"Skipping (target exists): {new_name.name}")
        continue

    file.rename(new_name)
    print(f"{file.name} → {new_name.name}")
