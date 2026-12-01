import traci

sumo_path = r"C:\Program Files (x86)\SUMO\bin\sumo.exe"

sumo_cmd = [
    sumo_path,
    "-c",
    "simulation/config/simulation.sumocfg"
]

traci.start(sumo_cmd)

traffic_lights = traci.trafficlight.getIDList()

print("\n----- Incoming Lanes per Intersection -----")

for tls_id in traffic_lights:
    lanes = traci.trafficlight.getControlledLanes(tls_id)

    print("\nIntersection:", tls_id)
    print("Incoming lanes:", lanes)

traci.close()