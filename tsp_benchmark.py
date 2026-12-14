"""Run the shared AOS5 TSP benchmark and save each completed solve."""

import argparse
import csv
import json
import math
import platform
import random
from dataclasses import asdict
from importlib.metadata import version
from pathlib import Path

from dfj import solve_dfj
from mtz_tsp import solve_mtz
from nine_city_example import COORDINATES


SIZES = (10, 20, 30, 50, 75, 100)
FIELDS = (
    "method", "name", "n", "instance_id", "status", "run_time", "best_tour",
    "best_lower_bound", "gap_percent", "lp_relaxation", "num_secs_added", "iterations",
)


def random_instances():
    """Use the draw order and coordinate precision of tsp_benchmark.ipynb."""
    rng = random.Random(42)
    return [
        {
            "name": f"n{size}_inst{index}", "n": size, "instance_id": index,
            "coords": {
                str(city): [round(rng.uniform(0, 100), 4), round(rng.uniform(0, 100), 4)]
                for city in range(1, size + 1)
            },
        }
        for size in SIZES for index in range(1, 4)
    ]


def additional_instances():
    """Keep the validation and TSPLIB instances outside the random series."""
    raw = Path(__file__).with_name("benchmarks").joinpath("eil51.tsp").read_text()
    lines = raw.split("NODE_COORD_SECTION", 1)[1].split("EOF", 1)[0].strip().splitlines()
    eil51 = {}
    for line in lines:
        city, x, y = line.split()
        eil51[city] = [float(x), float(y)]
    if set(eil51) != {str(city) for city in range(1, 52)}:
        raise ValueError("The eil51 file must contain the 51 TSPLIB cities")
    return [
        {"name": "nine_city", "n": 9, "instance_id": 1,
         "coords": {str(city): list(point) for city, point in enumerate(COORDINATES, 1)}},
        {"name": "eil51", "n": 51, "instance_id": 1, "coords": eil51},
    ]


def cost_matrix(instance):
    """Apply the distance convention for this instance before either solve."""
    coords = instance["coords"]
    size = instance["n"]
    costs = [[0.0] * size for _ in range(size)]
    for i in range(size):
        x1, y1 = coords[str(i + 1)]
        for j in range(i + 1, size):
            x2, y2 = coords[str(j + 1)]
            distance = math.hypot(x1 - x2, y1 - y2)
            if instance["name"] == "eil51":
                distance = math.floor(distance + 0.5)  # TSPLIB EUC_2D
            elif instance["name"] == "nine_city":
                distance = round(distance, 2)
            costs[i][j] = costs[j][i] = distance
    return costs


def solve_instance(method, instance, costs, time_limit):
    """Return the notebook metrics plus the tour and the DFJ iteration trace."""
    row = {"method": method, **{key: instance[key] for key in ("name", "n", "instance_id")}}
    if method == "DFJ":
        result = solve_dfj(costs, time_limit=time_limit)
        row.update(
            status=result.status, run_time=result.runtime_seconds, best_tour=result.tour_cost,
            best_lower_bound=result.lower_bound, gap_percent=result.gap_percent,
            lp_relaxation=None, iterations=len(result.iterations),
            num_secs_added=result.iterations[-1].total_cuts if result.iterations else 0,
            tour=[city + 1 for city in result.tour] if result.tour else None,
            trace=[asdict(step) for step in result.iterations],
        )
    else:
        coords = {int(city): point for city, point in instance["coords"].items()}
        result = solve_mtz(coords, time_limit=time_limit, cost_matrix=costs)
        row.update(
            status=result["status"], run_time=result["run_time"], best_tour=result["best_tour"],
            best_lower_bound=result["best_lower_bound"], gap_percent=None,
            lp_relaxation=result["lp_relaxation"], iterations=None, num_secs_added=None,
            tour=result["tour"],
        )
        cost, bound = row["best_tour"], row["best_lower_bound"]
        if cost is not None and bound is not None:
            difference = max(0, cost - bound)
            row["gap_percent"] = 100 * difference / cost if cost else (0 if difference == 0 else None)

    # Tour orders exported for either method use the one-based city labels.
    if row["tour"] is not None:
        tour = row["tour"]
        if tour[0] != tour[-1] or sorted(tour[:-1]) != list(range(1, instance["n"] + 1)):
            raise RuntimeError(f"{method} returned an invalid tour for {instance['name']}")
        length = math.fsum(costs[i - 1][j - 1] for i, j in zip(tour, tour[1:]))
        if not math.isclose(length, row["best_tour"], abs_tol=1e-6):
            raise RuntimeError(f"{method} tour cost mismatch for {instance['name']}")
    return row


def write_json(path, value):
    # Publish a checkpoint only after the entire result has been written.
    pending = path.with_suffix(".tmp")
    pending.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")
    pending.replace(path)


def write_results(directory, instances):
    records = []
    for instance in instances:
        for method in ("MTZ", "DFJ"):
            path = directory / "runs" / f"{method}_{instance['name']}.json"
            if path.exists():
                records.append(json.loads(path.read_text()))
    with (directory / "benchmark_results.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("benchmark_output"))
    parser.add_argument("--instances", type=Path, help="Use the original notebook's instances.json")
    parser.add_argument("--time-limit", type=float, default=600)
    parser.add_argument("--method", choices=("both", "DFJ", "MTZ"), default="both")
    parser.add_argument("--name", action="append", help="Run only this instance name. May be repeated.")
    args = parser.parse_args()
    if not math.isfinite(args.time_limit) or args.time_limit <= 0:
        parser.error("--time-limit must be positive and finite")
    instances = random_instances()
    if args.instances:
        provided = json.loads(args.instances.read_text())
        keys = ("name", "n", "instance_id")
        expected = [tuple(instance[key] for key in keys) for instance in instances]
        if [tuple(instance[key] for key in keys) for instance in provided] != expected:
            parser.error("--instances must use the notebook's 18 instance IDs and their original order")
        instances = provided
    instances += additional_instances()
    if args.name and set(args.name) - {instance["name"] for instance in instances}:
        parser.error("--name includes an unknown instance")

    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "runs").mkdir(exist_ok=True)
    config = {
        "instances": instances, "time_limit_seconds": args.time_limit,
        "python": platform.python_version(), "platform": platform.platform(),
        "pulp": version("pulp"), "highspy": version("highspy"),
    }
    config_path = args.output / "configuration.json"
    if config_path.exists():
        if json.loads(config_path.read_text()) != config:
            parser.error("output already contains a different benchmark configuration")
    else:
        write_json(config_path, config)

    methods = ("MTZ", "DFJ") if args.method == "both" else (args.method,)
    for instance in instances:
        if args.name and instance["name"] not in args.name:
            continue
        costs = cost_matrix(instance)
        for method in methods:
            path = args.output / "runs" / f"{method}_{instance['name']}.json"
            if path.exists():
                continue
            print(f"[{method}] {instance['name']}...", flush=True)
            row = solve_instance(method, instance, costs, args.time_limit)
            write_json(path, row)
            write_results(args.output, instances)
            print(f"  {row['status']} in {row['run_time']:.2f} s", flush=True)
    write_results(args.output, instances)


if __name__ == "__main__":
    main()
