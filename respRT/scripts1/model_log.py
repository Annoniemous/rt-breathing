df['logRT'] = np.log(df['RT_seconds'])

model = smf.mixedlm(
    "logRT ~ sin_phase + cos_phase",
    df,
    groups=df["participant_id"]
)
result = model.fit()
print(result.summary())
