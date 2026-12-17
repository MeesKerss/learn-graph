# Lesson: Asymptotic Analysis

- Date: 2026-12-06
- Slug: 2026-12-06-asymptotic-analysis
- Status: closed

## Goal

Classify Big-O vs Theta bounds and solve divide-and-conquer recurrences using the Master Theorem by hand.

## Questions

| # | Kind | Node | Question | Answer | Conf | Verdict | Read of the thinking |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Check | `p-big-o-vs-theta` | Why is $n = O(n^2)$ true while $n = \Theta(n^2)$ is false? | Upper bound holds, lower bound fails | 90% | correct | Clear distinction between upper and tight bounds. |
| 2 | Check | `p-master-theorem` | Solve $T(n) = 2T(n/2) + n$ and $T(n) = 4T(n/2) + n$ | $\Theta(n \log n)$ and $\Theta(n^2)$ | 85% | correct | Accurately compared $f(n)$ with $n^{\log_b a}$. |
| 3 | Check | `p-amortized-potential` | Potential function for doubling array | $\Phi = 2n - m$ after hint | 50% | partial | Needed level-1 hint on boundary condition $\Phi \ge 0$. |

## Next

Retest `p-master-theorem`, then move to `graphs-shortest-paths` and `dynamic-programming`.
