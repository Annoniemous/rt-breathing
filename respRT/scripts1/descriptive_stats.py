import pandas as pd

# Load and filter data
df = pd.read_csv('./data/master_trials.csv')
df = df[~df['participant_id'].isin(['P007','P016'])].copy()
valid = df[(df['resp_status']=='hit') & (~df['rt_outlier_any'])].copy()
valid = valid.dropna(subset=['inhale_exhale'])

# Prep columns
valid['Ear'] = valid['side']
valid['RespPhase'] = valid['inhale_exhale']
valid['RT'] = valid['RT_seconds']

# Compute descriptives (trial-level)
desc = valid.groupby(['Ear','RespPhase']).agg(
    mean_RT=('RT','mean'),
    sd_RT=('RT','std'),
    n=('RT','count')
).reset_index()

# Optional rounding
desc['mean_RT'] = desc['mean_RT'].round(4)
desc['sd_RT'] = desc['sd_RT'].round(4)

# Save to CSV
out_path = './data/descriptives.csv'
desc.to_csv(out_path, index=False)

print(f"Saved: {out_path}")
print(desc)
