import traci

# ==============================
# V7 DEMAND-ADAPTIVE CONTROLLER
# ==============================

CONFIG = "simulation/config/simulation.sumocfg"

SIMULATION_END = 600
STEP_LENGTH = 1.0

TLS_ID = "B1"

GROUP_A = [
    "B2B1_0",
    "B2B1_1",
    "B0B1_0",
    "B0B1_1"
]

GROUP_B = [
    "C1B1_0",
    "C1B1_1",
    "A1B1_0",
    "A1B1_1"
]

MIN_GREEN = 10
MAX_GREEN = 50
YELLOW_TIME = 3

# Congestion thresholds
LOW_THRESHOLD = 15
MEDIUM_THRESHOLD = 30

# Green budgets
LOW_GREEN_BUDGET = 40
MEDIUM_GREEN_BUDGET = 60
HIGH_GREEN_BUDGET = 80


# ==============================
# QUEUE MEASUREMENT
# ==============================

def get_queue(lanes):
    total = 0

    for lane in lanes:
        total += traci.lane.getLastStepHaltingNumber(lane)

    return total


# ==============================
# SELECT GREEN BUDGET
# ==============================

def get_green_budget(total_queue):

    if total_queue <= LOW_THRESHOLD:
        return LOW_GREEN_BUDGET

    elif total_queue <= MEDIUM_THRESHOLD:
        return MEDIUM_GREEN_BUDGET

    else:
        return HIGH_GREEN_BUDGET


# ==============================
# GREEN ALLOCATION
# ==============================

def allocate_green(total_green, queue_a, queue_b):

    green_a = MIN_GREEN
    green_b = MIN_GREEN

    remaining = total_green - (2 * MIN_GREEN)

    # Case 1: Both queues are empty
    if queue_a == 0 and queue_b == 0:

        while remaining > 0:

            if green_a < MAX_GREEN:
                green_a += 1
                remaining -= 1

            if remaining > 0 and green_b < MAX_GREEN:
                green_b += 1
                remaining -= 1

        return green_a, green_b

    # Case 2: Only Group A has traffic
    if queue_a > 0 and queue_b == 0:

        while remaining > 0:

            if green_a < MAX_GREEN:
                green_a += 1
            else:
                green_b += 1

            remaining -= 1

        return green_a, green_b

    # Case 3: Only Group B has traffic
    if queue_b > 0 and queue_a == 0:

        while remaining > 0:

            if green_b < MAX_GREEN:
                green_b += 1
            else:
                green_a += 1

            remaining -= 1

        return green_a, green_b

    # Case 4: Both groups have traffic
    extra_a = 0
    extra_b = 0

    while remaining > 0:

        ratio_a = extra_a / queue_a
        ratio_b = extra_b / queue_b

        can_a = green_a < MAX_GREEN
        can_b = green_b < MAX_GREEN

        if can_a and (not can_b or ratio_a <= ratio_b):
            green_a += 1
            extra_a += 1

        elif can_b:
            green_b += 1
            extra_b += 1

        remaining -= 1

    return green_a, green_b

# ==============================
# RUN TRAFFIC SIGNAL PHASE
# ==============================

def run_phase(phase, duration):

    traci.trafficlight.setPhase(TLS_ID, phase)

    start_time = traci.simulation.getTime()
    end_time = min(start_time + duration, SIMULATION_END)

    while traci.simulation.getTime() < end_time:
        traci.simulationStep()


# ==============================
# MAIN SIMULATION
# ==============================

TLS_ID = "B1"

print("\n===== V7 DEMAND-ADAPTIVE CONTROLLER =====")

traci.start(["sumo", "-c", CONFIG])

cycle = 1

while traci.simulation.getTime() < SIMULATION_END:

    print("\n----------------------------------")
    print("Cycle:", cycle)

    # Measure queues at the beginning of the cycle
    queue_a = get_queue(GROUP_A)
    queue_b = get_queue(GROUP_B)

    total_queue = queue_a + queue_b

    print("Queue A:", queue_a)
    print("Queue B:", queue_b)
    print("Total queue:", total_queue)

    # Determine congestion level and total green budget
    total_green = get_green_budget(total_queue)

    if total_queue <= LOW_THRESHOLD:
        congestion = "LOW"

    elif total_queue <= MEDIUM_THRESHOLD:
        congestion = "MODERATE"

    else:
        congestion = "HIGH"

    # Allocate green time
    green_a, green_b = allocate_green(
        total_green,
        queue_a,
        queue_b
    )

    print("Congestion:", congestion)
    print("Total green budget:", total_green)
    print("Green A:", green_a)
    print("Green B:", green_b)
    print("Yellow time:", YELLOW_TIME)
    print("Cycle duration:", green_a + green_b + 2 * YELLOW_TIME)

    # Group A Green
    run_phase(0, green_a)

    # Group A Yellow
    run_phase(1, YELLOW_TIME)

    # Group B Green
    run_phase(2, green_b)

    # Group B Yellow
    run_phase(3, YELLOW_TIME)

    cycle += 1

traci.close()

print("\nV7 simulation completed!")