# Dynamic Programming

### p-dp-substructure
Dynamic programming applies when an optimal solution composes optimal solutions to overlapping subproblems, avoiding exponential recomputation by storing subproblem values.
follows: p-big-o-vs-theta
source: CLRS Ch. 14
seen: 2026-12-08-graphs-and-dp

### p-dp-table-order
Bottom-up DP fills table entries in topological dependency order starting from explicit boundary values so every subproblem referenced on the right-hand side is already computed.
follows: p-dp-substructure
source: CLRS Ch. 14
seen: 2026-12-08-graphs-and-dp
