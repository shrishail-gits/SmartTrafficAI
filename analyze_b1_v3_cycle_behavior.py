
import traci
import csv

CONFIG = "simulation/config/simulation.sumocfg"
SIMULATION_END = 600
STEP_LENGTH = 1.0

GROUP_A = ["B2B1_0", "B2B1_1", "B0B1_0", "B0B1_1"]
GROUP_B = ["C1B1_0", "C1B1_1", "A1B1_0", "A1B1_1"]

MIN_GREEN = 10
MAX_GREEN = 50
YELLOW_TIME = 3


def get_queue(lanes):
    total = 0
    for lane in lanes:
        total += traci.lane.getLastStepHaltingNumber(lane)
    return total


def calculate_green(queue):
    green = MIN_GREEN + round(1.5 * queue)
    return max(MIN_GREEN, min(MAX_GREEN, green))


def run_phase(phase, duration):
    traci.trafficlight.setPhase("B1", phase)

    start = traci.simulation.getTime()
    end = min(start + duration, SIMULATION_END)

    while traci.simulation.getTime() < end:
        traci.simulationStep()

    return traci.simulation.getTime() - start


def main():
    traci.start([
        "sumo",
        "-c", CONFIG,
        "--step-length", str(STEP_LENGTH)
    ])

    records = []
    cycle_number = 0

    print("\n===== B1 V3 CYCLE BEHAVIOR ANALYSIS =====")

    while traci.simulation.getTime() < SIMULATION_END:
        cycle_number += 1
        cycle_start = traci.simulation.getTime()

        # Group A
        queue_a = get_queue(GROUP_A)
        green_a = calculate_green(queue_a)

        actual_green_a = run_phase(0, green_a)
        actual_yellow_a = run_phase(1, YELLOW_TIME)

        # Stop if simulation ended before Group B
        if traci.simulation.getTime() >= SIMULATION_END:
            records.append({
                "cycle": cycle_number,
                "start_time": cycle_start,
                "queue_a": queue_a,
                "green_a": green_a,
                "actual_green_a": actual_green_a,
                "queue_b": 0,
                "green_b": 0,
                "actual_green_b": 0,
                "actual_yellow_a": actual_yellow_a,
                "actual_yellow_b": 0,
                "cycle_duration": traci.simulation.getTime() - cycle_start
            })
            break

        # Group B: measure fresh queue
        queue_b = get_queue(GROUP_B)
        green_b = calculate_green(queue_b)

        actual_green_b = run_phase(2, green_b)
        actual_yellow_b = run_phase(3, YELLOW_TIME)

        cycle_duration = traci.simulation.getTime() - cycle_start

        record = {
            "cycle": cycle_number,
            "start_time": cycle_start,
            "queue_a": queue_a,
            "green_a": green_a,
            "actual_green_a": actual_green_a,
            "queue_b": queue_b,
            "green_b": green_b,
            "actual_green_b": actual_green_b,
            "actual_yellow_a": actual_yellow_a,
            "actual_yellow_b": actual_yellow_b,
            "cycle_duration": cycle_duration
        }

        records.append(record)

        print(
            f"Cycle {cycle_number} | "
            f"Time={cycle_start:.0f} | "
            f"A Queue={queue_a}, A Green={green_a} | "
            f"B Queue={queue_b}, B Green={green_b} | "
            f"Cycle={cycle_duration:.0f}s"
        )

    traci.close()

    # Save detailed cycle data
    filename = "b1_v3_cycle_analysis.csv"

    with open(filename, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)

    print("\n===== ANALYSIS SUMMARY =====")

    if records:
        total_cycles = len(records)

        avg_green_a = sum(r["actual_green_a"] for r in records) / total_cycles
        avg_green_b = sum(r["actual_green_b"] for r in records) / total_cycles

        avg_queue_a = sum(r["queue_a"] for r in records) / total_cycles
        avg_queue_b = sum(r["queue_b"] for r in records) / total_cycles

        avg_cycle = sum(r["cycle_duration"] for r in records) / total_cycles

        print(f"Total cycles: {total_cycles}")
        print(f"Average Group A queue: {avg_queue_a:.2f}")
        print(f"Average Group B queue: {avg_queue_b:.2f}")
        print(f"Average Group A green: {avg_green_a:.2f}s")
        print(f"Average Group B green: {avg_green_b:.2f}s")
        print(f"Average cycle duration: {avg_cycle:.2f}s")

    print(f"\nDetailed data saved to {filename}")
    print("V3 cycle analysis complete!")


if __name__ == "__main__":
    main()
