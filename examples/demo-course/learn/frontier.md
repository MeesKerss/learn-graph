# Frontier

Last rewritten: 2026-12-10.

Per strand (floor / ceiling / misconceptions):
- `asymptotic-analysis`:
  - Floor: Big-O vs Theta definitions and Master Theorem cases (`p-big-o-vs-theta`, `p-master-theorem`, solid).
  - Ceiling: Tight amortized bounds via potential method (`p-amortized-potential`, shaky).
  - Misconceptions: None open.
- `graphs-shortest-paths`:
  - Floor: BFS shortest paths on unweighted graphs (`p-bfs-unweighted`, solid).
  - Ceiling: Negative-edge behavior in Dijkstra vs Bellman-Ford (`p-dijkstra-nonnegative`, misconception open).
  - Misconceptions: Assumed Dijkstra works with negative edges as long as there are no negative cycles.
- `dynamic-programming`:
  - Floor: Recognizing overlapping subproblems and writing basic memoized recurrences (`p-dp-substructure`, solid).
  - Ceiling: Setting boundary conditions and table iteration order (`p-dp-table-order`, shaky).
  - Misconceptions: None open.
- `greedy-algorithms`:
  - Floor: None measured yet beyond initial probe.
  - Ceiling: Exchange argument proofs and counterexamples (`p-greedy-exchange`, not yet engaged).
  - Misconceptions: None observed.

Retest queue:
- `p-dijkstra-nonnegative` (due next session: high-confidence miss claiming Dijkstra handles negative edges without negative cycles).
- `p-dp-table-order` (due next session: skipped boundary initialization once).

Suggested next session: Repair `p-dijkstra-nonnegative` with a 3-node counterexample, then `learn greedy-algorithms`.
