import os
from pathlib import Path

# Base working directory (current directory)
BASE_DIR = Path(__file__).resolve().parent

# Paths
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"           
PARTICIPANTS_DIR = BASE_DIR / "participants" 
MATCHED_DIR = DATA_DIR / "matched"    
CLEAN_DIR = MATCHED_DIR / "clean"
LOG_DIR = MATCHED_DIR / "logs"     

# Optional: Create directories if they don't exist
for directory in [RAW_DIR, PARTICIPANTS_DIR, MATCHED_DIR, CLEAN_DIR]:
    os.makedirs(directory, exist_ok=True)

if __name__ == "__main__":
    # Test code or print statements can go here
    print(f"BASE_DIR: {BASE_DIR}")

