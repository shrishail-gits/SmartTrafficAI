
import traci
import os

# ==============================
# CONFIGURATION
# ==============================

CONFIG = os.path.join("simulation", "config", "simulation.sumocfg")
SIMULATION_END = 600

TLS_ID = "B1"

MIN_GREEN = 10
MAX_GREEN = 50
TOTAL_GREEN_BUDGET = 60
YELLOW_TIME = 3

GROUP_A_LANES = [
    "B2B1_0", "B2B1_1",
    "B0B1_0", "B0B1_1"
]

GROUP_B_LANES = [
    "C1B1_0", "C1B1_1",
    "A1B1_0", "A1B1_1"
]


# ==============================
# QUEUE MEASUREMENT
# ==============================

def get_group_queue(lanes):
    total = 0

    for lane in lanes:
        total += traci.lane.getLastStepHaltingNumber(lane)

    return total


def get_queues():
    queue_a = get_group_queue(GROUP_A_LANES)
    queue_b = get_group_queue(GROUP_B_LANES)

    return queue_a, queue_b


# ==============================
# V2 GREEN ALLOCATION
# ==============================

def calculate_v2_green(queue_a, queue_b):

    if queue_a == 0 and queue_b == 0:
        return 30, 30

    total_queue = queue_a + queue_b

    green_a = MIN_GREEN + round(
        (TOTAL_GREEN_BUDGET - 2 * MIN_GREEN)
        * queue_a / total_queue
    )

    green_a = max(MIN_GREEN, min(MAX_GREEN, green_a))

    green_b = TOTAL_GREEN_BUDGET - green_a

    green_b = max(MIN_GREEN, min(MAX_GREEN, green_b))

    green_a = TOTAL_GREEN_BUDGET - green_b

    return green_a, green_b


# ==============================
# V3 GREEN ALLOCATION
# ==============================

def calculate_v3_green(queue):

    green = MIN_GREEN + round(1.5 * queue)

    return max(MIN_GREEN, min(MAX_GREEN, green))


# ==============================
# METRIC TRACKING
# ==============================

def create_metrics():

    return {
        "stopped_vehicle_seconds": 0,
        "completed_vehicles": 0,
        "total_travel_time": 0,
        "departed_times": {}
    }


def collect_metrics(metrics):

    current_time = traci.simulation.getTime()

    # Track newly departed vehicles
    for vehicle_id in traci.simulation.getDepartedIDList():
        metrics["departed_times"][vehicle_id] = current_time

    # Count stopped vehicles every simulation step
    for vehicle_id in traci.vehicle.getIDList():

        speed = traci.vehicle.getSpeed(vehicle_id)

        if speed < 0.1:
            metrics["stopped_vehicle_seconds"] += 1

    # Track completed vehicles
    for vehicle_id in traci.simulation.getArrivedIDList():

        if vehicle_id in metrics["departed_times"]:

            start_time = metrics["departed_times"].pop(vehicle_id)

            travel_time = current_time - start_time

            metrics["completed_vehicles"] += 1

            metrics["total_travel_time"] += travel_time


def simulation_step(metrics):

    traci.simulationStep()

    collect_metrics(metrics)


# ==============================
# PHASE CONTROL
# ==============================

def run_phase(phase_number, duration, metrics):

    current_time = traci.simulation.getTime()

    remaining = SIMULATION_END - current_time

    actual_duration = min(duration, remaining)

    if actual_duration <= 0:
        return

    traci.trafficlight.setPhase(TLS_ID, phase_number)

    traci.trafficlight.setPhaseDuration(
        TLS_ID, actual_duration
    )

    end_time = current_time + actual_duration

    while traci.simulation.getTime() < end_time:

        simulation_step(metrics)


# ==============================
# RUN BASELINE
# ==============================

def run_baseline():

    print("\n===== BASELINE =====")

    metrics = create_metrics()

    traci.start(["sumo", "-c", CONFIG])

    while traci.simulation.getTime() < SIMULATION_END:

        simulation_step(metrics)

    traci.close()

    return metrics


# ==============================
# RUN V2
# ==============================

def run_v2():

    print("\n===== ADAPTIVE V2 =====")

    metrics = create_metrics()

    traci.start(["sumo", "-c", CONFIG])

    cycle = 1

    while traci.simulation.getTime() < SIMULATION_END:

        queue_a, queue_b = get_queues()

        green_a, green_b = calculate_v2_green(
            queue_a, queue_b
        )

        print(
            f"Cycle {cycle} | "
            f"Queue A={queue_a}, Queue B={queue_b} | "
            f"Green A={green_a}, Green B={green_b}"
        )

        run_phase(0, green_a, metrics)
        run_phase(1, YELLOW_TIME, metrics)

        run_phase(2, green_b, metrics)
        run_phase(3, YELLOW_TIME, metrics)

        cycle += 1

    traci.close()

    return metrics


# ==============================
# RUN V3
# ==============================

def run_v3():

    print("\n===== ADAPTIVE V3 =====")

    metrics = create_metrics()

    traci.start(["sumo", "-c", CONFIG])

    cycle = 1

    while traci.simulation.getTime() < SIMULATION_END:

        queue_a, _ = get_queues()

        green_a = calculate_v3_green(queue_a)

        print(
            f"Cycle {cycle} | "
            f"Queue A={queue_a} | Green A={green_a}"
        )

        run_phase(0, green_a, metrics)
        run_phase(1, YELLOW_TIME, metrics)

        # Fresh Group B queue measurement
        queue_b = get_group_queue(GROUP_B_LANES)

        green_b = calculate_v3_green(queue_b)

        print(
            f"Group B updated queue={queue_b} | "
            f"Green B={green_b}"
        )

        run_phase(2, green_b, metrics)
        run_phase(3, YELLOW_TIME, metrics)

        cycle += 1

    traci.close()

    return metrics


# ==============================
# RESULTS
# ==============================

def display_results(name, metrics):

    completed = metrics["completed_vehicles"]

    total_waiting = metrics["stopped_vehicle_seconds"]

    total_travel = metrics["total_travel_time"]

    if completed > 0:

        average_waiting = total_waiting / completed

        average_travel = total_travel / completed

    else:

        average_waiting = 0
        average_travel = 0

    print(f"\n--- {name} RESULTS ---")

    print(f"Stopped vehicle-seconds: {total_waiting}")

    print(f"Vehicles completed: {completed}")

    print(f"Average waiting per completed vehicle: "
          f"{average_waiting:.2f} seconds")

    print(f"Average travel time: "
          f"{average_travel:.2f} seconds")


# ==============================
# MAIN
# ==============================

if __name__ == "__main__":

    baseline = run_baseline()
    v2 = run_v2()
    v3 = run_v3()

    display_results("BASELINE", baseline)
    display_results("V2", v2)
    display_results("V3", v3)

    print("\n===== EVALUATION COMPLETE =====")
