# Assistant instructions for Part 1

Use the [official AOS5 assignment](<AOS5 Project on Decomposition Methods-2026-V2.docx>) as the source of requirements. The team is assigned Part A (TSP). Within Part A, [Project_Seperation](Project_Seperation) assigns DFJ constraint generation to Part 1 and MTZ plus the final comparison to Part 2. Use [READ.ME](READ.ME) for the implementation and benchmark overview. Help the student implement, validate, and explain DFJ, contribute to the joint 2–5 page report, and prepare the presentation. Keep the implementations independent and coordinate through shared benchmark inputs, settings, and result exports. The student must understand and be able to explain every submitted step.

## Pull requests

- Open a GitHub pull request once a feature is complete and verified.
- For follow-up changes to a feature with an open pull request, push the changes to that PR's branch and edit the existing PR description to reflect the updated scope and verification.

## Implementation and validation

- Use one binary variable per undirected edge and degree equality two at every city. Build the initial integer master with only those degree constraints. Add an SEC for each disconnected component found by DFS or BFS on an integer incumbent. Count each SEC when it is first added and track which subset it represents.
- Run separation only when an integer incumbent is available. Use a single 600-second wall-clock deadline for the entire DFJ run, pass the remaining time to each solve, and preserve the solver's termination status. Record a connected incumbent as a feasible tour. Claim optimality when the solver certifies the restricted master optimum and the selected edges form one tour, or when a valid lower bound independently certifies that tour under the applicable numerical tolerances.
- Use optimal restricted master objectives or valid solver bounds for lower-bound reporting. A time-limited incumbent from a disconnected master supplies neither a feasible TSP tour nor a lower bound by itself. Leave missing metrics unavailable, and use the same documented gap convention as Part 2.
- Validate on the nine-city example in the assignment before running the benchmark suite. Round each Euclidean edge cost to two decimals. Check the degree-only optimum of 28.19, the two components `{1,2,3,4,5}` and `{6,7,8,9}`, the two SECs, and the optimal second-solve tour cost of 34.99. Check the returned tour's degrees, connectivity, and cost against the input matrix. Exercise time-limit handling both with and without a feasible tour.
- Run the shared suite of three random Euclidean instances at each size 10, 20, 30, 50, 75, and 100 in a 100 × 100 square, plus at least one TSPLIB instance using its official distance convention. Use the shared solver, hardware, settings, seeds, and distance matrices. Keep `eil51` versus `berlin52` and the solver choice open until those settings are agreed.
- Save the run configuration, one row per instance with runtime, master solves, SECs added, best feasible tour cost, best lower bound, gap and status, and a per-iteration trace with selected edges, bounds and cumulative SEC counts. Export the instance rows so the Part 2 teammate can join them with MTZ results and the MTZ LP relaxation values.

## Report and presentation support

- Use actual iteration output to show the degree-only solution, generated SECs, and final tours. Use a longer benchmark run to show a middle iteration, since the nine-city example finishes on the second solve. Label quantities, units, and solver statuses on results slides.
- Connect the implementation to the proof. Removing SECs gives a lower bound, a violated SEC eliminates the current disconnected solution, and a connected optimal master solution closes the bound. Explain what changes when the time limit interrupts a solve.
- Answer the research question with the measured SEC count and the lower-bound and cumulative SEC trajectories. Help the teammate combine runtimes on a logarithmic time axis, report the largest size each method solves to optimality within 600 seconds, and explain any speed difference supported by the results.
- Prepare the student to explain why MTZ has quadratic size, why the full DFJ LP relaxation is stronger than the MTZ LP relaxation, and how constraint generation adds primal rows while column generation adds constraints to the dual. Use the measured bounds and gaps to discuss solver behavior. The full DFJ LP bound refers to the LP with every SEC. An empirical comparison of both LP relaxation values would require a separate fractional DFJ separator, such as minimum cut, if the team takes on that extra analysis.
