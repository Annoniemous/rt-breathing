import pandas as pd
import numpy as np

df = pd.read_csv("data/master_trials.csv")  # new file name from new workflow

# validity mask for RT analysis
df['valid'] = (~df['rt_outlier_any']) & (df['resp_status'] == 'hit')
assert df['valid'].index.equals(df.index)

grouped = df.groupby('participant_id')

rows = []
for pid, g in grouped:
    g_valid = g[g['valid']]
    
    # counts
    n_presented = len(g)
    n_analyzed = len(g_valid)
    n_missing = n_presented - n_analyzed
    n_outliers = g['rt_outlier_any'].sum()
    
    # hit rate
    hit_rate = n_analyzed / n_presented if n_presented > 0 else np.nan
    
    # RT metrics
    rt = g_valid['RT_seconds']
    rt_mean = rt.mean()
    rt_sd = rt.std()
    rt_median = rt.median()
    rt_iqr = rt.quantile(0.75) - rt.quantile(0.25)
    rt_cv = rt_sd / rt_mean if rt_mean > 0 else np.nan
    rt_iqr_ratio = rt_iqr / rt_median if rt_median > 0 else np.nan
    
    # side-based metrics
    left = g_valid[g_valid['side']=='left']['RT_seconds']
    right = g_valid[g_valid['side']=='right']['RT_seconds']
    rt_mean_left = left.mean()
    rt_mean_right = right.mean()
    delta_side = rt_mean_left - rt_mean_right
    
    # phase split (inhale/exhale now based on wrapped phase)
    inhale = g_valid[g_valid['inhale_exhale']=='inhale']['RT_seconds']
    exhale = g_valid[g_valid['inhale_exhale']=='exhale']['RT_seconds']
    rt_mean_inhale = inhale.mean()
    rt_mean_exhale = exhale.mean()
    delta_rt = rt_mean_inhale - rt_mean_exhale
    
    # proportions (no bpm or cycle duration available)
    prop_inhale = (g_valid['inhale_exhale']=='inhale').mean()
    prop_exhale = (g_valid['inhale_exhale']=='exhale').mean()
    
    # flags (strictly behavioral)
    flag_low_compliance = (n_missing / n_presented) > 0.10
    flag_excessive_outliers = (n_outliers / n_presented) > 0.15
    
    # final exclusion (no respiration implausibility test anymore)
    exclude = flag_low_compliance or flag_excessive_outliers
    
    rows.append({
        'participant_id': pid,
        
        # core counts
        'n_trials_presented': n_presented,
        'n_trials_analyzed': n_analyzed,
        'n_missing_responses': n_missing,
        'hit_rate': hit_rate,
        'n_rt_outlier_any': int(n_outliers),
        'prop_rt_outlier_any': n_outliers / n_presented,
        
        # behavioral
        'rt_mean': rt_mean,
        'rt_sd': rt_sd,
        'rt_median': rt_median,
        'rt_iqr': rt_iqr,
        'rt_iqr_ratio': rt_iqr_ratio,
        'rt_cv': rt_cv,
        
        # phase (inh/exh)
        'rt_mean_inhale': rt_mean_inhale,
        'rt_mean_exhale': rt_mean_exhale,
        'delta_rt_inhale_exhale': delta_rt,
        'prop_inhale_trials': prop_inhale,
        'prop_exhale_trials': prop_exhale,
        
        # side-related
        'rt_mean_left': rt_mean_left,
        'rt_mean_right': rt_mean_right,
        'delta_rt_left_right': delta_side,
        
        # flags
        'flag_low_compliance': flag_low_compliance,
        'flag_excessive_rt_outliers': flag_excessive_outliers,
        'exclude': exclude
    })

participant_master = pd.DataFrame(rows)
participant_master.to_csv("data/master_participants.csv", index=False)
