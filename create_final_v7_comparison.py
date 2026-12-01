import pandas as pd

data = [
    # Low traffic
    ["Low", "Avg_Wait", 44.83, 42.44],
    ["Low", "Total_Wait_All", 47685.20, 45327.20],
    ["Low", "Completed_Wait", 41077.80, 38839.20],
    ["Low", "Avg_Travel", 135.81, 135.15],
    ["Low", "Completed", 916.40, 915.20],

    # Medium traffic
    ["Medium", "Avg_Wait", 49.44, 44.56],
    ["Medium", "Total_Wait_All", 105340.80, 96280.80],
    ["Medium", "Completed_Wait", 89798.00, 81044.20],
    ["Medium", "Avg_Travel", 144.43, 142.70],
    ["Medium", "Completed", 1816.20, 1818.80],

    # High traffic
    ["High", "Avg_Wait", 70.27, 65.38],
    ["High", "Total_Wait_All", 222125.80, 213210.80],
    ["High", "Completed_Wait", 169976.60, 155203.40],
    ["High", "Avg_Travel", 176.06, 174.14],
    ["High", "Completed", 2419.00, 2373.80],
]

df = pd.DataFrame(
    data,
    columns=["Scenario", "Metric", "Baseline", "V7"]
)

# Calculate percentage change
# Positive reduction means improvement for time/wait metrics
df["Change_Percent"] = (
    (df["Baseline"] - df["V7"]) / df["Baseline"] * 100
).round(2)

# Completed vehicles is better when the value increases
mask = df["Metric"] == "Completed"

df.loc[mask, "Change_Percent"] = (
    (df.loc[mask, "V7"] - df.loc[mask, "Baseline"])
    / df.loc[mask, "Baseline"] * 100
).round(2)

df.to_csv("final_results/final_v7_comparison.csv", index=False)

print("Final comparison CSV saved successfully!")
print(df.to_string(index=False))