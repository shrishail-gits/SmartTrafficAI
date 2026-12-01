import traci

sumo_path = r"C:\Program Files (x86)\SUMO\bin\sumo.exe"

sumo_cmd = [
    sumo_path,
    "-c",
    "simulation/config/simulation.sumocfg"
]

traci.start(sumo_cmd)

print("Connected to SUMO successfully!")

# Get all 9 traffic lights
traffic_lights = sorted(traci.trafficlight.getIDList())

# Store unique incoming lanes for every intersection
intersection_lanes = {}

for tls_id in traffic_lights:
    lanes = traci.trafficlight.getControlledLanes(tls_id)
    intersection_lanes[tls_id] = set(lanes)

print("Intersections:", traffic_lights)

print("\n----- Live Traffic Monitoring: All Intersections -----")

while traci.simulation.getTime() < 600:

    traci.simulationStep()

    simulation_time = traci.simulation.getTime()

    # Display every 10 seconds
    if simulation_time % 10 == 0:

        print(f"\n========== TIME: {simulation_time:.0f}s ==========")

        for tls_id in traffic_lights:

            vehicles = set()

            # Collect vehicles from incoming lanes
            for lane_id in intersection_lanes[tls_id]:
                lane_vehicles = traci.lane.getLastStepVehicleIDs(lane_id)
                vehicles.update(lane_vehicles)

            vehicle_count = len(vehicles)

            stopped_count = 0

            # Count stopped vehicles
            for vehicle_id in vehicles:
                speed = traci.vehicle.getSpeed(vehicle_id)

                if speed < 0.1:
                    stopped_count += 1

            # Get signal information
            phase = traci.trafficlight.getPhase(tls_id)
            signal_state = traci.trafficlight.getRedYellowGreenState(tls_id)

            print(
                f"{tls_id} | "
                f"Vehicles: {vehicle_count:3} | "
                f"Stopped: {stopped_count:3} | "
                f"Phase: {phase} | "
                f"Signal: {signal_state}"
            )

traci.close()

print("\nAll-intersection monitoring completed!")