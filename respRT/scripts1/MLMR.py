import pandas as pd
import numpy as np
import statsmodels.formula.api as smf
import matplotlib.pyplot as plt

df = pd.read_csv('./data/master_trials.csv')
df = df[~df['participant_id'].isin(['P007','P016'])].copy()
valid = df[(df['resp_status']=='hit') & (~df['rt_outlier_any'])].copy()
valid = valid.dropna(subset=['resp_phase_rad','RT_seconds'])

valid['sin_phase'] = np.sin(valid['resp_phase_rad'])
valid['cos_phase'] = np.cos(valid['resp_phase_rad'])
valid['Ear'] = valid['side'].astype('category')
valid['Subject'] = valid['participant_id'].astype('category')

model = smf.mixedlm("RT_seconds ~ sin_phase + cos_phase + Ear",
                    data=valid,
                    groups=valid["Subject"]).fit()

print(model.summary().as_text())


# Get the summary as a string
summary_text = str(model.summary().as_text())

# Save to a .txt file
with open('mixed_model_summary.txt', 'w') as f:
    f.write(summary_text)



bins = np.linspace(0, 2*np.pi, 13)
valid['phase_bin'] = pd.cut(valid['resp_phase_rad'], bins, include_lowest=True, labels=False)

bin_means = valid.groupby('phase_bin')['RT_seconds'].mean()
bin_centers = (bins[:-1] + bins[1:]) / 2

fig, ax = plt.subplots()
ax.plot(bin_centers, bin_means)
ax.set_xticks(bin_centers)
ax.set_xticklabels([f"{int(np.degrees(c))}°" for c in bin_centers], rotation=45)
ax.set_xlabel("Respiratory phase (degrees)")
ax.set_ylabel("RT (seconds)")
ax.set_title("Binned RT by respiratory phase (12 bins)")
plt.savefig("circular.jpg", dpi=300, bbox_inches='tight')
plt.tight_layout()
plt.show()
