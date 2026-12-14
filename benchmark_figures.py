"""Plot the shared TSP comparison and the DFJ tour and iteration records."""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection


METHOD_COLORS = {"DFJ": "#253573", "MTZ": "#b94b13"}


def scaling_plot(comparison, destination, time_limit):
    groups = defaultdict(list)
    with comparison.open(newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            if row["name"].startswith(f"n{row['n']}_inst"):
                groups[int(row["n"]), row["method"]].append(row)

    figure, axis = plt.subplots(figsize=(8, 4.5), layout="constrained")
    sizes = sorted({size for size, _ in groups})
    handles = []
    for method, color in METHOD_COLORS.items():
        complete = [(size, groups[size, method]) for size in sizes if len(groups[size, method]) == 3]
        if not complete:
            continue
        x = [size for size, _ in complete]
        y = [mean(float(row["run_time"]) for row in rows) for _, rows in complete]
        line, = axis.plot(x, y, marker="o", color=color, linewidth=2, label=method)
        handles.append(line)
    if not handles:
        plt.close(figure)
        return
    axis.axhline(time_limit, color="0.45", linestyle="--", linewidth=1, label=f"{time_limit:g} s solve limit")
    axis.set(yscale="log", xlabel="Cities", ylabel="Mean runtime (s, log scale)",
             title="TSP runtime by instance size")
    axis.set_xticks(sizes)
    axis.grid(axis="y", which="major", color="0.86")
    axis.legend(frameon=False)
    figure.savefig(destination, dpi=180)
    plt.close(figure)


def draw_routes(axis, coords, routes, *, label_cities=False):
    for edges, color in routes:
        segments = [(coords[str(i)], coords[str(j)]) for i, j in edges]
        axis.add_collection(LineCollection(segments, colors=[color], linewidths=1.35))
    x, y = zip(*coords.values())
    axis.scatter(x, y, s=9, color="#253573", zorder=3)
    if label_cities:
        for city, point in coords.items():
            axis.annotate(city, point, xytext=(3, 3), textcoords="offset points", fontsize=8)
    axis.set_aspect("equal", adjustable="box")
    axis.set_xticks([])
    axis.set_yticks([])
    for spine in axis.spines.values():
        spine.set_color("0.83")


def final_tours(instances, results, destination):
    if not results:
        return
    names = [name for name, result in results.items() if result["tour"]]
    if not names:
        return
    rows = (len(names) + 3) // 4
    figure, axes = plt.subplots(rows, 4, figsize=(12, 2.45 * rows), squeeze=False, layout="constrained")
    for axis, name in zip(axes.flat, names):
        result = results[name]
        tour = result["tour"]
        edges = list(zip(tour, tour[1:]))
        draw_routes(axis, instances[name]["coords"], [(edges, METHOD_COLORS["DFJ"])],
                    label_cities=name == "nine_city")
        axis.set_title(f"{name} · {result['best_tour']:.2f}", fontsize=10)
    for axis in list(axes.flat)[len(names):]:
        axis.set_visible(False)
    figure.suptitle("Final DFJ tours · labels show tour cost", fontsize=16)
    figure.savefig(destination, dpi=180)
    plt.close(figure)


def iteration_plot(instance, steps, destination):
    if len(steps) < 3 or not steps[-1]["selected_edges"]:
        return
    middle = len(steps) // 2
    figure = plt.figure(figsize=(11, 6), layout="constrained")
    grid = figure.add_gridspec(2, 6, height_ratios=(1.35, 1))
    colors = plt.get_cmap("tab20").colors
    for panel, index in enumerate((0, middle, len(steps) - 1)):
        step = steps[index]
        axis = figure.add_subplot(grid[0, 2 * panel:2 * panel + 2])
        component_ids = {city: group for group, component in enumerate(step["components"]) for city in component}
        grouped_edges = defaultdict(list)
        for i, j in step["selected_edges"]:
            grouped_edges[component_ids[i]].append((i + 1, j + 1))
        routes = [(edges, colors[group % len(colors)]) for group, edges in grouped_edges.items()]
        draw_routes(axis, instance["coords"], routes)
        count = len(step["components"])
        label = "component" if count == 1 else "components"
        axis.set_title(f"Solve {index + 1} · {count} {label}", fontsize=11)

    iterations = range(1, len(steps) + 1)
    bound = figure.add_subplot(grid[1, :3])
    bound.plot(iterations, [step["lower_bound"] for step in steps], "o-", color=METHOD_COLORS["DFJ"])
    bound.set(xlabel="Master solve", ylabel="Best lower bound", xticks=list(iterations))
    cuts = figure.add_subplot(grid[1, 3:])
    cuts.step(iterations, [step["total_cuts"] for step in steps], where="post", color=METHOD_COLORS["MTZ"], marker="o")
    cuts.set(xlabel="Master solve", ylabel="Cumulative SECs added", xticks=list(iterations))
    for axis in (bound, cuts):
        axis.grid(axis="y", color="0.86")
    figure.suptitle(f"How DFJ eliminates subtours on {instance['name']}", fontsize=16)
    figure.savefig(destination, dpi=180)
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, required=True, help="Output directory from tsp_benchmark.py")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--comparison", type=Path, help="Use a paired CSV such as the original Colab results")
    parser.add_argument("--trace", default="n100_inst3", help="Instance to visualize before, during, and after DFJ")
    args = parser.parse_args()
    config = json.loads((args.runs / "configuration.json").read_text())
    instances = {instance["name"]: instance for instance in config["instances"]}
    results = {}
    for name in instances:
        path = args.runs / "runs" / f"DFJ_{name}.json"
        if path.exists():
            results[name] = json.loads(path.read_text())
    args.output.mkdir(parents=True, exist_ok=True)
    comparison = args.comparison or args.runs / "benchmark_results.csv"
    comparison_limit = 600 if args.comparison else config["time_limit_seconds"]
    scaling_plot(comparison, args.output / "scalability.png", comparison_limit)
    final_tours(instances, results, args.output / "dfj_final_tours.png")
    if args.trace in results:
        iteration_plot(instances[args.trace], results[args.trace]["trace"], args.output / "dfj_iterations.png")


if __name__ == "__main__":
    main()
