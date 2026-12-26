import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

df = pd.read_csv('./data/master_trials.csv')
df = df[~df['participant_id'].isin(['P007','P016'])].copy()
valid = df[(df['resp_status']=='hit') & (~df['rt_outlier_any'])].dropna(subset=['inhale_exhale']).copy()
valid['Subject']=valid['participant_id']
valid['Ear']=valid['side']
valid['Phase']=valid['inhale_exhale']

conds = [('left','inhale'),('left','exhale'),('right','inhale'),('right','exhale')]
data = []
labels = []
for ear,phase in conds:
    vals = valid[(valid['Ear']==ear)&(valid['Phase']==phase)]['RT_seconds'].values
    data.append(vals)
    labels.append(f"{ear}\n{phase}")

fig, ax = plt.subplots(figsize=(8,5))
positions = range(len(data))
v = ax.violinplot(data, positions=positions, showmeans=False, showextrema=False, showmedians=False)

for i, vals in enumerate(data):
    x = np.random.normal(i, 0.04, size=len(vals))
    ax.scatter(x, vals, s=10)

box = ax.boxplot(data, positions=positions, widths=0.15, patch_artist=False, manage_ticks=False)

ax.set_xticks(list(positions))
ax.set_xticklabels(labels)
ax.set_ylabel("RT (s)")
ax.set_title("Raincloud-style RT by Ear × Phase")
fig.savefig("anova_raincloud.jpg", dpi=300, bbox_inches='tight')
plt.tight_layout()
plt.show()
