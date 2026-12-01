
import traci
import csv

CONFIG = "simulation/config/low.sumocfg"
SIMULATION_END = 600
STEP_LENGTH = 1.0

SEEDS = [1, 2, 3, 4, 5]

GROUP_A = ["B2B1_0", "B2B1_1", "B0B1_0", "B0B1_1"]
GROUP_B = ["C1B1_0", "C1B1_1", "A1B1_0", "A1B1_1"]

MIN_GREEN = 10
MAX_GREEN = 50
TOTAL_GREEN = 60
YELLOW_TIME = 3


def create_metrics():
    return {
        "departed": 0,
        "completed": 0,
        "total_wait_all": 0.0,
        "completed_wait": 0.0,
        "completed_travel": 0.0,
        "vehicles": {}
    }


def collect_metrics(metrics):
    current_time = traci.simulation.getTime()

    for veh_id in traci.simulation.getDepartedIDList():
        if veh_id not in metrics["vehicles"]:
            metrics["vehicles"][veh_id] = {
                "depart_time": current_time,
                "waiting": 0.0
            }
            metrics["departed"] += 1

    for veh_id in traci.vehicle.getIDList():
        if veh_id not in metrics["vehicles"]:
            continue

        if traci.vehicle.getSpeed(veh_id) < 0.1:
            metrics["vehicles"][veh_id]["waiting"] += STEP_LENGTH
            metrics["total_wait_all"] += STEP_LENGTH

    for veh_id in traci.simulation.getArrivedIDList():
        if veh_id not in metrics["vehicles"]:
            continue

        data = metrics["vehicles"].pop(veh_id)
        travel_time = current_time - data["depart_time"]

        metrics["completed"] += 1
        metrics["completed_wait"] += data["waiting"]
        metrics["completed_travel"] += travel_time


def get_queue(lanes):
    return sum(
        traci.lane.getLastStepHaltingNumber(lane)
        for lane in lanes
    )


def calculate_v3_green(queue):
    green = MIN_GREEN + round(1.5 * queue)
    return max(MIN_GREEN, min(MAX_GREEN, green))


def allocate_v4(queue_a, queue_b):
    if queue_a + queue_b == 0:
        return 30, 30

    remaining = TOTAL_GREEN - (2 * MIN_GREEN)

    extra_a = round(
        remaining * queue_a / (queue_a + queue_b)
    )

    green_a = MIN_GREEN + extra_a
    green_a = max(MIN_GREEN, min(MAX_GREEN, green_a))

    green_b = TOTAL_GREEN - green_a

    return green_a, green_b


def run_phase(phase, duration, metrics):
    traci.trafficlight.setPhase("B1", phase)

    end_time = min(
        traci.simulation.getTime() + duration,
        SIMULATION_END
    )

    while traci.simulation.getTime() < end_time:
        traci.simulationStep()
        collect_metrics(metrics)


def get_results(metrics):
    completed = metrics["completed"]

    return {
        "departed": metrics["departed"],
        "completed": completed,
        "total_wait_all": metrics["total_wait_all"],
        "completed_wait": metrics["completed_wait"],
        "avg_wait": (
            metrics["completed_wait"] / completed
            if completed else 0
        ),
        "avg_travel": (
            metrics["completed_travel"] / completed
            if completed else 0
        )
    }


def start_sumo(seed):
    traci.start([
        "sumo",
        "-c", CONFIG,
        "--seed", str(seed),
        "--step-length", str(STEP_LENGTH)
    ])


def run_baseline(seed):
    start_sumo(seed)
    metrics = create_metrics()

    while traci.simulation.getTime() < SIMULATION_END:
        traci.simulationStep()
        collect_metrics(metrics)

    traci.close()
    return get_results(metrics)


def run_v3(seed):
    start_sumo(seed)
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
    return get_results(metrics)


def run_v4(seed):
    start_sumo(seed)
    metrics = create_metrics()

    while traci.simulation.getTime() < SIMULATION_END:
        queue_a = get_queue(GROUP_A)
        queue_b = get_queue(GROUP_B)

        green_a, green_b = allocate_v4(queue_a, queue_b)

        run_phase(0, green_a, metrics)
        run_phase(1, YELLOW_TIME, metrics)

        if traci.simulation.getTime() >= SIMULATION_END:
            break

        run_phase(2, green_b, metrics)
        run_phase(3, YELLOW_TIME, metrics)

    traci.close()
    return get_results(metrics)


def main():
    all_results = []
    controllers = ["Baseline", "V3", "V4"]

    print("===== B1 MULTI-RUN EVALUATION =====")
    print("Seeds:", SEEDS)
    print("Total simulations:", len(SEEDS) * len(controllers))

    for seed in SEEDS:
        print(f"\n========== SEED {seed} ==========")

        print("Running Baseline...")
        baseline = run_baseline(seed)

        print("Running V3...")
        v3 = run_v3(seed)

        print("Running V4...")
        v4 = run_v4(seed)

        for controller, result in [
            ("Baseline", baseline),
            ("V3", v3),
            ("V4", v4)
        ]:
            row = {
                "Seed": seed,
                "Controller": controller
            }
            row.update(result)
            all_results.append(row)

            print(f"\n{controller}")
            for metric, value in result.items():
                print(f"{metric}: {value:.2f}")

    metric_names = [
        "departed",
        "completed",
        "total_wait_all",
        "completed_wait",
        "avg_wait",
        "avg_travel"
    ]

    averages = {}

    for controller in controllers:
        controller_rows = [
            row for row in all_results
            if row["Controller"] == controller
        ]

        averages[controller] = {}

        for metric in metric_names:
            averages[controller][metric] = (
                sum(row[metric] for row in controller_rows)
                / len(controller_rows)
            )

    # Save all individual runs
    with open("b1_v3_v4_low_multirun_results.csv", "w", newline="") as file:
        writer = csv.writer(file)

        writer.writerow([
            "Seed", "Controller", "Departed", "Completed",
            "Total_Wait_All", "Completed_Wait",
            "Avg_Wait", "Avg_Travel"
        ])

        for row in all_results:
            writer.writerow([
                row["Seed"],
                row["Controller"],
                row["departed"],
                row["completed"],
                row["total_wait_all"],
                row["completed_wait"],
                row["avg_wait"],
                row["avg_travel"]
            ])

        writer.writerow([])
        writer.writerow(["AVERAGES"])

        writer.writerow([
            "Controller", "Departed", "Completed",
            "Total_Wait_All", "Completed_Wait",
            "Avg_Wait", "Avg_Travel"
        ])

        for controller in controllers:
            avg = averages[controller]

            writer.writerow([
                controller,
                avg["departed"],
                avg["completed"],
                avg["total_wait_all"],
                avg["completed_wait"],
                avg["avg_wait"],
                avg["avg_travel"]
            ])

    print("\n\n===== 5-RUN AVERAGES =====")

    for controller in controllers:
        print(f"\n{controller}")

        for metric, value in averages[controller].items():
            print(f"{metric}: {value:.2f}")

    print("\nSaved: b1_v3_v4_low_multirun_results.csv")
    print("MULTI-RUN EVALUATION COMPLETE!")


if __name__ == "__main__":
    main()
