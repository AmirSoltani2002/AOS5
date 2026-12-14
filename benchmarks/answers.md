# AOS5 Part A benchmark results and answers

## What we ran

The scalability comparison uses the original [Colab results](colab_results.csv) from [tsp_benchmark.ipynb](../tsp_benchmark.ipynb). The two methods ran on the same Colab VM using PuLP and HiGHS with a 600-second limit per run. The notebook uses one Python random generator seeded with 42 and three instances at each size 10, 20, 30, 50, 75 and 100. It rounds coordinates to four decimals in a 100 × 100 square and uses unrounded Euclidean edge costs. Both methods used the same instances and zero MIP gap targets. MTZ's timed run measures the MIP solve separately from its LP relaxation, as in the notebook. DFJ's time covers the whole constraint-generation loop.

The [local results](local_results.csv) add the master-solve counts, the nine-city example, and the TSPLIB instance. They came from a separate i7-13620H machine using PuLP 3.3.2 and HiGHS 1.13.0. All 18 local DFJ tour costs agreed with their Colab counterparts. The runtime comparison below uses the paired Colab results throughout.

## How did DFJ and MTZ scale?

Mean runtime includes time-limited runs. Each count is the number of instances proved optimal out of three at that size.

| Cities | DFJ mean (s) | MTZ mean (s) | DFJ optimal | MTZ optimal |
| ---: | ---: | ---: | ---: | ---: |
| 10 | 0.015 | 0.046 | 3 | 3 |
| 20 | 0.076 | 2.905 | 3 | 3 |
| 30 | 0.133 | 139.683 | 3 | 3 |
| 50 | 0.364 | 283.866 | 3 | 2 |
| 75 | 3.380 | 566.575 | 3 | 1 |
| 100 | 7.984 | 600.355 | 3 | 0 |

![Mean Colab runtimes for both methods on a logarithmic time axis](figures/scalability.png)

**Largest instance solved to optimality within ten minutes.** DFJ reached 100 cities and solved all three instances at that size. MTZ reached 75 cities on one of the three instances. The largest size where MTZ solved all three was 30. At 100 cities, its three time-limited runs had gaps of 13.33%, 13.33% and 7.04%.

**Where did a clear runtime difference appear?** It was already clear at 20 cities. Both methods proved all three optima, while DFJ averaged 0.076 s and MTZ averaged 2.905 s, about 38 times longer. At 50 cities, MTZ began hitting the time limit. Its weaker LP bound can leave more search to prove optimality. DFJ also generated at most 49 SECs in these Colab runs and used one variable per undirected edge. The experiment measures the combined effect of the formulations and HiGHS search.

## What did the DFJ iterations do?

The nine-city example reproduced a degree-only bound of **28.19**, two SECs and the optimal second-solve tour of **34.99**. On **eil51**, both methods proved **426**, matching the published optimum. The TSPLIB EUC_2D metric rounds each Euclidean edge length with $\lfloor d+0.5\rfloor$. DFJ went from 419 with three subtours to 426 in two solves, adding three SECs. The local DFJ and MTZ runtimes were 0.188 s and 12.868 s respectively. MTZ's LP bound was 377.51. [TSPLIB instance](https://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/tsp/eil51.tsp.gz) · [TSPLIB published optima](https://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/tsp/TSP-BEST.html)

The [tour gallery](figures/dfj_final_tours.png) shows all 20 DFJ final tours. The progression below uses n100_inst3 because it has a middle iteration. Its first solve gives 13 cycles and a bound of 734.05. At solve 5 there are two cycles and the bound is 771.08. Solve 9 proves a single tour costing 773.64, after 49 SECs. The [full numerical trace](n100_inst3_trace.csv) also shows that the number of cycles can rise between solves as new subtours appear. The best lower bound remains non-decreasing.

![DFJ subtours, tour, lower bounds and SECs at selected iterations](figures/dfj_iterations.png)

## Why does DFJ work?

**Why is the degree-only model a relaxation, and why is each bound valid?** Removing SECs enlarges the feasible set to include disjoint cycles. Every valid tour still satisfies every restricted master. Therefore the minimum of any restricted master is at most the TSP optimum. If HiGHS stops early, its reported finite MIP lower bound is still a lower bound for that master and hence for the TSP. The cost of the best integer solution found in that solve certifies the master minimum when HiGHS proves that solution optimal.

**Why does the exact algorithm terminate?** Each disconnected integer master optimum contains a cycle on a proper set $S$. The selected edges inside $S$ number $|S|$, violating the SEC $\sum_{e\in E(S)}x_e\le |S|-1$. That SEC cannot already be present, since the current solution satisfies the existing rows. Each such solve therefore eliminates its current solution with a new SEC. There are finitely many sets $S$, so the exact loop can only do this finitely often. The 600-second cap can stop the practical run earlier.

**Why is the final tour optimal with only a few SECs?** Every valid TSP tour satisfies all the SECs already added. If a valid tour were cheaper than the final tour, it would therefore be a cheaper feasible solution of the final restricted master. That would contradict the master optimum. Connectivity establishes tour feasibility, while the master optimum establishes the lower bound.

## Why does MTZ behave differently?

**Why is MTZ compact?** The directed model has $n(n-1)$ binary arc variables and $n-1$ order variables. It has $2n$ degree equations and $(n-1)(n-2)$ MTZ inequalities, so its constraint count is quadratic. DFJ has one candidate SEC for each proper subset of at least two cities, giving $2^n-n-2$ indexed candidates. Constraint generation adds only the violated rows it encounters.

**Why is the MTZ LP relaxation weaker, and where does that show?** For these symmetric instances, divide each fractional undirected DFJ edge value equally between the two directed arcs. This satisfies the MTZ in-degree and out-degree equations and preserves cost. Set all the MTZ order variables to 1. Every arc value is at most $1/2$, so each order inequality has left side at most $n/2\le n-1$. Thus every full DFJ LP solution yields an MTZ LP solution of the same cost, and the MTZ LP minimum can be smaller. The notebook's nine-city cross-check gives **26.56** for the MTZ LP and **34.99** for the full DFJ LP with all 501 SECs. On n100_inst3, the MTZ LP gave **631.39** against a certified tour optimum of **773.64**. That is a 142.24 initial difference. The later MTZ MIP lower bound was 754.23.

**How does this relate to column generation?** Each generated SEC is a new row of the primal model. A new primal variable in column generation adds a constraint in the dual.
