# Graphs and Shortest Paths

### p-bfs-unweighted
Breadth-first search explores vertices in non-decreasing order of edge count from the source, so it computes exact shortest paths in $O(V + E)$ on unweighted graphs.
follows: p-big-o-vs-theta
source: CLRS Ch. 20
seen: 2026-12-08-graphs-and-dp

### p-dijkstra-nonnegative
Dijkstra's algorithm requires all edge weights to be non-negative; once a vertex is popped from the priority queue its distance is finalized, so a later negative edge can create a shorter path that Dijkstra never re-relaxes.
follows: p-bfs-unweighted
source: CLRS Ch. 22
seen: 2026-12-08-graphs-and-dp

### p-bellman-ford
Bellman-Ford relaxes all edges $|V| - 1$ times in $O(VE)$ time, handling negative edge weights and detecting reachable negative-weight cycles on a $|V|$-th pass.
follows: p-dijkstra-nonnegative
source: CLRS Ch. 22
seen: 2026-12-08-graphs-and-dp
