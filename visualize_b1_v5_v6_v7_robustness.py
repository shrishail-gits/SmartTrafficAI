import pandas as pd
import matplotlib.pyplot as plt

CSV_FILE = "b1_v5_v6_v7_robustness_average.csv"

data = pd.read_csv(CSV_FILE)

scenarios = ["Low", "Medium", "High"]
controllers = ["Baseline", "V5-Low", "V6", "V7"]

metrics = {
    "Avg_Wait": "Average Waiting Time (seconds)",
    "Completed": "Completed Vehicles",
    "Avg_Travel": "Average Travel Time (seconds)",
    "Total_Wait_All": "Total Waiting Time (seconds)"
}

for metric, title in metrics.items():

    plt.figure(figsize=(10, 6))

    for controller in controllers:

        values = []

        for scenario in scenarios:
            row = data[
                (data["Scenario"] == scenario) &
                (data["Controller"] == controller)
            ]

            values.append(row[metric].values[0])

        plt.plot(
            scenarios,
            values,
            marker="o",
            linewidth=2,
            markersize=7,
            label=controller
        )

    plt.title(title + " - Controller Comparison")
    plt.xlabel("Traffic Scenario")
    plt.ylabel(title)
    plt.legend()
    plt.grid(True)
    plt.tight_layout()

    filename = f"b1_v7_comparison_{metric.lower()}.png"
    plt.savefig(filename, dpi=300)
    plt.show()

    print(f"Saved: {filename}")

print("\nAll V7 comparison graphs generated successfully!")