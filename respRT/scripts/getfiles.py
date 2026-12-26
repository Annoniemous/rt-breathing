import shutil
from pathlib import Path

# ====== CONFIG ======
SOURCE_DIR = Path("data/trials (2)/")
TARGET_DIR = Path("data/raw")
EXTENSIONS = {".csv", ".jsonl"}
# ====================

TARGET_DIR.mkdir(parents=True, exist_ok=True)

def copy_with_rename(src_file: Path, target_dir: Path):
    target_file = target_dir / src_file.name

    if not target_file.exists():
        shutil.copy2(src_file, target_file)
        return

    stem = src_file.stem
    suffix = src_file.suffix
    counter = 1

    while True:
        new_name = f"{stem}__{counter}{suffix}"
        new_target = target_dir / new_name
        if not new_target.exists():
            shutil.copy2(src_file, new_target)
            return
        counter += 1


for file_path in SOURCE_DIR.rglob("*"):
    if file_path.is_file() and file_path.suffix.lower() in EXTENSIONS:
        copy_with_rename(file_path, TARGET_DIR)

print("Done. All .csv and .jsonl files copied.")
