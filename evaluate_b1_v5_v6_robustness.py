
import traci
import csv

SIMULATION_END = 600
STEP_LENGTH = 1.0
SEEDS = [1, 2, 3, 4, 5]

SCENARIOS = {
    "Low": "simulation/config/low.sumocfg",
    "Medium": "simulation/config/medium.sumocfg",
    "High": "simulation/config/high.sumocfg"
}

GROUP_A = ["B2B1_0", "B2B1_1", "B0B1_0", "B0B1_1"]
GROUP_B = ["C1B1_0", "C1B1_1", "A1B1_0", "A1B1_1"]

MIN_GREEN = 10
MAX_GREEN_V5 = 50
MAX_GREEN_V6 = 40
TOTAL_GREEN_V6 = 60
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

    # Track newly departed vehicles
    for veh_id in traci.simulation.getDepartedIDList():
        if veh_id not in metrics["vehicles"]:
            metrics["vehicles"][veh_id] = {
                "depart_time": current_time,
                "waiting": 0.0
            }
            metrics["departed"] += 1

    # Track stopped vehicles
    for veh_id in traci.vehicle.getIDList():
        if veh_id not in metrics["vehicles"]:
            continue

        if traci.vehicle.getSpeed(veh_id) < 0.1:
            metrics["vehicles"][veh_id]["waiting"] += STEP_LENGTH
            metrics["total_wait_all"] += STEP_LENGTH

    # Track arrived vehicles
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


# V5-Low: green = 10 + queue, capped at 50
def calculate_v5_green(queue):
    green = MIN_GREEN + round(1.0 * queue)

    return max(MIN_GREEN, min(MAX_GREEN_V5, green))


# V6: fixed total green budget = 60 seconds
def allocate_v6_green(queue_a, queue_b):

    if queue_a + queue_b == 0:
        return 30, 30

    remaining_green = TOTAL_GREEN_V6 - (2 * MIN_GREEN)

    extra_a = round(
        remaining_green * queue_a / (queue_a + queue_b)
    )

    green_a = MIN_GREEN + extra_a

    green_a = max(MIN_GREEN, min(MAX_GREEN_V6, green_a))

    green_b = TOTAL_GREEN_V6 - green_a

    if green_b > MAX_GREEN_V6:
        green_b = MAX_GREEN_V6
        green_a = TOTAL_GREEN_V6 - green_b

    if green_b < MIN_GREEN:
        green_b = MIN_GREEN
        green_a = TOTAL_GREEN_V6 - green_b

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


def start_sumo(config, seed):

    traci.start([
        "sumo",
        "-c", config,
        "--seed", str(seed),
        "--step-length", str(STEP_LENGTH)
    ])


# ---------------- BASELINE ----------------

def run_baseline(config, seed):

    start_sumo(config, seed)
    metrics = create_metrics()

    while traci.simulation.getTime() < SIMULATION_END:
        traci.simulationStep()
        collect_metrics(metrics)

    traci.close()

    return get_results(metrics)


# ---------------- V5-LOW ----------------

def run_v5_low(config, seed):

    start_sumo(config, seed)
    metrics = create_metrics()

    while traci.simulation.getTime() < SIMULATION_END:

        queue_a = get_queue(GROUP_A)
        green_a = calculate_v5_green(queue_a)

        run_phase(0, green_a, metrics)
        run_phase(1, YELLOW_TIME, metrics)

        if traci.simulation.getTime() >= SIMULATION_END:
            break

        queue_b = get_queue(GROUP_B)
        green_b = calculate_v5_green(queue_b)

        run_phase(2, green_b, metrics)
        run_phase(3, YELLOW_TIME, metrics)

    traci.close()

    return get_results(metrics)


# ---------------- V6 ----------------

def run_v6(config, seed):

    start_sumo(config, seed)
    metrics = create_metrics()

    while traci.simulation.getTime() < SIMULATION_END:

        # Measure both queues at the beginning of each cycle
        queue_a = get_queue(GROUP_A)
        queue_b = get_queue(GROUP_B)

        green_a, green_b = allocate_v6_green(
            queue_a, queue_b
        )

        # Group A green and yellow
        run_phase(0, green_a, metrics)
        run_phase(1, YELLOW_TIME, metrics)

        if traci.simulation.getTime() >= SIMULATION_END:
            break

        # Group B green and yellow
        run_phase(2, green_b, metrics)
        run_phase(3, YELLOW_TIME, metrics)

    traci.close()

    return get_results(metrics)


