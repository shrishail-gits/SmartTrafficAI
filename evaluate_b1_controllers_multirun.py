import traci
import csv

CONFIG = "simulation/config/simulation.sumocfg"
SIMULATION_END = 600
STEP_LENGTH = 1.0

SEEDS = [1, 2, 3, 4, 5]

GROUP_A = ["B2B1_0", "B2B1_1", "B0B1_0", "B0B1_1"]
GROUP_B = ["C1B1_0", "C1B1_1", "A1B1_0", "A1B1_1"]

MIN_GREEN = 10
MAX_GREEN = 50
TOTAL_GREEN = 60
YELLOW_TIME = 3


def get_queue(lanes):
    total = 0
    for lane in lanes:
        total += traci.lane.getLastStepHaltingNumber(lane)
    return total


def step_simulation():
    if traci.simulation.getTime() < SIMULATION_END:
        traci.simulationStep()


def run_phase(phase, duration, metrics):
    traci.trafficlight.setPhase("B1", phase)

    end_time = min(
        traci.simulation.getTime() + duration,
        SIMULATION_END
    )

    while traci.simulation.getTime() < end_time:
        step_simulation()
        collect_metrics(metrics)


def collect_metrics(metrics):
    current_time = traci.simulation.getTime()

    # Register newly departed vehicles
    for veh_id in traci.simulation.getDepartedIDList():
        if veh_id not in metrics["vehicles"]:
            metrics["vehicles"][veh_id] = {
                "depart_time": current_time,
                "waiting": 0.0
            }
            metrics["departed"] += 1

    # Count waiting time for currently active vehicles
    for veh_id in traci.vehicle.getIDList():
        if veh_id not in metrics["vehicles"]:
            continue

        if traci.vehicle.getSpeed(veh_id) < 0.1:
            metrics["vehicles"][veh_id]["waiting"] += STEP_LENGTH
            metrics["total_wait_all"] += STEP_LENGTH

    # Register completed vehicles
    for veh_id in traci.simulation.getArrivedIDList():
        if veh_id not in metrics["vehicles"]:
            continue

        data = metrics["vehicles"].pop(veh_id)

        travel_time = current_time - data["depart_time"]

        metrics["completed"] += 1
        metrics["completed_wait"] += data["waiting"]
        metrics["completed_travel"] += travel_time


def create_metrics():
    return {
        "departed": 0,
        "completed": 0,
        "total_wait_all": 0.0,
        "completed_wait": 0.0,
        "completed_travel": 0.0,
        "vehicles": {}
    }


def calculate_results(metrics):
    completed = metrics["completed"]

    avg_wait = (
        metrics["completed_wait"] / completed
        if completed > 0 else 0
    )

    avg_travel = (
        metrics["completed_travel"] / completed
        if completed > 0 else 0
    )

    return {
        "departed": metrics["departed"],
        "completed": completed,
        "total_wait_all": metrics["total_wait_all"],
        "completed_wait": metrics["completed_wait"],
        "avg_wait": avg_wait,
        "avg_travel": avg_travel
    }


def allocate_v2(queue_a, queue_b):
    if queue_a + queue_b == 0:
        return 30, 30

    green_a = round(TOTAL_GREEN * queue_a / (queue_a + queue_b))
    green_a = max(MIN_GREEN, min(MAX_GREEN, green_a))

    green_b = TOTAL_GREEN - green_a
    green_b = max(MIN_GREEN, min(MAX_GREEN, green_b))

    # Correct the allocation so total green remains 60
    green_a = TOTAL_GREEN - green_b

    return green_a, green_b


def calculate_v3_green(queue):
    green = MIN_GREEN + round(1.5 * queue)
    return max(MIN_GREEN, min(MAX_GREEN, green))


def run_baseline(seed):
    traci.start([
        "sumo",
        "-c", CONFIG,
        "--seed", str(seed),
        "--step-length", str(STEP_LENGTH)
    ])

    metrics = create_metrics()

    while traci.simulation.getTime() < SIMULATION_END:
        step_simulation()
        collect_metrics(metrics)

    traci.close()
    return calculate_results(metrics)


