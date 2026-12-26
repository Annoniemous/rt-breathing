import pandas as pd
import matplotlib.pyplot as plt

# load and filter
df = pd.read_csv('./data/master_trials.csv')
df = df[~df['participant_id'].isin(['P007','P016'])].copy()
valid = df[(df['resp_status']=='hit') & (~df['rt_outlier_any'])].dropna(subset=['inhale_exhale']).copy()

# compute subject means collapsed across ear for Phase spaghetti
phase_means = valid.groupby(['participant_id','inhale_exhale'], as_index=False)['RT_seconds'].mean()

# pivot for plotting
pivot = phase_means.pivot(index='participant_id', columns='inhale_exhale', values='RT_seconds')

plt.figure()
for subj, row in pivot.iterrows():
    plt.plot(['inhale','exhale'], [row.get('inhale'), row.get('exhale')], marker='o')

plt.xlabel('Phase')
plt.ylabel('Mean RT (s)')
plt.title('Subject-level RT by Phase (Spaghetti Plot, collapsed across Ear)')
plt.savefig("anova_spaghetti_plot.jpg", dpi=300, bbox_inches='tight')
plt.show()
