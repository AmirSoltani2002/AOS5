"""Run the worked example from the AOS5 assignment."""

from math import hypot

from dfj import solve_dfj


COORDINATES = (
    (1, 2), (2, 5), (4, 6), (5, 3), (3, 1),
    (11, 2), (12, 6), (15, 5), (14, 1),
)


def main() -> None:
    # The assignment rounds individual edge costs before summing them.
    costs = [
        [round(hypot(x1 - x2, y1 - y2), 2) for x2, y2 in COORDINATES]
        for x1, y1 in COORDINATES
    ]
    result = solve_dfj(costs)

    for number, iteration in enumerate(result.iterations, start=1):
        print(f"Solve {number} ({iteration.solver_status})")
        if iteration.incumbent_cost is not None:
            print(f"  Restricted master incumbent: {iteration.incumbent_cost:.2f}")
        # Labels in the assignment run from 1 to 9.
        for component in iteration.components:
            cities = ", ".join(str(city + 1) for city in component)
            print(f"  Component: {{{cities}}}")
        print(f"  SECs added: {len(iteration.cuts_added)} (total {iteration.total_cuts})")

    print(f"Status: {result.status}")
    if result.tour is not None:
        print("Tour: " + " -> ".join(str(city + 1) for city in result.tour))
        print(f"Tour cost: {result.tour_cost:.2f}")
    if result.lower_bound is not None:
        print(f"Lower bound: {result.lower_bound:.2f}")
    if result.gap_percent is not None:
        print(f"Gap: {result.gap_percent:.2f}%")
    print(f"Total runtime: {result.runtime_seconds:.3f} s")


if __name__ == "__main__":
    main()