def run_v2(seed):
    traci.start([
        "sumo",
        "-c", CONFIG,
        "--seed", str(seed),
        "--step-length", str(STEP_LENGTH)
    ])

    metrics = create_metrics()

    while traci.simulation.getTime() < SIMULATION_END:

        queue_a = get_queue(GROUP_A)
        queue_b = get_queue(GROUP_B)

        green_a, green_b = allocate_v2(queue_a, queue_b)

        run_phase(0, green_a, metrics)
        run_phase(1, YELLOW_TIME, metrics)

        if traci.simulation.getTime() >= SIMULATION_END:
            break

        # Re-measure Group B before it receives green
        queue_b = get_queue(GROUP_B)

        green_b = TOTAL_GREEN - green_a
        green_b = max(MIN_GREEN, min(MAX_GREEN, green_b))
        green_a = TOTAL_GREEN - green_b

        run_phase(2, green_b, metrics)
        run_phase(3, YELLOW_TIME, metrics)

    traci.close()
    return calculate_results(metrics)


def run_v3(seed):
    traci.start([
        "sumo",
        "-c", CONFIG,
        "--seed", str(seed),
        "--step-length", str(STEP_LENGTH)
    ])

    metrics = create_metrics()

    while traci.simulation.getTime() < SIMULATION_END:

        queue_a = get_queue(GROUP_A)
        green_a = calculate_v3_green(queue_a)

        run_phase(0, green_a, metrics)
        run_phase(1, YELLOW_TIME, metrics)

        if traci.simulation.getTime() >= SIMULATION_END:
            break

        queue_b = get_queue(GROUP_B)
        green_b = calculate_v3_green(queue_b)

        run_phase(2, green_b, metrics)
        run_phase(3, YELLOW_TIME, metrics)

    traci.close()
    return calculate_results(metrics)


def average_results(results):
    count = len(results)

    return {
        key: sum(result[key] for result in results) / count
        for key in results[0]
    }


def main():
    all_results = {
        "Baseline": [],
        "V2": [],
        "V3": []
    }

    print("\n===== MULTI-RUN EVALUATION =====")

    for seed in SEEDS:
        print(f"\n---------- SEED {seed} ----------")

        baseline = run_baseline(seed)
        v2 = run_v2(seed)
        v3 = run_v3(seed)

        all_results["Baseline"].append(baseline)
        all_results["V2"].append(v2)
        all_results["V3"].append(v3)

        print("Baseline:", baseline)
        print("V2:", v2)
        print("V3:", v3)

    print("\n\n===== AVERAGE RESULTS (5 RUNS) =====")

    averages = {}

    for controller, results in all_results.items():
        averages[controller] = average_results(results)

        print(f"\n{controller}")
        for metric, value in averages[controller].items():
            print(f"{metric}: {value:.2f}")

    # Save individual runs and averages to CSV
    with open("b1_multirun_results.csv", "w", newline="") as file:
        writer = csv.writer(file)

        writer.writerow([
            "Controller",
            "Seed",
            "Departed",
            "Completed",
            "Total_Wait_All",
            "Completed_Wait",
            "Avg_Wait",
            "Avg_Travel"
        ])

        for controller, results in all_results.items():
            for seed, result in zip(SEEDS, results):
                writer.writerow([
                    controller,
                    seed,
                    result["departed"],
                    result["completed"],
                    result["total_wait_all"],
                    result["completed_wait"],
                    result["avg_wait"],
                    result["avg_travel"]
                ])

        writer.writerow([])
        writer.writerow(["AVERAGES"])

        for controller, result in averages.items():
            writer.writerow([
                controller,
                "Average",
                result["departed"],
                result["completed"],
                result["total_wait_all"],
                result["completed_wait"],
                result["avg_wait"],
                result["avg_travel"]
            ])

    print("\nResults saved to b1_multirun_results.csv")
    print("\nMULTI-RUN EVALUATION COMPLETE!")


if __name__ == "__main__":
    main()