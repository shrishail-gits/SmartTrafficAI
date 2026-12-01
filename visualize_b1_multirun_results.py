
import csv
import matplotlib.pyplot as plt

CSV_FILE = "b1_multirun_results.csv"

controllers = ["Baseline", "V2", "V3"]
data = {controller: [] for controller in controllers}

# Read CSV
with open(CSV_FILE, "r") as file:
    reader = csv.DictReader(file)

    for row in reader:
        if row["Controller"] not in controllers:
            continue

        if row["Seed"] == "Average":
            continue

        data[row["Controller"]].append(row)

# Metric names: internal key -> actual CSV column
metrics = {
    "total_wait_all": ("Total_Wait_All", "Total Waiting Time (vehicle-seconds)"),
    "avg_wait": ("Avg_Wait", "Average Waiting per Completed Vehicle (seconds)"),
    "avg_travel": ("Avg_Travel", "Average Travel Time (seconds)"),
    "completed": ("Completed", "Vehicles Completed")
}

averages = {}

# Calculate average of 5 runs
for controller in controllers:
    averages[controller] = {}

    for metric, (csv_column, label) in metrics.items():
        values = [float(row[csv_column]) for row in data[controller]]
        averages[controller][metric] = sum(values) / len(values)

# Print results
print("\n===== CONTROLLER AVERAGES =====")

for controller in controllers:
    print(f"\n{controller}")

    for metric, (csv_column, label) in metrics.items():
        print(f"{label}: {averages[controller][metric]:.2f}")

# Plot graphs
fig, axes = plt.subplots(2, 2, figsize=(14, 9))

plot_metrics = [
    ("total_wait_all", "Total Waiting Time"),
    ("avg_wait", "Average Waiting per Vehicle"),
    ("avg_travel", "Average Travel Time"),
    ("completed", "Vehicles Completed")
]

for ax, (metric, title) in zip(axes.flatten(), plot_metrics):
    values = [averages[c][metric] for c in controllers]

    bars = ax.bar(controllers, values)
    ax.set_title(title)
    ax.set_ylabel(metrics[metric][1])
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    for bar in bars:
        height = bar.get_height()
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            height,
            f"{height:.2f}",
            ha="center",
            va="bottom"
        )

plt.suptitle("B1 Traffic Controller Performance - 5 Run Average", fontsize=16)
plt.tight_layout()

plt.savefig("b1_controller_comparison.png", dpi=300)
plt.show()

print("\nGraph saved as b1_controller_comparison.png")
print("Visualization complete!")
