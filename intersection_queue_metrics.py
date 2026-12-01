import traci

sumo_path = r"C:\Program Files (x86)\SUMO\bin\sumo.exe"

sumo_cmd = [
    sumo_path,
    "-c",
    "simulation/config/simulation.sumocfg"
]

traci.start(sumo_cmd)

print("Connected to SUMO successfully!")

# Get all traffic light IDs
traffic_lights = traci.trafficlight.getIDList()

# Store incoming lanes for every intersection
intersection_lanes = {}

for tls_id in traffic_lights:
    lanes = traci.trafficlight.getControlledLanes(tls_id)

    # Remove duplicate lane IDs
    unique_lanes = set(lanes)

    intersection_lanes[tls_id] = unique_lanes

# Metrics storage
total_queue = {tls_id: 0 for tls_id in traffic_lights}
max_queue = {tls_id: 0 for tls_id in traffic_lights}

simulation_steps = 0

# Run simulation
while traci.simulation.getTime() < 600:

    traci.simulationStep()
    simulation_steps += 1

    for tls_id in traffic_lights:

        stopped_count = 0

        # Check every incoming lane
        for lane_id in intersection_lanes[tls_id]:

            vehicle_ids = traci.lane.getLastStepVehicleIDs(lane_id)

            for vehicle_id in vehicle_ids:

                speed = traci.vehicle.getSpeed(vehicle_id)

                if speed < 0.1:
                    stopped_count += 1

        # Accumulate queue count
        total_queue[tls_id] += stopped_count

        # Track maximum queue
        if stopped_count > max_queue[tls_id]:
            max_queue[tls_id] = stopped_count

traci.close()

# Display results
print("\n----- Intersection Queue Results -----")

for tls_id in sorted(traffic_lights):

    average_queue = total_queue[tls_id] / simulation_steps

    print("\nIntersection:", tls_id)
    print("Average stopped vehicles:", round(average_queue, 2))
    print("Maximum stopped vehicles:", max_queue[tls_id])