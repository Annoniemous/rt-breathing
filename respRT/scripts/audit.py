def audit_file(df: pd.DataFrame, max_rt: float = 5.0):
    report = {}

    # --- RT checks (authoritative) ---
    rt = df["RT_seconds"]
    report["rt_invalid"] = (~rt.between(0, max_rt)).sum()

    # --- Offset ordering (authoritative) ---
    if {"scheduled_offset_s", "response_offset_s"}.issubset(df.columns):
        report["offset_order_violations"] = (
            df["response_offset_s"] < df["scheduled_offset_s"]
        ).sum()
    else:
        report["offset_order_violations"] = None

    # --- Timestamp ordering (diagnostic only) ---
    onset_ts = pd.to_datetime(
        df.get("actual_onset_timestamp_utc"), errors="coerce", utc=True
    )
    response_ts = pd.to_datetime(
        df.get("response_timestamp_utc"), errors="coerce", utc=True
    )

    report["timestamp_order_violations"] = (
        response_ts < onset_ts
    ).sum()

    return report
