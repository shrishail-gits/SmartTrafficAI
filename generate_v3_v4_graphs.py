import pandas as pd
import matplotlib.pyplot as plt
import os

# Read CSV
df = pd.read_csv("b1_v3_v4_multirun_results.csv")

# Clean column names
df.columns = df.columns.str.strip()

# Keep only actual seed rows (1 to 5)
df = df[pd.to_numeric(df["Seed"], errors="coerce").notna()].copy()

# Convert metric columns to numeric
metrics = [
    "Avg_Wait",
    "Total_Wait_All",
    "Completed",
    "Avg_Travel"
]

for metric in metrics:
    df[metric] = pd.to_numeric(df[metric], errors="coerce")

# Calculate averages for each controller
avg = df.groupby("Controller")[metrics].mean()

controllers = ["Baseline", "V3", "V4"]

# Create output folder
os.makedirs("final_results", exist_ok=True)

graphs = {
    "Avg_Wait": ("Average Waiting Time (seconds)", "b1_v3_v4_avg_wait.png"),
    "Total_Wait_All": ("Total Waiting Time (seconds)", "b1_v3_v4_total_wait.png"),
    "Completed": ("Completed Vehicles", "b1_v3_v4_completed.png"),
    "Avg_Travel": ("Average Travel Time (seconds)", "b1_v3_v4_avg_travel.png")
}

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

    filepath = os.path.join("final_results", filename)
    plt.savefig(filepath, dpi=300)
    plt.close()

    print("Saved:", filepath)

print("\nAll 4 graphs generated successfully!")