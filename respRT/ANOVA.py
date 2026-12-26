import pandas as pd
from statsmodels.stats.anova import AnovaRM

df = pd.read_csv('./data/anova_input_minP022.csv')

aov = AnovaRM(
    data=df,
    depvar="Average of RT",
    subject="p_id",
    within=["side", "inhale_exhale_mid"]
)

res = aov.fit()
print(res)
