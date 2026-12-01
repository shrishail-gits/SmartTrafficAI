import traci

sumo_path = r"C:\Program Files (x86)\SUMO\bin\sumo.exe"

sumo_cmd = [
    sumo_path,
    "-c",
    "simulation/config/simulation.sumocfg"
]

traci.start(sumo_cmd)

traffic_lights = traci.trafficlight.getIDList()

print("\nTraffic Light IDs:")
print(traffic_lights)

for tls_id in traffic_lights:
    print("\n------------------------------")
    print("Traffic Light:", tls_id)

    logic = traci.trafficlight.getAllProgramLogics(tls_id)

    for program in logic:
        print("Program ID:", program.programID)
        print("Number of phases:", len(program.phases))

        for i, phase in enumerate(program.phases):
            print(f"Phase {i}: {phase.state}")
            print(f"Duration: {phase.duration} seconds")

traci.close()