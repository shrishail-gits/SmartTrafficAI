
import traci
import pandas as pd

sumo_cmd = [
    "sumo",
    "-c", "simulation/config/simulation.sumocfg"
]

directions = {
    "north": ["A1B1_0", "A1B1_1"],
    "south": ["C1B1_0", "C1B1_1"],
    "west": ["B0B1_0", "B0B1_1"],
    "east": ["B2B1_0", "B2B1_1"]
}

data = []

traci.start(sumo_cmd)

print("Collecting directional queues at B1...")

previous_phase = None
phase_start_time = 0

for step in range(600):

    traci.simulationStep()

    current_time = traci.simulation.getTime()

    current_phase = traci.trafficlight.getPhase("B1")

    # Track how long the current phase has been active
    if current_phase != previous_phase:
        phase_start_time = current_time
        previous_phase = current_phase

    phase_duration = current_time - phase_start_time

    # Collect data every 10 seconds
    if current_time % 10 == 0:

        row = {
            "simulation_time": current_time,
            "intersection_id": "B1",
            "current_phase": current_phase,
            "phase_duration": phase_duration
        }

        total_vehicles = set()
        total_stopped = set()

        for direction, lanes in directions.items():

            vehicles = set()
            stopped = set()

            for lane in lanes:

                vehicle_ids = traci.lane.getLastStepVehicleIDs(lane)

                for vehicle_id in vehicle_ids:

                    vehicles.add(vehicle_id)

                    speed = traci.vehicle.getSpeed(vehicle_id)

                    if speed < 0.1:
                        stopped.add(vehicle_id)

            row[f"{direction}_vehicles"] = len(vehicles)
            row[f"{direction}_stopped"] = len(stopped)

            total_vehicles.update(vehicles)
            total_stopped.update(stopped)

        row["total_vehicles"] = len(total_vehicles)
        row["total_stopped"] = len(total_stopped)

        data.append(row)

traci.close()

df = pd.DataFrame(data)

df.to_csv("b1_directional_dataset.csv", index=False)

print("\nCollection completed!")
print("Total records:", len(df))
print("Saved to: b1_directional_dataset.csv")

print("\nFirst 5 records:")
print(df.head())
