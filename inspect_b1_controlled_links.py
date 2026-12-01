
import traci

sumo_cmd = [
    "sumo",
    "-c", "simulation/config/simulation.sumocfg"
]

traci.start(sumo_cmd)

tls_id = "B1"

programs = traci.trafficlight.getAllProgramLogics(tls_id)
controlled_links = traci.trafficlight.getControlledLinks(tls_id)

logic = programs[0]

print(f"\n===== Controlled Links at {tls_id} =====")
print("Total signal indices:", len(controlled_links))

for phase_index in [0, 2]:

    phase = logic.phases[phase_index]
    state = phase.state

    print(f"\n========== PHASE {phase_index} ==========")
    print("Signal state:", state)

    for signal_index, link_group in enumerate(controlled_links):

        signal = state[signal_index]

        if signal in "Gg":

            print(f"\nSignal index {signal_index} | Green: {signal}")

            for link in link_group:

                from_lane, to_lane, via_lane = link

                print(f"  {from_lane} -> {to_lane}")
                print(f"  Via: {via_lane}")

traci.close()
