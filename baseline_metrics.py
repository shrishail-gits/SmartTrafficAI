
import traci

sumo_path = r"C:\Program Files (x86)\SUMO\bin\sumo.exe"

sumo_cmd = [
    sumo_path,
    "-c",
    "simulation/config/simulation.sumocfg"
]

traci.start(sumo_cmd)

print("Connected to SUMO successfully!")

total_waiting_time = 0
vehicle_ids_seen = set()

total_stopped_vehicles = 0
max_stopped_vehicles = 0
simulation_steps = 0

while traci.simulation.getTime() < 600:
    traci.simulationStep()

    simulation_steps += 1

    vehicle_ids = traci.vehicle.getIDList()

    stopped_count = 0

    for vehicle_id in vehicle_ids:
        vehicle_ids_seen.add(vehicle_id)

        speed = traci.vehicle.getSpeed(vehicle_id)

        if speed < 0.1:
            total_waiting_time += traci.simulation.getDeltaT()
            stopped_count += 1

    total_stopped_vehicles += stopped_count

    if stopped_count > max_stopped_vehicles:
        max_stopped_vehicles = stopped_count

traci.close()

vehicle_count = len(vehicle_ids_seen)

if vehicle_count > 0:
    average_waiting_time = total_waiting_time / vehicle_count
else:
    average_waiting_time = 0

if simulation_steps > 0:
    average_stopped_vehicles = total_stopped_vehicles / simulation_steps
else:
    average_stopped_vehicles = 0

print("\n----- Baseline Results -----")
print("Vehicles observed:", vehicle_count)
print("Total waiting time:", round(total_waiting_time, 2), "seconds")
print("Average stopped-time per vehicle:", round(average_waiting_time, 2), "seconds")
print("Average stopped vehicles in network:", round(average_stopped_vehicles, 2))
print("Maximum stopped vehicles in network:", max_stopped_vehicles)
