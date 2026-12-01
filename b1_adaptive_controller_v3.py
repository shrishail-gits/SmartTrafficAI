
import traci

# ---------------- CONFIGURATION ----------------

CONFIG_FILE = "simulation/config/simulation.sumocfg"
TLS_ID = "B1"

SIMULATION_END = 600

MIN_GREEN = 10
MAX_GREEN = 50
QUEUE_FACTOR = 1.5

YELLOW_TIME = 3

# Phase 0: Group A (B2 and B0 approaches)
GROUP_A_LANES = [
    "B2B1_0",
    "B2B1_1",
    "B0B1_0",
    "B0B1_1"
]

# Phase 2: Group B (C1 and A1 approaches)
GROUP_B_LANES = [
    "C1B1_0",
    "C1B1_1",
    "A1B1_0",
    "A1B1_1"
]


# ---------------- QUEUE MEASUREMENT ----------------

def get_queue_length(lanes):

    total_queue = 0

    for lane in lanes:
        total_queue += traci.lane.getLastStepHaltingNumber(lane)

    return total_queue


# ---------------- GREEN TIME CALCULATION ----------------

def calculate_green_time(queue):

    green = MIN_GREEN + (queue * QUEUE_FACTOR)

    green = round(green)

    green = max(MIN_GREEN, min(MAX_GREEN, green))

    return int(green)


# ---------------- PHASE EXECUTION ----------------

def run_phase(phase_id, duration):

    start_time = traci.simulation.getTime()

    remaining_time = SIMULATION_END - start_time

    actual_duration = min(duration, remaining_time)

    if actual_duration <= 0:
        return

    traci.trafficlight.setPhase(TLS_ID, phase_id)
    traci.trafficlight.setPhaseDuration(TLS_ID, actual_duration)

    target_time = start_time + actual_duration

    while traci.simulation.getTime() < target_time:
        traci.simulationStep()

    end_time = traci.simulation.getTime()

    print(
        f"Phase {phase_id} | "
        f"Start: {start_time:.1f} | "
        f"End: {end_time:.1f} | "
        f"Duration: {end_time - start_time:.1f}s"
    )


# ---------------- MAIN CONTROLLER ----------------

def main():

    sumo_cmd = [
        "sumo",
        "-c", CONFIG_FILE
    ]

    traci.start(sumo_cmd)

    print("\n========== B1 ADAPTIVE CONTROLLER V3 ==========")

    cycle_number = 1

    while traci.simulation.getTime() < SIMULATION_END:

        cycle_start = traci.simulation.getTime()

        # Measure queues at cycle start
        queue_a = get_queue_length(GROUP_A_LANES)
        queue_b_initial = get_queue_length(GROUP_B_LANES)

        green_a = calculate_green_time(queue_a)

        print("\n--------------------------------------")
        print("Cycle:", cycle_number)
        print("Cycle start:", cycle_start)
        print("Group A queue:", queue_a)
        print("Group B initial queue:", queue_b_initial)
        print("Group A adaptive green:", green_a)

        # Phase 0: Group A green
        print("\nPhase 0 -> GREEN")
        run_phase(0, green_a)

        if traci.simulation.getTime() >= SIMULATION_END:
            break

        # Phase 1: Group A yellow
        print("Phase 1 -> YELLOW")
        run_phase(1, YELLOW_TIME)

        if traci.simulation.getTime() >= SIMULATION_END:
            break

        # Measure Group B immediately before its green
        updated_queue_b = get_queue_length(GROUP_B_LANES)

        green_b = calculate_green_time(updated_queue_b)

        print("\nGroup B updated queue:", updated_queue_b)
        print("Group B adaptive green:", green_b)

        # Phase 2: Group B green
        print("\nPhase 2 -> GREEN")
        run_phase(2, green_b)

        if traci.simulation.getTime() >= SIMULATION_END:
            break

        # Phase 3: Group B yellow
        print("Phase 3 -> YELLOW")
        run_phase(3, YELLOW_TIME)

        cycle_number += 1

    print("\n========== SIMULATION COMPLETED ==========")
    print("Final simulation time:", traci.simulation.getTime())

    traci.close()


if __name__ == "__main__":
    main()
