
import pandas as pd

df = pd.read_csv("b1_directional_dataset.csv")

directions = ["north", "south", "east", "west"]

print("Dataset loaded successfully!")
print("Total records:", len(df))

print("\n----- Directional Congestion Analysis -----")

for direction in directions:

    avg_stopped = df[f"{direction}_stopped"].mean()
    max_stopped = df[f"{direction}_stopped"].max()
    avg_vehicles = df[f"{direction}_vehicles"].mean()

    print(f"\n{direction.upper()}")
    print("Average vehicles:", round(avg_vehicles, 2))
    print("Average stopped:", round(avg_stopped, 2))
    print("Maximum stopped:", int(max_stopped))

print("\n----- Signal Phase Distribution -----")
print(df["current_phase"].value_counts().sort_index())

print("\n----- Dataset Validation -----")

stopped_sum = (
    df["north_stopped"]
    + df["south_stopped"]
    + df["east_stopped"]
    + df["west_stopped"]
)

vehicles_sum = (
    df["north_vehicles"]
    + df["south_vehicles"]
    + df["east_vehicles"]
    + df["west_vehicles"]
)

print("Stopped vehicle totals match:",
      (stopped_sum == df["total_stopped"]).all())

print("Vehicle totals match:",
      (vehicles_sum == df["total_vehicles"]).all())

print("Missing values:", df.isnull().sum().sum())

print("\nAnalysis completed!")
