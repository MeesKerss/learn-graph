# Asymptotic Analysis

### p-big-o-vs-theta
$f(n) = O(g(n))$ gives an asymptotic upper bound, whereas $f(n) = \Theta(g(n))$ gives both an upper and lower bound (tight growth rate).
source: CLRS Ch. 3
seen: 2026-12-06-asymptotic-analysis, 2026-12-08-graphs-and-dp

### p-master-theorem
For $T(n) = a T(n/b) + f(n)$ with $a \ge 1, b > 1$, comparing $f(n)$ against $n^{\log_b a}$ determines whether leaf work, root work, or balanced per-level work dominates.
follows: p-big-o-vs-theta
source: CLRS Ch. 4
seen: 2026-12-06-asymptotic-analysis, 2026-12-08-graphs-and-dp

### p-amortized-potential
The potential method proves amortized cost $\hat{c}_i = c_i + \Phi(D_i) - \Phi(D_{i-1})$ bounds total actual cost whenever $\Phi(D_n) \ge \Phi(D_0)$.
follows: p-big-o-vs-theta
source: CLRS Ch. 16
seen: 2026-12-06-asymptotic-analysis
