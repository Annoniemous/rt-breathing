from pathlib import Path

def batch_reconstruct_rt(directory: str):
    csvs = list(Path(directory).glob("*.csv"))
    print(f"Found {len(csvs)} CSV files")

    for path in csvs:
        df = pd.read_csv(path)
        df = reconstruct_rt(df)
        df.to_csv(path, index=False)
