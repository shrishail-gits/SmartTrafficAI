import traci

sumo_cmd = [
    "sumo",
    "-c", "simulation/config/simulation.sumocfg"
]

traci.start(sumo_cmd)

junction = "B1"

incoming_lanes = set(traci.trafficlight.getControlledLanes(junction))

print(f"\nIncoming lanes at {junction}:\n")

for lane in sorted(incoming_lanes):
    vehicles = traci.lane.getLastStepVehicleIDs(lane)
    print(f"Lane: {lane} | Vehicles currently: {len(vehicles)}")

traci.close()