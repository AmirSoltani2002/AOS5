# AOS5 Part A benchmark report

## Setup

We compared DFJ constraint generation and the compact MTZ model on the same 18 random Euclidean TSP instances. The notebook used seed 42 to generate three instances at each size $n=10,20,30,50,75,100$ in a $100\times100$ square. We rounded coordinates to four decimal places and kept the resulting Euclidean edge costs unrounded. Both methods used PuLP and HiGHS with a 600-second limit per run. DFJ runtime covers the whole solve-and-cut loop. MTZ runtime covers the integer solve, and its LP relaxation value is recorded separately. [Shared instances](instances.json) · [Paired Colab results](benchmark_results.csv)

The supplemental Colab run recorded the full DFJ traces, checked the nine-city example, and ran both methods on TSPLIB eil51. All 18 DFJ tour costs agreed with the original paired runs. The scalability comparison uses both methods' timings from the original paired runs. [Supplemental results](missing_benchmark_runs/benchmark_results.csv) · [Run configuration](missing_benchmark_runs/configuration.json)

## Scalability

Mean runtime includes time-limited runs. The last two columns count how many of the three instances were proved optimal.

| Cities | Mean DFJ runtime (s) | Mean MTZ runtime (s) | DFJ optimal | MTZ optimal |
|---:|---:|---:|---:|---:|
| 10 | 0.015 | 0.047 | 3 | 3 |
| 20 | 0.076 | 2.905 | 3 | 3 |
| 30 | 0.133 | 139.683 | 3 | 3 |
| 50 | 0.364 | 283.866 | 3 | 2 |
| 75 | 3.380 | 566.575 | 3 | 1 |
| 100 | 7.984 | 600.355 | 3 | 0 |

![Mean DFJ and MTZ runtime on a logarithmic time axis](scalability_plot.png)

DFJ proved all three 100-city instances optimal. MTZ's largest proved optimum was at 75 cities, where it solved one of three instances. It solved all three instances through 30 cities. The difference was already clear at 20 cities, where both methods proved all three optima and DFJ took about one thirty-eighth of the mean MTZ runtime. At 100 cities, all MTZ runs reached the time limit with gaps of 13.33%, 13.33%, and 7.04%. DFJ added at most 49 SECs across the random suite.

## Worked example, TSPLIB instance, and subtours

With Euclidean edge costs rounded to two decimals, the nine-city example went from two subtours costing 28.19 to one optimal tour costing 34.99 after two cuts. For eil51, both methods proved the published optimum of 426 under TSPLIB's nearest-integer Euclidean distance rule. The DFJ master values were 419, 426, and 426. The second solution still contained four subtours, so DFJ needed a third solve to construct the tour. This run used seven SECs and took 0.293 s. MTZ took 44.514 s, with an LP bound of 377.51. [Supplemental results](missing_benchmark_runs/benchmark_results.csv) · [TSPLIB published optima](https://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/tsp/TSP-BEST.html)

The figure shows the first, fifth, and ninth DFJ solves on the third 100-city instance. There were 13 components in solve 1, two in solve 5, and one in solve 9. The lower bound rose from 734.05 to the optimal tour cost of 773.64. The run added 49 SECs. The component count briefly rose between solves 5 and 6 as the solver found a different cycle cover. [Iteration checkpoint](missing_benchmark_runs/runs/DFJ_n100_inst3.json) · [All 20 final DFJ tours](missing_benchmark_runs/figures/dfj_final_tours.png)

![First, middle and final DFJ solutions with the lower bound and cumulative cuts](missing_benchmark_runs/figures/dfj_iterations.png)

## Why DFJ works and how it compares with MTZ

**Lower bound.** The degree equations require two selected edges per city. Omitting some SECs allows disconnected cycle covers while keeping every valid TSP tour feasible. Minimizing over that larger feasible set yields a lower bound. If a solve hits the time limit, the solver's finite MIP lower bound is still valid for the master and therefore for the TSP.

**Finite termination and optimality.** A subtour on a proper city set $S$ selects $|S|$ internal edges and violates $\sum_{e\in E(S)}x_e\le |S|-1$. That inequality must be new because the incumbent satisfies all existing constraints. An exact solve either finds one tour or enables the addition of a new SEC from a finite family. When a proven master optimum forms one tour, its cost is simultaneously a lower bound and the cost of a feasible TSP tour. Hence it is optimal for the TSP. The 600-second limit can interrupt this proof.

**Model size and relaxation strength.** MTZ uses $2n$ degree equations and $(n-1)(n-2)$ ordering inequalities, while DFJ has $2^n-n-2$ candidate indexed SECs. For the symmetric instances here, split every fractional undirected DFJ edge value equally between the two directed arcs. This preserves the objective and satisfies the MTZ degree equations. With all order variables equal to 1, each MTZ ordering inequality holds because the arc value is at most $1/2$ and $n/2\le n-1$. Thus the full DFJ LP bound is at least as strong as MTZ's LP bound.

On the third 100-city instance, MTZ's LP bound was 631.39, while the certified tour cost was 773.64. The MTZ MIP run tightened its bound to 754.23 before the time limit. These runs measured the MTZ LP bound and the integer DFJ master bounds. A weaker LP bound can leave more search to prove optimality, and the observed runtimes reflect the combined effects of formulation size, strength, and solver behavior.

Each generated SEC adds a row to the primal formulation. In column generation, adding a primal variable contributes a constraint to the dual.
