
import traci

# ---------------- CONFIGURATION ----------------

CONFIG_FILE = "simulation/config/simulation.sumocfg"
TLS_ID = "B1"

SIMULATION_END = 600

TOTAL_GREEN_BUDGET = 60
MIN_GREEN = 10
MAX_GREEN = 50
YELLOW_TIME = 3

# Phase 0: Group A
GROUP_A_LANES = [
    "B2B1_0",
    "B2B1_1",
    "B0B1_0",
    "B0B1_1"
]

# Phase 2: Group B
GROUP_B_LANES = [
    "C1B1_0",
    "C1B1_1",
    "A1B1_0",
    "A1B1_1"
]


# ---------------- QUEUE MEASUREMENT ----------------

def get_queue_length(lanes):
    total = 0

    for lane in lanes:
        total += traci.lane.getLastStepHaltingNumber(lane)

    return total


# ---------------- GREEN ALLOCATION ----------------

def calculate_green_split(queue_a, queue_b):

    if queue_a + queue_b == 0:
        return 30, 30

    # Give both groups a minimum of 10 seconds.
    remaining_green = TOTAL_GREEN_BUDGET - (2 * MIN_GREEN)

    total_queue = queue_a + queue_b

    extra_a = remaining_green * queue_a / total_queue
    extra_b = remaining_green * queue_b / total_queue

    green_a = MIN_GREEN + round(extra_a)
    green_b = MIN_GREEN + round(extra_b)

    # Correct rounding so total green is exactly 60 seconds.
    green_b = TOTAL_GREEN_BUDGET - green_a

    green_a = max(MIN_GREEN, min(MAX_GREEN, green_a))
    green_b = max(MIN_GREEN, min(MAX_GREEN, green_b))

    return green_a, green_b


# ---------------- SAFE PHASE EXECUTION ----------------

def run_phase(phase_id, duration):

    start_time = traci.simulation.getTime()

    remaining = SIMULATION_END - start_time
    actual_duration = min(duration, remaining)

    if actual_duration <= 0:
        return

    traci.trafficlight.setPhase(TLS_ID, phase_id)
    traci.trafficlight.setPhaseDuration(TLS_ID, actual_duration)

    target_time = start_time + actual_duration

    while traci.simulation.getTime() < target_time:
        traci.simulationStep()

    print(
        f"Phase {phase_id} completed | "
        f"Start: {start_time:.1f} | "
        f"End: {traci.simulation.getTime():.1f} | "
        f"Duration: {traci.simulation.getTime() - start_time:.1f}s"
    )


# ---------------- MAIN CONTROLLER ----------------

def main():

    sumo_cmd = [
        "sumo",
        "-c", CONFIG_FILE
    ]

    traci.start(sumo_cmd)

    print("\n========== B1 ADAPTIVE CONTROLLER V2 ==========")

    while traci.simulation.getTime() < SIMULATION_END:

        cycle_start = traci.simulation.getTime()

        # Measure both groups at cycle start
        queue_a = get_queue_length(GROUP_A_LANES)
        queue_b = get_queue_length(GROUP_B_LANES)

        green_a, green_b = calculate_green_split(
            queue_a, queue_b
        )

        print("\n--------------------------------------")
        print("Cycle start:", cycle_start)
        print("Group A initial queue:", queue_a)
        print("Group B initial queue:", queue_b)
        print("Allocated Group A green:", green_a)
        print("Allocated Group B green:", green_b)
        print("Total allocated green:", green_a + green_b)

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

        # Re-measure Group B after Group A's green and yellow
        updated_queue_b = get_queue_length(GROUP_B_LANES)

        print("Group B updated queue before green:", updated_queue_b)

        # Phase 2: Group B green
        print("Phase 2 -> GREEN")
        run_phase(2, green_b)

        if traci.simulation.getTime() >= SIMULATION_END:
            break

        # Phase 3: Group B yellow
        print("Phase 3 -> YELLOW")
        run_phase(3, YELLOW_TIME)

    print("\n========== SIMULATION COMPLETED ==========")
    print("Final simulation time:", traci.simulation.getTime())

    traci.close()


if __name__ == "__main__":
    main()