# ---------------- AVERAGES ----------------

def calculate_averages(all_results):

    metric_names = [
        "departed",
        "completed",
        "total_wait_all",
        "completed_wait",
        "avg_wait",
        "avg_travel"
    ]

    controllers = ["Baseline", "V5-Low", "V6"]

    averages = {}

    for scenario in SCENARIOS:

        for controller in controllers:

            rows = [
                row for row in all_results
                if row["Scenario"] == scenario
                and row["Controller"] == controller
            ]

            averages[(scenario, controller)] = {}

            for metric in metric_names:

                averages[(scenario, controller)][metric] = (
                    sum(row[metric] for row in rows) / len(rows)
                    if rows else 0
                )

    return averages


# ---------------- SAVE CSV ----------------

def save_results(all_results, averages):

    controllers = ["Baseline", "V5-Low", "V6"]

    # Individual seed results
    with open(
        "b1_v5_v6_robustness_individual.csv",
        "w",
        newline=""
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "Scenario", "Seed", "Controller",
            "Departed", "Completed",
            "Total_Wait_All", "Completed_Wait",
            "Avg_Wait", "Avg_Travel"
        ])

        for row in all_results:

            writer.writerow([
                row["Scenario"],
                row["Seed"],
                row["Controller"],
                row["departed"],
                row["completed"],
                row["total_wait_all"],
                row["completed_wait"],
                row["avg_wait"],
                row["avg_travel"]
            ])

    # Average results
    with open(
        "b1_v5_v6_robustness_average.csv",
        "w",
        newline=""
    ) as file:

        writer = csv.writer(file)

        writer.writerow([
            "Scenario", "Controller",
            "Departed", "Completed",
            "Total_Wait_All", "Completed_Wait",
            "Avg_Wait", "Avg_Travel"
        ])

        for scenario in SCENARIOS:

            for controller in controllers:

                avg = averages[(scenario, controller)]

                writer.writerow([
                    scenario,
                    controller,
                    avg["departed"],
                    avg["completed"],
                    avg["total_wait_all"],
                    avg["completed_wait"],
                    avg["avg_wait"],
                    avg["avg_travel"]
                ])


# ---------------- MAIN ----------------

def main():

    all_results = []

    controllers = ["Baseline", "V5-Low", "V6"]

    total_runs = len(SCENARIOS) * len(SEEDS) * len(controllers)

    print("=" * 55)
    print("B1 V5-LOW vs V6 ROBUSTNESS EVALUATION")
    print("=" * 55)
    print("Scenarios:", list(SCENARIOS.keys()))
    print("Seeds:", SEEDS)
    print("Total simulations:", total_runs)

    for scenario, config in SCENARIOS.items():

        print(f"\n{'=' * 40}")
        print(f"SCENARIO: {scenario.upper()}")
        print(f"{'=' * 40}")

        for seed in SEEDS:

            print(f"\n--- Seed {seed} ---")

            print("Running Baseline...")
            baseline = run_baseline(config, seed)

            print("Running V5-Low...")
            v5 = run_v5_low(config, seed)

            print("Running V6...")
            v6 = run_v6(config, seed)

            results = [
                ("Baseline", baseline),
                ("V5-Low", v5),
                ("V6", v6)
            ]

            for controller, result in results:

                row = {
                    "Scenario": scenario,
                    "Seed": seed,
                    "Controller": controller
                }

                row.update(result)
                all_results.append(row)

                print(f"\n{controller}")

                for metric, value in result.items():
                    print(f"{metric}: {value:.2f}")

    averages = calculate_averages(all_results)

    save_results(all_results, averages)

    print("\n" + "=" * 55)
    print("FINAL AVERAGES")
    print("=" * 55)

    for scenario in SCENARIOS:

        print(f"\n### {scenario.upper()} TRAFFIC ###")

        for controller in controllers:

            print(f"\n{controller}")

            avg = averages[(scenario, controller)]

            for metric, value in avg.items():
                print(f"{metric}: {value:.2f}")

    print("\nSaved files:")
    print("b1_v5_v6_robustness_individual.csv")
    print("b1_v5_v6_robustness_average.csv")

    print("\nV5-V6 ROBUSTNESS EVALUATION COMPLETE!")


if __name__ == "__main__":
    main()
