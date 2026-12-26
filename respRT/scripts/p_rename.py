raise SystemExit(
    "Already applied in January 2026. Running this again would delete data. "
    "Kept only as a record of the participant renumbering."
)

from pathlib import Path

# --- CONFIGURATION ---

# Directories to scan
root_dirs = [
    Path("participants"),
    Path("data/raw"),
    Path("data/matched"),
    Path("data/clean"),
    Path("data/raw_belt"),
    Path("data/raw_rt"),
    Path("data/repaired"),
]

# Mapping: old_id -> new_id
mapping = {
    "P006": "P001", "P007": "P002", "P008": "P003", "P009": "P004",
    "P010": "P005", "P011": "P006", "P012": "P007", "P013": "P008",
    "P014": "P009", "P015": "P010", "P016": "P011", "P017": "P012",
    "P018": "P013", "P019": "P014", "P020": "P015", "P021": "P016",
    "P022": "P017", "P023": "P018", "P024": "P019", "P025": "P020",
    "P026": "P021", "P027": "P022", "P028": "P023", "P029": "P024",
}

# --- END CONFIGURATION ---


def phase1_temp_rename():
    print("PHASE 1: Converting old IDs to TEMP_ new IDs")
    for root in root_dirs:
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            stem = path.stem
            for old, new in mapping.items():
                if stem.startswith(old):
                    tmp_stem = stem.replace(old, f"TEMP_{new}")
                    tmp_path = path.with_name(tmp_stem + path.suffix)
                    print(f"  {path} → {tmp_path}")
                    path.rename(tmp_path)
                    break


def phase2_cleanup_conflicts():
    print("PHASE 2 (prep): Removing pre-existing conflicting final files")
    for root in root_dirs:
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            stem = path.stem
            if stem.startswith("TEMP_"):
                final_stem = stem.replace("TEMP_", "")
                final_path = path.with_name(final_stem + path.suffix)
                if final_path.exists():
                    print(f"  Removing existing file: {final_path}")
                    final_path.unlink()


def phase2_final_rename():
    print("PHASE 2: Converting TEMP_ new IDs to final IDs")
    for root in root_dirs:
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            stem = path.stem
            if stem.startswith("TEMP_"):
                final_stem = stem.replace("TEMP_", "")
                final_path = path.with_name(final_stem + path.suffix)
                print(f"  {path} → {final_path}")
                path.rename(final_path)


if __name__ == "__main__":
    phase1_temp_rename()
    phase2_cleanup_conflicts()
    phase2_final_rename()
    print("DONE.")
