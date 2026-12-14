# AOS5 Part A speaker notes

Plan for 14 minutes of slides and reserve the last minute for a question or timing buffer. If presenting as a pair, hand off to the MTZ presenter at slide 7 and back to the DFJ presenter at slide 11.

| Slide | Target | Finish by |
| ---: | ---: | ---: |
| 1. Research question | 0:45 | 0:45 |
| 2. Degree constraints | 1:00 | 1:45 |
| 3. Subtour cut | 0:45 | 2:30 |
| 4. DFJ implementation | 0:45 | 3:15 |
| 5. Optimality and termination | 1:15 | 4:30 |
| 6. Nine-city validation | 1:00 | 5:30 |
| 7. MTZ model | 1:30 | 7:00 |
| 8. LP relaxation | 1:10 | 8:10 |
| 9. Benchmark protocol | 0:50 | 9:00 |
| 10. Scalability | 1:35 | 10:35 |
| 11. Iteration trace | 1:25 | 12:00 |
| 12. TSPLIB result | 1:00 | 13:00 |
| 13. Conclusion | 1:00 | 14:00 |
| Question or buffer | 1:00 | 15:00 |

## 1. Research question

We want one minimum-cost round trip that visits every city once. We compared two ways to express that requirement for the same symmetric TSP. DFJ starts with a small model and inserts subtour constraints as it finds violations. MTZ writes a compact set of order constraints before solving. The question is whether adding only the necessary cuts can prove optimality faster than solving the compact model. We'll explain both formulations and show the result on the same instances.

## 2. Degree constraints

Point to a city in the diagram. A binary variable tells us whether an undirected edge is selected, and the objective sums the cost of each selected edge once. At each city, the incident variables must sum to two. You can trace the left cycle and return to the start without visiting the right-hand cities. Both cycles satisfy every degree equation. This is a feasible cycle cover for the restricted master. A TSP tour requires a single connected cycle, so we need one more family of constraints.

## 3. Subtour cut

Choose the four-city set shown on the right. There are six possible internal edges. The isolated cycle uses four, and the cut allows at most three. It sums all six variables, so another four-edge cycle inside the same set would also violate it. A full tour must cross the boundary at least twice, which leaves at most three internal edges. This explains both what the cut removes and why it preserves every valid tour.

## 4. DFJ implementation

PuLP builds the integer master, and HiGHS returns selected edges. Depth-first search groups those edges into connected components. If there are several, add one SEC per component and solve again. When a connected incumbent exists, we can recover its tour order. The 600 seconds are shared across the whole run. A generated SEC is a new row of the primal model. In column generation, adding a variable to the primal corresponds to adding a constraint to the dual.

## 5. Optimality and termination

The first inequality comes from minimizing over a larger set. Every feasible TSP tour is still feasible for the restricted master, so its optimum bounds the TSP cost from below. If that very solution is a tour, the same cost is also an upper bound. Any cheaper tour would have been feasible for the master, contradicting the proven optimum. In a disconnected optimal solution, at least one violated cut was absent from the model. There are finitely many candidate subsets, so exact master solves cannot continue adding new cuts forever. Under a time limit, an incumbent and a lower bound can remain separated.

## 6. Nine-city validation

Read the left panel first. The solver found two cycles costing 28.19, which is a lower bound because these are the cheapest edges satisfying the degree equations. We added one cut per group. On the right, the orange edges join the two groups. The second master optimum is a single tour costing 34.99. We only needed two of the 501 candidate subsets. This is the assignment's worked example, and we used it to check the code before scaling up.

## 7. MTZ model

Switch to directed arcs. Every city has one incoming and one outgoing arc. We treat city 1 as the start and introduce an order variable for each other city. On a selected arc between two non-start cities, the inequality simplifies to the next city's order being at least one greater. Point around the triangle and add the three inequalities. The order variables cancel, leaving zero greater than or equal to three. Every disconnected subtour would leave the start city in another component, so a contradiction of this kind rules it out. The model uses a quadratic number of these inequalities and can be sent to HiGHS in one solve.

## 8. LP relaxation

Explain that dropping the integrality restriction may allow fractions and produces a lower bound. On a symmetric instance, split each undirected DFJ LP edge value into two directed arcs. This keeps both in-degree and out-degree at one and preserves the cost. Setting all the MTZ order variables to one works because each arc value is at most one half, so the left side of an order inequality is at most half of n. Thus the MTZ LP can admit more solutions, so its bound can be lower. In the example, MTZ's LP gives 631.39, and search raises the bound to 754.23. The 7.04% gap is relative to MTZ's tour costing 811.30. The value 773.64 is the optimum later certified by DFJ.

## 9. Benchmark protocol

We used 18 random instances, with three at each of six sizes. The generator used seed 42, rounded coordinates to four decimals, and used unrounded Euclidean lengths. Both methods used the same inputs, Colab environment, solver, and 600-second limit. We report the integer solve time for MTZ and the whole solve-and-cut loop for DFJ. The MTZ LP bound is recorded separately. For speed comparisons, use the original paired runs. The later Colab run added the detailed DFJ checkpoints and the TSPLIB check.

## 10. Scalability

Read the axes first. The horizontal axis is the number of cities, and the vertical axis is the mean runtime on a logarithmic scale. The mean includes timed-out runs, so a point near the 600-second line does not indicate a solved instance. At 20 cities, both methods proved all three optima, while DFJ averaged 0.076 seconds and MTZ 2.905 seconds. Then compare the endpoints. DFJ solved all three 100-city instances in a mean of about eight seconds. MTZ solved one of three at 75, its largest solved size, and timed out on all three at 100. Its largest size with all three optima proved was 30. These are measurements on our chosen suite and solver.

## 11. Iteration trace

The colors in the first two panels mark different connected components. On the first solve there are 13 cycles, and by solve 5 there are two. The ninth solution is one tour. Point to the bottom-left plot. The lower bound rises quickly at first and then tightens to 773.64. The bottom-right plot counts 49 cuts overall. The component count briefly rose between the fifth and sixth solve when the model found a different cycle cover. The cuts remain in the model, so the best lower bound can still increase even when an iteration produces more components. This gives a concrete trace of what the algorithm accomplished beyond a single runtime number.

## 12. TSPLIB result

TSPLIB uses nearest-integer Euclidean distances for eil51. The published optimum is 426, and both methods certified it. DFJ already had a master bound of 426 at solve 2, but the selected edges still formed four components. It took another solve to certify an actual tour at that cost. On this supplemental run, DFJ added seven cuts and took about 0.29 seconds, while MTZ took about 44.51 seconds. That is one standard instance alongside the random suite.

## 13. Conclusion

Return to the opening question. On this benchmark, generating a small number of violated cuts proved more optima within the same time limit. MTZ remains a compact formulation, while the LP comparison explains why compact size alone does not determine the effort to certify a tour. The three numbers to remember are 18 out of 18 proved random optima for DFJ, at most 49 cuts in any one of those runs, and the shared TSPLIB optimum of 426. Finish by distinguishing finding a tour from proving that no better one exists.

## If asked during the final minute

- **Why did DFJ take another solve at bound 426?** The incumbent still contained subtours. The lower bound alone did not supply a feasible tour of the same cost.
- **Why are some runtimes slightly over 600 seconds?** The recorded wall time can include model translation and solver bookkeeping around the solve limit.
- **Did this compare the two LP bounds empirically?** We measured the MTZ LP bound. The plotted DFJ trace comes from integer restricted masters. The ordering between the full DFJ and MTZ LP bounds is a theoretical result.
