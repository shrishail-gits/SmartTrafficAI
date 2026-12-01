import pandas as pd
import matplotlib.pyplot as plt

# Load dataset
df = pd.read_csv("traffic_state_dataset.csv")

print("Dataset loaded successfully!")
print("Total records:", len(df))

# Average and maximum congestion per intersection
summary = df.groupby("intersection_id").agg(
    avg_vehicles=("vehicle_count", "mean"),
    avg_stopped=("stopped_vehicle_count", "mean"),
    max_stopped=("stopped_vehicle_count", "max"),
    max_vehicles=("vehicle_count", "max")
)

# Sort by average stopped vehicles (highest first)
summary = summary.sort_values("avg_stopped", ascending=False)

print("\n----- Intersection Congestion Analysis -----")
print(summary.round(2))

# Busiest intersection
busiest = summary.index[0]

print("\nMost congested intersection:", busiest)
print("Average stopped vehicles:", round(summary.iloc[0]["avg_stopped"], 2))

# Save summary to CSV
summary.to_csv("traffic_analysis_summary.csv")

print("\nSummary saved as traffic_analysis_summary.csv")

# Congestion over simulation time
time_summary = df.groupby("simulation_time")["stopped_vehicle_count"].mean()

plt.figure(figsize=(10, 5))
plt.plot(time_summary.index, time_summary.values, marker="o")

plt.title("Average Stopped Vehicles Across All Intersections")
plt.xlabel("Simulation Time (seconds)")
plt.ylabel("Average Stopped Vehicles per Intersection")
plt.grid(True)

plt.tight_layout()
plt.savefig("traffic_congestion_plot.png")

plt.show()

print("Traffic congestion plot saved as traffic_congestion_plot.png")