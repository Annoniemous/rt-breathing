import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Load and filter data
df = pd.read_csv('./data/master_trials.csv')
valid = df[(df['resp_status']=='hit') & (~df['rt_outlier_any'])]
valid = valid[~valid['participant_id'].isin(['P007','P016'])]

# 12 bins
bins = 12
valid['bin12'] = pd.cut(valid['resp_phase_rad'], bins=bins, labels=False)

# Mean RT per bin
bin_stats = valid.groupby('bin12')['RT_seconds'].mean()

# Prepare data
theta = np.linspace(0, 2*np.pi, bins, endpoint=False)
r = bin_stats.values

# Option 1: mean-centered and scaled (z-scores)
r_z = (r - r.mean()) / r.std()

# Option 2: percentage deviation from mean
r_pct = (r - r.mean()) / r.mean() * 100

# Plot mean-centered z-score version
fig = plt.figure()
ax = fig.add_subplot(111, projection='polar')
ax.plot(theta, r_z, marker='o')
ax.set_title('12-bin RT (Z-scored, mean-centered)')
plt.show()

# Plot percentage deviation version
fig = plt.figure()
ax = fig.add_subplot(111, projection='polar')
ax.plot(theta, r_pct, marker='o')
ax.set_title('12-bin RT (% deviation from mean)')
plt.show()
