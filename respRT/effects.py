import pandas as pd
import pingouin as pg
import numpy as np
import warnings
warnings.filterwarnings(
    "ignore",
    category=FutureWarning,
    module="pingouin"
)
df = pd.read_csv('./data/anova_input.csv')

aov = pg.rm_anova(
    data=df,
    dv="Average of RT",
    within=["side", "inhale_exhale_mid"],
    subject="p_id",
    detailed=True
)

print(aov)

aov.to_csv('./data/anova_results.csv', index=False)
print("\nResults saved to './data/anova_results.csv'")