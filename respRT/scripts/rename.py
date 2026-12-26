import pandas as pd
from pathlib import Path
import shutil

# =========================
# CONFIGURATION
# =========================
RECONSTRUCTED_DIR = Path("data/to_fix_fixed")
ORIGINAL_DIR = Path("data/og_names")
PARTICIPANTS_CSV = Path("participants/participants.csv")

RECON_SUFFIX = "_repaired.csv"
SHEET_NAME = "participants"

# =========================
# LOAD PARTICIPANT MAPPING
# =========================
df = pd.read_excel(
    PARTICIPANTS_CSV,
    sheet_name=SHEET_NAME,
    usecols=[0, 1],
    dtype=str
)

df.columns = ["participant_id", "identifier"]
df = df.dropna()

id_map = dict(zip(df["participant_id"], df["identifier"]))

# =========================
# PROCESS FILES
# =========================
for recon_file in RECONSTRUCTED_DIR.glob(f"*{RECON_SUFFIX}"):

    participant_id = recon_file.stem.replace("_repaired", "")

    if participant_id not in id_map:
        print(f"[SKIP] No identifier found for participant {participant_id}")
        continue

    identifier = id_map[participant_id]

    # Find original files containing identifier
    matches = [
        f for f in ORIGINAL_DIR.glob("*.csv")
        if identifier in f.name
    ]

    if len(matches) == 0:
        print(f"[SKIP] No original file found containing identifier '{identifier}'")
        continue

    if len(matches) > 1:
        print(f"[SKIP] Multiple original files found for identifier '{identifier}':")
        for m in matches:
            print(f"        {m.name}")
        continue

    original_file = matches[0]
    new_name = original_file.name
    new_path = recon_file.with_name(new_name)

    if new_path.exists():
        print(f"[SKIP] Target file already exists: {new_name}")
        continue

    # Rename (or use shutil.move if directories differ)
    recon_file.rename(new_path)

    print(f"[OK] {recon_file.name} → {new_name}")
