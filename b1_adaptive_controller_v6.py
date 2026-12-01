import traci

CONFIG = "simulation/config/simulation.sumocfg"

SIMULATION_END = 600
STEP_LENGTH = 1.0

GROUP_A = ["B2B1_0", "B2B1_1", "B0B1_0", "B0B1_1"]
GROUP_B = ["C1B1_0", "C1B1_1", "A1B1_0", "A1B1_1"]

MIN_GREEN = 10
MAX_GREEN = 40
TOTAL_GREEN = 60
YELLOW_TIME = 3


def get_queue(lanes):
    total = 0

    for lane in lanes:
        total += traci.lane.getLastStepHaltingNumber(lane)

    return total


def allocate_green(queue_a, queue_b):

    if queue_a + queue_b == 0:
        return 30, 30

    # Calculate the green allocation proportionally
    extra_green = TOTAL_GREEN - (2 * MIN_GREEN)

    extra_a = round(
        extra_green * queue_a / (queue_a + queue_b)
    )

    green_a = MIN_GREEN + extra_a

    # Enforce the maximum green limit
    green_a = max(MIN_GREEN, min(MAX_GREEN, green_a))

    # Group B gets the remaining green time
    green_b = TOTAL_GREEN - green_a

    # Keep both groups within the maximum limit
    if green_b > MAX_GREEN:
        green_b = MAX_GREEN
        green_a = TOTAL_GREEN - green_b

    if green_b < MIN_GREEN:
        green_b = MIN_GREEN
        green_a = TOTAL_GREEN - green_b

    return green_a, green_b


def run_phase(phase, duration):

    traci.trafficlight.setPhase("B1", phase)

    end_time = min(
        traci.simulation.getTime() + duration,
        SIMULATION_END
    )

    while traci.simulation.getTime() < end_time:
        traci.simulationStep()


def main():

    traci.start([
        "sumo",
        "-c", CONFIG,
        "--step-length", str(STEP_LENGTH)
    ])

    cycle = 0

    print("\n===== B1 CONGESTION-AWARE CONTROLLER V6 =====")

    while traci.simulation.getTime() < SIMULATION_END:

        cycle += 1

        cycle_start = traci.simulation.getTime()

        # Measure queue at the beginning of each cycle
        queue_a = get_queue(GROUP_A)
        queue_b = get_queue(GROUP_B)

        # Adaptive green allocation
        green_a, green_b = allocate_green(queue_a, queue_b)

        print("\n--------------------------------")
        print(f"Cycle: {cycle}")
        print(f"Start time: {cycle_start:.0f}s")
        print(f"Queue A: {queue_a}")
        print(f"Queue B: {queue_b}")
        print(f"Green A: {green_a}s")
        print(f"Green B: {green_b}s")
        print(f"Total green: {green_a + green_b}s")

        # Group A green
        run_phase(0, green_a)

        # Group A yellow
        run_phase(1, YELLOW_TIME)

        if traci.simulation.getTime() >= SIMULATION_END:
            break

        # Group B green
        run_phase(2, green_b)

        # Group B yellow
        run_phase(3, YELLOW_TIME)

        cycle_duration = (
            traci.simulation.getTime() - cycle_start
        )

        print(f"Actual cycle duration: {cycle_duration:.0f}s")

    traci.close()

    print("\n===== V6 SIMULATION COMPLETE =====")


if __name__ == "__main__":
    main()