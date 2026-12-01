
import traci

# ---------------- CONFIGURATION ----------------

CONFIG_FILE = "simulation/config/simulation.sumocfg"

TLS_ID = "B1"

SIMULATION_DURATION = 600  # seconds

MIN_GREEN = 10
MAX_GREEN = 60
YELLOW_TIME = 3

# Group A: Phase 0
GROUP_A_LANES = [
    "B2B1_0",
    "B2B1_1",
    "B0B1_0",
    "B0B1_1"
]

# Group B: Phase 2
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


# ---------------- ADAPTIVE GREEN TIME ----------------

def calculate_green_time(queue_a, queue_b):

    total_queue = queue_a + queue_b

    if total_queue == 0:
        return MIN_GREEN, MIN_GREEN

    green_a = MIN_GREEN + (
        (MAX_GREEN - MIN_GREEN) * queue_a / total_queue
    )

    green_b = MIN_GREEN + (
        (MAX_GREEN - MIN_GREEN) * queue_b / total_queue
    )

    green_a = int(round(green_a))
    green_b = int(round(green_b))

    green_a = max(MIN_GREEN, min(MAX_GREEN, green_a))
    green_b = max(MIN_GREEN, min(MAX_GREEN, green_b))

    return green_a, green_b


# ---------------- RUN PHASE ----------------

def run_phase(phase_id, duration):

    traci.trafficlight.setPhase(TLS_ID, phase_id)
    traci.trafficlight.setPhaseDuration(TLS_ID, duration)

    for _ in range(duration):
        traci.simulationStep()


# ---------------- MAIN CONTROLLER ----------------

def main():

    sumo_cmd = [
        "sumo",
        "-c", CONFIG_FILE
    ]

    traci.start(sumo_cmd)

    print("\n========== B1 ADAPTIVE SIGNAL CONTROLLER ==========")

    current_time = 0

    while current_time < SIMULATION_DURATION:

        # Measure queues before Group A green
        queue_a = get_queue_length(GROUP_A_LANES)
        queue_b = get_queue_length(GROUP_B_LANES)

        green_a, green_b = calculate_green_time(queue_a, queue_b)

        print("\n--------------------------------------")
        print("Simulation time:", traci.simulation.getTime())
        print("Group A queue:", queue_a)
        print("Group B queue:", queue_b)
        print("Group A green:", green_a, "seconds")
        print("Group B green:", green_b, "seconds")

        # Phase 0: Group A green
        print("Phase 0 -> GREEN")
        run_phase(0, green_a)

        # Phase 1: Group A yellow
        print("Phase 1 -> YELLOW")
        run_phase(1, YELLOW_TIME)

        # Phase 2: Group B green
        print("Phase 2 -> GREEN")
        run_phase(2, green_b)

        # Phase 3: Group B yellow
        print("Phase 3 -> YELLOW")
        run_phase(3, YELLOW_TIME)

        current_time = traci.simulation.getTime()

    print("\n========== SIMULATION COMPLETED ==========")
    print("Final simulation time:", traci.simulation.getTime())

    traci.close()


if __name__ == "__main__":
    main()
