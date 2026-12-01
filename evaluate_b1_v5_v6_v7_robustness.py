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
YELLOW_TIME = 3


# ==============================
# METRICS
# ==============================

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


# ==============================
# SUMO STARTUP
# ==============================

def start_sumo(config, seed):
    traci.start([
        "sumo",
        "-c", config,
        "--seed", str(seed),
        "--step-length", str(STEP_LENGTH)
    ])


def run_phase(phase, duration, metrics):
    traci.trafficlight.setPhase("B1", phase)

    end_time = min(
        traci.simulation.getTime() + duration,
        SIMULATION_END
    )

    while traci.simulation.getTime() < end_time:
        traci.simulationStep()
        collect_metrics(metrics)


# ==============================
# BASELINE
# ==============================

def run_baseline(config, seed):
    start_sumo(config, seed)
    metrics = create_metrics()

    while traci.simulation.getTime() < SIMULATION_END:
        traci.simulationStep()
        collect_metrics(metrics)

    traci.close()
    return get_results(metrics)


# ==============================
# V5-LOW (UNCHANGED LOGIC)
# ==============================

def calculate_v5_green(queue):
    green = MIN_GREEN + round(1.0 * queue)
    return max(MIN_GREEN, min(50, green))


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


# ==============================
# SHARED GREEN ALLOCATION
# ==============================

def allocate_green(total_green, queue_a, queue_b, max_green):

    green_a = MIN_GREEN
    green_b = MIN_GREEN

    remaining = total_green - 2 * MIN_GREEN

    extra_a = 0
    extra_b = 0

    while remaining > 0:

        can_a = green_a < max_green
        can_b = green_b < max_green

        if not can_a and not can_b:
            break

        # Prioritize the direction with traffic
        if queue_a > 0 and queue_b == 0:

            if can_a:
                green_a += 1
                extra_a += 1
            else:
                green_b += 1
                extra_b += 1

        elif queue_b > 0 and queue_a == 0:

            if can_b:
                green_b += 1
                extra_b += 1
            else:
                green_a += 1
                extra_a += 1

        # Both queues empty: balanced allocation
        elif queue_a == 0 and queue_b == 0:

            if can_a and (not can_b or green_a <= green_b):
                green_a += 1
                extra_a += 1
            else:
                green_b += 1
                extra_b += 1

        # Both queues have traffic: queue-proportional allocation
        else:

            ratio_a = extra_a / queue_a
            ratio_b = extra_b / queue_b

            if can_a and (not can_b or ratio_a <= ratio_b):
                green_a += 1
                extra_a += 1
            else:
                green_b += 1
                extra_b += 1

        remaining -= 1

    return green_a, green_b


# ==============================
# V6: FIXED TOTAL GREEN = 60
# ==============================

def run_v6(config, seed):
    start_sumo(config, seed)
    metrics = create_metrics()

    while traci.simulation.getTime() < SIMULATION_END:

        queue_a = get_queue(GROUP_A)
        queue_b = get_queue(GROUP_B)

        green_a, green_b = allocate_green(
            total_green=60,
            queue_a=queue_a,
            queue_b=queue_b,
            max_green=40
        )

        run_phase(0, green_a, metrics)
        run_phase(1, YELLOW_TIME, metrics)

        if traci.simulation.getTime() >= SIMULATION_END:
            break

        run_phase(2, green_b, metrics)
        run_phase(3, YELLOW_TIME, metrics)

    traci.close()
    return get_results(metrics)


# ==============================
# V7: DEMAND-ADAPTIVE GREEN BUDGET
# ==============================

def get_v7_green_budget(total_queue):

    if total_queue <= 15:
        return 40

    elif total_queue <= 30:
        return 60

    else:
        return 80


def run_v7(config, seed):
    start_sumo(config, seed)
    metrics = create_metrics()

    while traci.simulation.getTime() < SIMULATION_END:

        queue_a = get_queue(GROUP_A)
        queue_b = get_queue(GROUP_B)
        total_queue = queue_a + queue_b

        green_budget = get_v7_green_budget(total_queue)

        green_a, green_b = allocate_green(
            total_green=green_budget,
            queue_a=queue_a,
            queue_b=queue_b,
            max_green=50
        )

        run_phase(0, green_a, metrics)
        run_phase(1, YELLOW_TIME, metrics)

        if traci.simulation.getTime() >= SIMULATION_END:
            break

        run_phase(2, green_b, metrics)
        run_phase(3, YELLOW_TIME, metrics)

    traci.close()
    return get_results(metrics)


# ==============================
# AVERAGES
# ==============================

CONTROLLERS = ["Baseline", "V5-Low", "V6", "V7"]

METRICS = [
    "departed",
    "completed",
    "total_wait_all",
    "completed_wait",
    "avg_wait",
    "avg_travel"
]


def calculate_averages(all_results):

    averages = {}

    for scenario in SCENARIOS:

        for controller in CONTROLLERS:

            rows = [
                row for row in all_results
                if row["Scenario"] == scenario
                and row["Controller"] == controller
            ]

            averages[(scenario, controller)] = {}

            for metric in METRICS:

                averages[(scenario, controller)][metric] = (
                    sum(row[metric] for row in rows) / len(rows)
                    if rows else 0
                )

    return averages


# ==============================
# SAVE CSV
# ==============================

def save_results(all_results, averages):

    # Individual results
    with open(
        "b1_v5_v6_v7_robustness_individual.csv",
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
        "b1_v5_v6_v7_robustness_average.csv",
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

            for controller in CONTROLLERS:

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


# ==============================
# MAIN EVALUATION
# ==============================

def main():

    all_results = []

    total_runs = (
        len(SCENARIOS)
        * len(SEEDS)
        * len(CONTROLLERS)
    )

    print("=" * 55)
    print("B1 V5 / V6 / V7 ROBUSTNESS EVALUATION")
    print("=" * 55)

    print("Scenarios:", list(SCENARIOS.keys()))
    print("Seeds:", SEEDS)
    print("Controllers:", CONTROLLERS)
    print("Total simulations:", total_runs)

    runners = {
        "Baseline": run_baseline,
        "V5-Low": run_v5_low,
        "V6": run_v6,
        "V7": run_v7
    }

    for scenario, config in SCENARIOS.items():

        print(f"\n{'=' * 45}")
        print(f"SCENARIO: {scenario.upper()}")
        print(f"{'=' * 45}")

        for seed in SEEDS:

            print(f"\n--- Seed {seed} ---")

            for controller in CONTROLLERS:

                print(f"\nRunning {controller}...")

                result = runners[controller](config, seed)

                row = {
                    "Scenario": scenario,
                    "Seed": seed,
                    "Controller": controller
                }

                row.update(result)
                all_results.append(row)

                for metric, value in result.items():
                    print(f"{metric}: {value:.2f}")

    averages = calculate_averages(all_results)

    save_results(all_results, averages)

    print("\n" + "=" * 55)
    print("ROBUSTNESS AVERAGES")
    print("=" * 55)

    for scenario in SCENARIOS:

        print(f"\n### {scenario.upper()} TRAFFIC ###")

        for controller in CONTROLLERS:

            print(f"\n{controller}")

            avg = averages[(scenario, controller)]

            for metric, value in avg.items():
                print(f"{metric}: {value:.2f}")

    print("\nSaved files:")
    print("b1_v5_v6_v7_robustness_individual.csv")
    print("b1_v5_v6_v7_robustness_average.csv")

    print("\nROBUSTNESS EVALUATION COMPLETE!")


if __name__ == "__main__":
    main()