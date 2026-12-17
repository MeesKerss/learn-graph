# Lesson: Graphs and Dynamic Programming

- Date: 2026-12-08
- Slug: 2026-12-08-graphs-and-dp
- Status: closed

## Goal

Master BFS/Dijkstra preconditions and bottom-up DP table construction.

## Questions

| # | Kind | Node | Question | Answer | Conf | Verdict | Read of the thinking |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Retest | `p-big-o-vs-theta` | Tight bound check | Exact | 95% | correct | Fast recall. |
| 2 | Retest | `p-master-theorem` | Solve $T(n) = 3T(n/2) + n^2$ | $\Theta(n^2)$ | 90% | correct | Solid transfer. |
| 3 | Check | `p-bfs-unweighted` | Why does BFS give shortest paths on unweighted graphs? | FIFO queue expands by distance layer | 85% | correct | Exact invariant. |
| 4 | Check | `p-dijkstra-nonnegative` | Does Dijkstra work on DAGs with negative edges? | Said yes since no negative cycles | 85% | wrong | High-confidence misconception; queue 3-node counterexample next session. |
| 5 | Check | `p-dp-substructure` | Identify overlapping subproblems in rod cutting | Exact | 80% | correct | Solid. |
| 6 | Check | `p-dp-table-order` | Fill 2x3 knapsack table | Skipped row 0 init initially | 60% | partial | Minor boundary slip. |

## Next

Repair `p-dijkstra-nonnegative` with a 3-node triangle counterexample, then start `greedy-algorithms`.
