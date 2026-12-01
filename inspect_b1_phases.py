import traci

sumo_cmd = [
    "sumo",
    "-c", "simulation/config/simulation.sumocfg"
]

traci.start(sumo_cmd)

tls_id = "B1"

print("\n========== B1 SIGNAL SAFETY INSPECTION ==========")

programs = traci.trafficlight.getAllProgramLogics(tls_id)
controlled_links = traci.trafficlight.getControlledLinks(tls_id)

print("\nTraffic Light ID:", tls_id)
print("Total programs:", len(programs))
print("Total signal indices:", len(controlled_links))

# Display signal index to movement mapping
print("\n----- CONTROLLED MOVEMENTS -----")

for signal_index, links in enumerate(controlled_links):
    print(f"\nSignal Index {signal_index}")

    for link in links:
        from_lane = link[0]
        to_lane = link[1]
        via_lane = link[2]

        print(f"  From: {from_lane}")
        print(f"  To:   {to_lane}")
        print(f"  Via:  {via_lane}")

# Inspect all programs and phases
for program in programs:

    print("\n========================================")
    print("Program ID:", program.programID)
    print("Program Type:", program.type)
    print("========================================")

    for phase_index, phase in enumerate(program.phases):

        print(f"\nPhase {phase_index}")
        print("Duration:", phase.duration)
        print("State:", phase.state)

        for signal_index, signal in enumerate(phase.state):

            if signal_index >= len(controlled_links):
                continue

            if signal in ["G", "g", "y", "r"]:
                print(f"\n Signal {signal_index} -> {signal}")

                if signal == "G":
                    print("  STATUS: PRIORITY GREEN")

                elif signal == "g":
                    print("  STATUS: PERMISSIVE GREEN")

                elif signal == "y":
                    print("  STATUS: YELLOW")

                elif signal == "r":
                    print("  STATUS: RED")

                for link in controlled_links[signal_index]:
                    print("  From:", link[0], "-> To:", link[1])

print("\nInspection completed.")

traci.close()