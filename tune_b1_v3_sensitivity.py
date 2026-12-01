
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
YELLOW_TIME = 3

CONTROLLERS = {
    "V3": 1.5,
    "V5_Low": 1.0,
    "V5_High": 2.0
}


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


def calculate_green(queue, multiplier):
    green = MIN_GREEN + round(multiplier * queue)
    return max(MIN_GREEN, min(MAX_GREEN, green))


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


def run_controller(seed, multiplier):
    start_sumo(seed)
    metrics = create_metrics()

    while traci.simulation.getTime() < SIMULATION_END:

        # Group A queue measurement
        queue_a = get_queue(GROUP_A)
        green_a = calculate_green(queue_a, multiplier)

        # Group A green and yellow
        run_phase(0, green_a, metrics)
        run_phase(1, YELLOW_TIME, metrics)

        if traci.simulation.getTime() >= SIMULATION_END:
            break

        # Measure Group B immediately before its green
        queue_b = get_queue(GROUP_B)
        green_b = calculate_green(queue_b, multiplier)

        # Group B green and yellow
        run_phase(2, green_b, metrics)
        run_phase(3, YELLOW_TIME, metrics)

    traci.close()
    return get_results(metrics)


def main():
    all_results = []

    print("===== B1 QUEUE SENSITIVITY EXPERIMENT =====")
    print("Seeds:", SEEDS)
    print("Controllers:", CONTROLLERS)
    print("Total simulations:", len(SEEDS) * len(CONTROLLERS))

    for seed in SEEDS:
        print(f"\n========== SEED {seed} ==========")

        for controller, multiplier in CONTROLLERS.items():

            print(f"\nRunning {controller} (multiplier={multiplier})...")

            result = run_controller(seed, multiplier)

            row = {
                "Seed": seed,
                "Controller": controller,
                "Multiplier": multiplier
            }

            row.update(result)
            all_results.append(row)

            print(f"Completed vehicles: {result['completed']}")
            print(f"Total waiting: {result['total_wait_all']:.2f}")
            print(f"Completed waiting: {result['completed_wait']:.2f}")
            print(f"Average waiting: {result['avg_wait']:.2f}")
            print(f"Average travel: {result['avg_travel']:.2f}")

    metric_names = [
        "departed",
        "completed",
        "total_wait_all",
        "completed_wait",
        "avg_wait",
        "avg_travel"
    ]

    averages = {}

    for controller in CONTROLLERS:
        rows = [
            row for row in all_results
            if row["Controller"] == controller
        ]

        averages[controller] = {}

        for metric in metric_names:
            averages[controller][metric] = (
                sum(row[metric] for row in rows) / len(rows)
            )

    # Save individual runs and averages
    with open("b1_sensitivity_results.csv", "w", newline="") as file:
        writer = csv.writer(file)

        writer.writerow([
            "Seed", "Controller", "Multiplier",
            "Departed", "Completed",
            "Total_Wait_All", "Completed_Wait",
            "Avg_Wait", "Avg_Travel"
        ])

        for row in all_results:
            writer.writerow([
                row["Seed"],
                row["Controller"],
                row["Multiplier"],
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
            "Controller", "Multiplier", "Departed",
            "Completed", "Total_Wait_All",
            "Completed_Wait", "Avg_Wait", "Avg_Travel"
        ])

        for controller, multiplier in CONTROLLERS.items():
            avg = averages[controller]

            writer.writerow([
                controller,
                multiplier,
                avg["departed"],
                avg["completed"],
                avg["total_wait_all"],
                avg["completed_wait"],
                avg["avg_wait"],
                avg["avg_travel"]
            ])

    print("\n\n===== SENSITIVITY EXPERIMENT AVERAGES =====")

    for controller, multiplier in CONTROLLERS.items():
        print(f"\n{controller} (Multiplier={multiplier})")

        for metric, value in averages[controller].items():
            print(f"{metric}: {value:.2f}")

    print("\nSaved: b1_sensitivity_results.csv")
    print("SENSITIVITY EXPERIMENT COMPLETE!")


if __name__ == "__main__":
    main()
