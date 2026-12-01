import pandas as pd
import matplotlib.pyplot as plt
import os

# Load High Traffic results
df = pd.read_csv("b1_v3_v4_high_multirun_results.csv")
df.columns = df.columns.str.strip()

# Remove summary rows if present
df = df[pd.to_numeric(df["Seed"], errors="coerce").notna()].copy()

metrics = ["Avg_Wait", "Total_Wait_All", "Completed", "Avg_Travel"]

for metric in metrics:
    df[metric] = pd.to_numeric(df[metric], errors="coerce")

# Calculate average results across 5 seeds
avg = df.groupby("Controller")[metrics].mean()

controllers = ["Baseline", "V3", "V4"]

os.makedirs("final_results", exist_ok=True)

graphs = {
    "Avg_Wait": (
        "High Traffic - Average Waiting Time (seconds)",
        "b1_v3_v4_high_avg_wait.png"
    ),
    "Total_Wait_All": (
        "High Traffic - Total Waiting Time (seconds)",
        "b1_v3_v4_high_total_wait.png"
    ),
    "Completed": (
        "High Traffic - Completed Vehicles",
        "b1_v3_v4_high_completed.png"
    ),
    "Avg_Travel": (
        "High Traffic - Average Travel Time (seconds)",
        "b1_v3_v4_high_avg_travel.png"
    )
}

# Generate graphs
for metric, (title, filename) in graphs.items():

    values = avg.loc[controllers, metric].values

    plt.figure(figsize=(9, 6))

    bars = plt.bar(controllers, values)

    plt.title(title)
    plt.ylabel(title)
    plt.xlabel("Controller")
    plt.grid(axis="y", linestyle="--", alpha=0.4)

    for bar, value in zip(bars, values):
        plt.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height(),
            f"{value:.2f}",
            ha="center",
            va="bottom"
        )

    plt.tight_layout()

    path = os.path.join("final_results", filename)
    plt.savefig(path, dpi=300)
    plt.close()

    print("Saved:", path)

print("\nAll High-traffic graphs generated successfully!")