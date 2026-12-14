import math
import time
import pulp as pl
from highspy import SolutionStatus


def distance_matrix(coords, decimals=None):
    """coords: dict {1: (x1, y1), ..., n: (xn, yn)}"""
    n = len(coords)
    dist = {}
    for i in range(1, n + 1):
        for j in range(1, n + 1):
            if i != j:
                d = math.hypot(coords[i][0] - coords[j][0], coords[i][1] - coords[j][1])
                dist[i, j] = round(d, decimals) if decimals is not None else d
    return dist


def build_mtz_model(coords, decimals=None, *, cost_matrix=None):
    n = len(coords)
    cities = range(1, n + 1)
    # Benchmarks can supply the exact same edge costs to MTZ and DFJ.
    if cost_matrix is None:
        dist = distance_matrix(coords, decimals=decimals)
    else:
        dist = {(i, j): cost_matrix[i - 1][j - 1] for i in cities for j in cities if i != j}

    prob = pl.LpProblem(f"TSP_MTZ_{n}", pl.LpMinimize)

    # Directed arc variables x_ij in {0, 1} for i != j
    x = {
        (i, j): pl.LpVariable(f"x_{i}_{j}", cat=pl.LpBinary)
        for i in cities
        for j in cities
        if i != j
    }

    # Position variables 1 <= u_i <= n - 1 for i >= 2
    u = {
        i: pl.LpVariable(f"u_{i}", lowBound=1, upBound=n - 1, cat=pl.LpContinuous)
        for i in cities
        if i >= 2
    }

    # Objective: minimize sum c_ij * x_ij
    prob += pl.lpSum(dist[i, j] * x[i, j] for i in cities for j in cities if i != j)

    # Leave each city once
    for i in cities:
        prob += pl.lpSum(x[i, j] for j in cities if j != i) == 1, f"leave_{i}"

    # Enter each city once
    for j in cities:
        prob += pl.lpSum(x[i, j] for i in cities if i != j) == 1, f"enter_{j}"

    # MTZ constraints: u_i - u_j + n * x_ij <= n - 1 for i, j >= 2, i != j
    for i in range(2, n + 1):
        for j in range(2, n + 1):
            if i != j:
                prob += u[i] - u[j] + n * x[i, j] <= n - 1, f"mtz_{i}_{j}"

    return prob, x, u


def solve_mtz(coords, time_limit=600, decimals=None, gap_rel=0, gap_abs=0, *, cost_matrix=None):
    prob, x, u = build_mtz_model(coords, decimals=decimals, cost_matrix=cost_matrix)

    # 1. Solve LP relaxation
    lp_solver = pl.HiGHS(mip=False, msg=False)
    prob.solve(lp_solver)
    lp_relax_val = pl.value(prob.objective)

    # 2. Solve full MIP with time limit
    mip_solver = pl.HiGHS(
        mip=True,
        msg=False,
        timeLimit=time_limit,
        gapRel=gap_rel,
        gapAbs=gap_abs,
    )
    t0 = time.perf_counter()
    prob.solve(mip_solver)
    elapsed = time.perf_counter() - t0

    # Extract status, objective, lower bound, and gap from HiGHS
    highs = prob.solverModel
    info = highs.getInfo()
    status_str = highs.modelStatusToString(highs.getModelStatus())
    has_solution = info.primal_solution_status == SolutionStatus.kSolutionStatusFeasible

    best_tour = (
        info.objective_function_value
        if has_solution and math.isfinite(info.objective_function_value)
        else None
    )
    best_lb = info.mip_dual_bound if math.isfinite(info.mip_dual_bound) else None
    gap = info.mip_gap if has_solution and math.isfinite(info.mip_gap) else None

    # Reconstruct tour order if a feasible solution was found
    tour = None
    if best_tour is not None:
        next_city = {
            i: j
            for (i, j), var in x.items()
            if (val := pl.value(var)) is not None and val > 0.5
        }
        if len(next_city) == len(coords):
            tour = [1]
            while len(tour) < len(coords):
                tour.append(next_city[tour[-1]])
            tour.append(1)

    return {
        "n": len(coords),
        "status": status_str,
        "lp_relaxation": lp_relax_val,
        "run_time": elapsed,
        "best_tour": best_tour,
        "best_lower_bound": best_lb,
        "gap": gap,
        "tour": tour,
    }


if __name__ == "__main__":
    coords_9 = {
        1: (1, 2), 2: (2, 5), 3: (4, 6), 4: (5, 3), 5: (3, 1),
        6: (11, 2), 7: (12, 6), 8: (15, 5), 9: (14, 1),
    }
    res = solve_mtz(coords_9, time_limit=60, decimals=2)
    for k, v in res.items():
        print(f"{k}: {v}")
