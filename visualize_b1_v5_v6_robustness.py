
import pandas as pd
import matplotlib.pyplot as plt

# Load the 3-controller robustness results
data = pd.read_csv("b1_v5_v6_robustness_average.csv")

scenarios = ["Low", "Medium", "High"]
controllers = ["Baseline", "V5-Low", "V6"]

metrics = {
    "Avg_Wait": "Average Waiting Time (seconds)",
    "Completed": "Completed Vehicles",
    "Avg_Travel": "Average Travel Time (seconds)"
}

for metric, title in metrics.items():

    pivot = data.pivot(
        index="Scenario",
        columns="Controller",
        values=metric
    )

    pivot = pivot.reindex(scenarios)
    pivot = pivot[controllers]

    ax = pivot.plot(
        kind="bar",
        figsize=(10, 5),
        width=0.75
    )

    ax.set_title(title + " - Baseline vs V5-Low vs V6")
    ax.set_xlabel("Traffic Demand")
    ax.set_ylabel(title)
    ax.legend(title="Controller")
    ax.grid(axis="y", linestyle="--", alpha=0.5)

    plt.xticks(rotation=0)
    plt.tight_layout()

    filename = f"b1_v5_v6_{metric.lower()}.png"
    plt.savefig(filename, dpi=300)

    print(f"Saved: {filename}")

    plt.show()

print("\nAll V5-Low vs V6 comparison graphs generated!")
