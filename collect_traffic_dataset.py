import traci
import csv

sumo_path = r"C:\Program Files (x86)\SUMO\bin\sumo.exe"

sumo_cmd = [
    sumo_path,
    "-c",
    "simulation/config/simulation.sumocfg"
]

traci.start(sumo_cmd)

print("Connected to SUMO successfully!")

# Get all intersections
traffic_lights = sorted(traci.trafficlight.getIDList())

# Get unique incoming lanes for each intersection
intersection_lanes = {}

for tls_id in traffic_lights:
    lanes = traci.trafficlight.getControlledLanes(tls_id)
    intersection_lanes[tls_id] = set(lanes)

# Dataset storage
dataset = []

print("\nCollecting traffic data...")

while traci.simulation.getTime() < 600:

    traci.simulationStep()

    simulation_time = traci.simulation.getTime()

    # Collect data every 10 seconds
    if simulation_time % 10 == 0:

        for tls_id in traffic_lights:

            vehicles = set()

            for lane_id in intersection_lanes[tls_id]:
                lane_vehicles = traci.lane.getLastStepVehicleIDs(lane_id)
                vehicles.update(lane_vehicles)

            vehicle_count = len(vehicles)

            stopped_count = 0

            for vehicle_id in vehicles:
                if traci.vehicle.getSpeed(vehicle_id) < 0.1:
                    stopped_count += 1

            phase = traci.trafficlight.getPhase(tls_id)
            signal_state = traci.trafficlight.getRedYellowGreenState(tls_id)

            # Store observation
            dataset.append([
                simulation_time,
                tls_id,
                vehicle_count,
                stopped_count,
                phase,
                signal_state
            ])

traci.close()

# Save dataset to CSV
filename = "traffic_state_dataset.csv"

with open(filename, "w", newline="") as file:
    writer = csv.writer(file)

    writer.writerow([
        "simulation_time",
        "intersection_id",
        "vehicle_count",
        "stopped_vehicle_count",
        "traffic_light_phase",
        "signal_state"
    ])

    writer.writerows(dataset)

print("\nTraffic data collection completed!")
print("Total records:", len(dataset))
print("CSV saved as:", filename)