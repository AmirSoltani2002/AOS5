"""Solve a symmetric TSP by adding violated DFJ constraints to a PuLP model."""

from collections.abc import Sequence
from dataclasses import dataclass
from itertools import combinations
from math import fsum, isfinite
from time import perf_counter

import pulp
from highspy import HighsModelStatus, SolutionStatus


@dataclass(frozen=True)
class Iteration:
    """One master solve. An empty edge list means no incumbent was available."""

    solver_status: str
    incumbent_cost: float | None
    selected_edges: tuple[tuple[int, int], ...]
    components: tuple[tuple[int, ...], ...]
    cuts_added: tuple[tuple[int, ...], ...]
    total_cuts: int
    lower_bound: float | None


@dataclass(frozen=True)
class DFJResult:
    """A closed tour uses zero-based city indices and repeats the start at the end."""

    status: str
    tour: tuple[int, ...] | None
    tour_cost: float | None
    lower_bound: float | None
    runtime_seconds: float
    iterations: tuple[Iteration, ...]

    @property
    def gap_percent(self) -> float | None:
        """Return 100 * (tour cost - bound) / tour cost, when defined."""
        if self.tour_cost is None or self.lower_bound is None:
            return None
        difference = max(0.0, self.tour_cost - self.lower_bound)
        if self.tour_cost == 0:
            return 0.0 if difference == 0 else None
        return 100 * (difference / self.tour_cost)


def _connected_components(neighbors: list[list[int]]) -> tuple[tuple[int, ...], ...]:
    """Find the components with depth-first search, including every city."""
    visited = set()
    components = []
    for start in range(len(neighbors)):
        if start in visited:
            continue
        stack = [start]
        visited.add(start)
        component = []
        while stack:
            city = stack.pop()
            component.append(city)
            for neighbor in neighbors[city]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    stack.append(neighbor)
        components.append(tuple(sorted(component)))
    return tuple(components)


def _closed_tour(neighbors: list[list[int]]) -> tuple[int, ...]:
    """Follow a connected degree-two graph from city 0 around its only cycle."""
    tour = [0]
    previous = -1
    for _ in neighbors:
        city = tour[-1]
        first, second = neighbors[city]
        tour.append(second if first == previous else first)
        previous = city
    return tuple(tour)


def solve_dfj(costs: Sequence[Sequence[float]], time_limit: float = 600.0) -> DFJResult:
    """Solve a complete symmetric TSP from its nonnegative cost matrix.

    The diagonal is ignored. The time limit is shared by all master solves.
    A time-limited run may return a feasible tour with a remaining gap or
    may finish before finding a tour. The trace retains subtours in both cases.
    """
    started = perf_counter()
    if not isfinite(time_limit) or time_limit < 0:
        raise ValueError("time_limit must be finite and nonnegative")
    deadline = started + time_limit

    cities = range(len(costs))
    if len(cities) < 3 or any(len(row) != len(cities) for row in costs):
        raise ValueError("costs must be a square matrix for at least three cities")

    # Store only one cost and one binary variable for each undirected edge.
    edge_costs = {}
    incident = [[] for _ in cities]
    master = pulp.LpProblem("DFJ_TSP", pulp.LpMinimize)
    selected = {}
    for i, j in combinations(cities, 2):
        cost = float(costs[i][j])
        if not isfinite(cost) or cost < 0 or cost != float(costs[j][i]):
            raise ValueError("edge costs must be finite, nonnegative, and symmetric")
        edge_costs[i, j] = cost
        variable = pulp.LpVariable(f"x_{i}_{j}", cat=pulp.LpBinary)
        selected[i, j] = variable
        incident[i].append(variable)
        incident[j].append(variable)

    master += pulp.lpSum(edge_costs[edge] * variable for edge, variable in selected.items())
    for city in cities:
        master += pulp.lpSum(incident[city]) == 2, f"degree_{city}"

    iterations = []
    added_cuts = set()
    lower_bound = None
    tour = None
    tour_cost = None
    status = "time_limit"

    while (remaining := deadline - perf_counter()) > 0:
        # HiGHS provides the MIP bound and termination reason separately from
        # the incumbent. Set both MIP gap thresholds to zero for exact solves
        # within the solver's numerical tolerances.
        master.solve(pulp.HiGHS(msg=False, timeLimit=remaining, gapRel=0, gapAbs=0))
        solver = master.solverModel
        model_status = solver.getModelStatus()
        info = solver.getInfo()
        optimal = model_status == HighsModelStatus.kOptimal
        bound = info.mip_dual_bound

        edges = ()
        components = ()
        new_cuts = []
        incumbent_cost = None
        if info.primal_solution_status == SolutionStatus.kSolutionStatusFeasible:
            # Use a binary threshold to allow small solver rounding errors.
            edges = tuple(edge for edge, variable in selected.items() if variable.value() > 0.5)
            neighbors = [[] for _ in cities]
            for i, j in edges:
                neighbors[i].append(j)
                neighbors[j].append(i)
            if any(len(adjacent) != 2 for adjacent in neighbors):
                raise RuntimeError("HiGHS returned an incumbent that violates the degree constraints")
            components = _connected_components(neighbors)
            incumbent_cost = fsum(edge_costs[edge] for edge in edges)

            if len(components) == 1:
                tour = _closed_tour(neighbors)
                tour_cost = incumbent_cost
            elif optimal and perf_counter() < deadline:
                # Each component S is a cycle. Cutting the sum of ALL edges
                # within S to |S|-1 rules out this subtour in future solves.
                for component in components:
                    if component in added_cuts:
                        raise RuntimeError("HiGHS returned a subtour already eliminated by an SEC")
                    internal_edges = combinations(component, 2)
                    master += (
                        pulp.lpSum(selected[edge] for edge in internal_edges) <= len(component) - 1,
                        f"sec_{len(added_cuts) + 1}",
                    )
                    added_cuts.add(component)
                    new_cuts.append(component)
        elif optimal:
            raise RuntimeError("HiGHS reported an optimum without an integer incumbent")

        # An optimal restricted master objective is a valid lower bound, even
        # if its solution consists of subtours. An early incumbent is not a bound.
        if optimal:
            bound = incumbent_cost
        if isfinite(bound):
            lower_bound = bound if lower_bound is None else max(lower_bound, bound)

        iterations.append(Iteration(
            solver_status=solver.modelStatusToString(model_status),
            incumbent_cost=incumbent_cost,
            selected_edges=edges,
            components=components,
            cuts_added=tuple(new_cuts),
            total_cuts=len(added_cuts),
            lower_bound=lower_bound,
        ))

        if optimal and tour is not None:
            status = "optimal"
            break
        if model_status == HighsModelStatus.kTimeLimit:
            break
        if not optimal:
            status = "solver_stopped"
            break

    return DFJResult(status, tour, tour_cost, lower_bound, perf_counter() - started, tuple(iterations))
