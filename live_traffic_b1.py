import traci

sumo_path = r"C:\Program Files (x86)\SUMO\bin\sumo.exe"

sumo_cmd = [
    sumo_path,
    "-c",
    "simulation/config/simulation.sumocfg"
]

traci.start(sumo_cmd)

print("Connected to SUMO successfully!")

# Select intersection B1
tls_id = "B1"

# Get incoming lanes of B1 and remove duplicates
incoming_lanes = set(
    traci.trafficlight.getControlledLanes(tls_id)
)

print("Incoming lanes of B1:", incoming_lanes)

print("\n----- Live Traffic Data: B1 -----")

while traci.simulation.getTime() < 600:

    traci.simulationStep()

    simulation_time = traci.simulation.getTime()

    # Print data every 10 simulation seconds
    if simulation_time % 10 == 0:

        # Collect unique vehicles on incoming lanes
        vehicles = set()

        for lane_id in incoming_lanes:
            lane_vehicles = traci.lane.getLastStepVehicleIDs(lane_id)
            vehicles.update(lane_vehicles)

        # Total approaching vehicles
        vehicle_count = len(vehicles)

        # Count stopped vehicles
        stopped_count = 0

        for vehicle_id in vehicles:
            speed = traci.vehicle.getSpeed(vehicle_id)

            if speed < 0.1:
                stopped_count += 1

        # Traffic light information
        phase = traci.trafficlight.getPhase(tls_id)
        signal_state = traci.trafficlight.getRedYellowGreenState(tls_id)

        # Print observation
        print(
            f"Time: {simulation_time:>3.0f}s | "
            f"Vehicles: {vehicle_count:>3} | "
            f"Stopped: {stopped_count:>3} | "
            f"Phase: {phase} | "
            f"Signal: {signal_state}"
        )

traci.close()

print("\nB1 traffic data collection completed!")