import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# load and filter
df = pd.read_csv('./data/master_trials.csv')
df = df[~df['participant_id'].isin(['P007','P016'])].copy()
valid = df[(df['resp_status']=='hit') & (~df['rt_outlier_any'])].dropna(subset=['inhale_exhale']).copy()
valid['Subject']=valid['participant_id']
valid['Ear']=valid['side']
valid['Phase']=valid['inhale_exhale']

# normalization (Cousineau-Morey)
grand_mean = valid['RT_seconds'].mean()
valid['subj_mean'] = valid.groupby('Subject')['RT_seconds'].transform('mean')
valid['RT_norm'] = valid['RT_seconds'] - valid['subj_mean'] + grand_mean

# aggregate normalized means per Subject x Ear x Phase
agg = valid.groupby(['Subject','Ear','Phase'], as_index=False)['RT_norm'].mean()

# Morey correction factor for 4 cells
k = 4
morey = np.sqrt(k/(k-1))

# summary stats
summary = agg.groupby(['Ear','Phase'])['RT_norm'].agg(['mean','count','std']).reset_index()
summary['se'] = summary['std'] / np.sqrt(summary['count'])

# get t critical or use normal
try:
    from scipy.stats import t
    crit = t.ppf(0.975, summary['count']-1)
except:
    crit = 1.96

summary['ci95'] = summary['se'] * crit * morey

# plotting
fig, ax = plt.subplots()
phases = ['inhale','exhale']
for ear in summary['Ear'].unique():
    data = summary[summary['Ear']==ear].set_index('Phase').loc[phases].reset_index()
    ax.errorbar(data['Phase'], data['mean'], yerr=data['ci95'], marker='o', label=ear)

ax.set_xlabel('Respiratory Phase')
ax.set_ylabel('RT (normalized, seconds)')
ax.set_title('Normalized RT: Ear x Respiratory Phase (mean ±95% CI)')
ax.legend(title='Ear')
fig.savefig("anova_interaction_plot.jpg", dpi=300, bbox_inches='tight')
plt.show()
