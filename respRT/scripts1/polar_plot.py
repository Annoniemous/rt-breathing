import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# load and filter
df = pd.read_csv('./data/master_trials.csv')
valid = df[(df['resp_status']=='hit') & (~df['rt_outlier_any'])].copy()
valid = valid.dropna(subset=['resp_phase_rad']).copy()
valid = valid[~valid['participant_id'].isin(['P007','P016'])].copy()

# bin phase into 36 bins of 10 degrees (in radians)
nbins = 36
bins = np.linspace(0, 2*np.pi, nbins+1)
valid['phase_bin'] = np.digitize(valid['resp_phase_rad'], bins) - 1

# compute mean RT per bin
bin_means = valid.groupby('phase_bin')['RT_seconds'].mean()

# bin centers for plotting
bin_centers = (bins[:-1] + bins[1:]) / 2

# ensure length matches
bin_centers = bin_centers[:len(bin_means)]

# polar plot
plt.figure()
ax = plt.subplot(111, projection='polar')
ax.plot(bin_centers, bin_means.values)
ax.set_title('Mean RT by Respiratory Phase (Polar)')
plt.savefig("polar_plot.jpg", dpi=300, bbox_inches='tight')
plt.show()
