import csv

# Overall baseline metrics
summary_data = [
    ["Simulation Duration", 600, "seconds"],
    ["Vehicles Observed", 2400, "vehicles"],
    ["Total Stopped Time", 105301.0, "seconds"],
    ["Average Stopped Time Per Vehicle", 43.88, "seconds"],
    ["Average Stopped Vehicles Network-wide", 175.5, "vehicles"],
    ["Maximum Stopped Vehicles Network-wide", 281, "vehicles"],
    ["Number of Intersections", 9, "intersections"],
    ["Number of Routes", 12, "routes"],
    ["Signal Control", "Fixed-Time", "control method"],
]

# Per-intersection queue metrics
intersection_data = [
    ["A0", 19.08, 36],
    ["A1", 19.67, 34],
    ["A2", 18.38, 34],
    ["B0", 19.75, 33],
    ["B1", 21.27, 33],
    ["B2", 19.30, 33],
    ["C0", 18.44, 34],
    ["C1", 20.98, 35],
    ["C2", 18.63, 33],
]

# Save summary CSV
with open("baseline_summary.csv", "w", newline="") as file:
    writer = csv.writer(file)

    writer.writerow(["Metric", "Value", "Unit"])

    writer.writerows(summary_data)

# Save intersection CSV
with open("intersection_queues.csv", "w", newline="") as file:
    writer = csv.writer(file)

    writer.writerow([
        "Intersection",
        "Average Stopped Vehicles",
        "Maximum Stopped Vehicles"
    ])

    writer.writerows(intersection_data)

print("Baseline CSV files saved successfully!")
print("1. baseline_summary.csv")
print("2. intersection_queues.csv")