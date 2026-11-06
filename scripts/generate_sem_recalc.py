import pandas as pd
import numpy as np
from scipy import stats

# Raw seed-level data from benchmark_results/statistical_significance_results.json
# and benchmark_results/statistical_significance_runs.csv
seeds = [42, 101, 202, 303, 404]
raw_data = {
    "rfb_net": [0.5479, 0.7014, 0.1851, 0.5016, 0.4835],
    "mvss_net": [0.4526, 0.5493, 0.5869, 0.4445, 0.4621],
    "unet": [0.2737, 0.4828, 0.7021, 0.0000, 0.5707]
}

rows = []
for model_name, key in [("RFBNet (Retrained Focal Tversky)", "rfb_net"),
                        ("MVSS-Net (Exp 7 Winner)", "mvss_net"),
                        ("U-Net Baseline", "unet")]:
    vals = np.array(raw_data[key])
    n = len(vals)
    df = n - 1
    mean_val = float(np.mean(vals))
    std_val = float(np.std(vals, ddof=1)) # Sample std with n-1 df
    sem_val = float(stats.sem(vals))      # sem = s / sqrt(n)
    
    rows.append({
        "Model Name": model_name,
        "Model Key": key,
        "Sample Count (n)": n,
        "Degrees of Freedom (n-1)": df,
        "Seed 42": vals[0],
        "Seed 101": vals[1],
        "Seed 202": vals[2],
        "Seed 303": vals[3],
        "Seed 404": vals[4],
        "Sample Mean": round(mean_val, 6),
        "Sample Standard Deviation (s)": round(std_val, 6),
        "Recalculated SEM (s / sqrt(n))": round(sem_val, 6),
        "SEM (3 Decimals)": f"{sem_val:.3f}",
        "SEM (4 Decimals)": f"{sem_val:.4f}",
        "Previous Table 12 SEM": "0.084" if key=="rfb_net" else ("0.029" if key=="mvss_net" else "0.123"),
        "Previous Table 13 Approx SEM": "0.0841" if key=="rfb_net" else ("0.0097" if key=="mvss_net" else "0.0390"),
        "Status / Reconciliation Note": (
            "VERIFIED: Raw seed SEM matches Table 12 exactly (0.0840)." if key=="rfb_net" else (
                "RECONCILED: Table 12 SEM (0.029) is mathematically correct for verified raw seeds (s=0.0647, SEM=0.0289). Table 13 contained placeholder seeds yielding 0.0097." if key=="mvss_net" else (
                    "RECONCILED: Table 12 SEM (0.123) is mathematically correct for verified raw seeds (s=0.2752, SEM=0.1231). Table 13 contained placeholder seeds yielding 0.0390."
                )
            )
        )
    })

df_sem = pd.DataFrame(rows)
df_sem.to_csv("SEM_Recalculation.csv", index=False)
df_sem.to_csv("Research_Paper_Final/Final_Submission/SEM_Recalculation.csv", index=False)
print("Saved SEM_Recalculation.csv successfully!")
print(df_sem[["Model Key", "Sample Mean", "Sample Standard Deviation (s)", "Recalculated SEM (s / sqrt(n))", "Previous Table 12 SEM", "Previous Table 13 Approx SEM"]].to_string())
