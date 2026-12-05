"""Graph representation and connected-component clustering (DFS and BFS).

Models student submissions as nodes and high-similarity pairs as weighted
undirected edges. Finds plagiarism groups ("rings") using hand-written
iterative Depth-First Search (stack) and Breadth-First Search (queue).
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Iterable

import config
from engine.scoring import PairResult


class Graph:
    """Undirected weighted graph stored as an adjacency list.

    Why: Student similarity networks are sparse (most pairs are unrelated), so
    an adjacency list uses O(V + E) space instead of O(V^2).
    Time complexity: O(1) per node/edge insertion (amortized).
    """

    def __init__(self, nodes: Iterable[str] = ()) -> None:
        """Initialize an empty or pre-populated adjacency-list graph.

        Why: Registers optional isolated nodes up front before adding edges.
        Time complexity: O(V) where V is the number of initial nodes.
        """
        self.adj: dict[str, list[tuple[str, float]]] = {}
        for node in nodes:
            self.add_node(node)

    def add_node(self, u: str) -> None:
        """Ensure node u exists in the adjacency list.

        Why: Allows isolated submissions (no edges above threshold) to be stored
        cleanly in the graph without KeyError during traversal.
        Time complexity: O(1).
        """
        if u not in self.adj:
            self.adj[u] = []

    def add_edge(self, u: str, v: str, weight: float) -> None:
        """Add an undirected weighted edge between u and v.

        Why: Similarity is symmetric between submission u and submission v.
        Time complexity: O(deg(u) + deg(v)) to avoid duplicate edges, typically O(1).
        """
        if u == v:
            return
        self.add_node(u)
        self.add_node(v)

        # Update weight if edge already exists; otherwise append to both adjacency lists
        for idx, (nbr, _) in enumerate(self.adj[u]):
            if nbr == v:
                self.adj[u][idx] = (v, weight)
                break
        else:
            self.adj[u].append((v, weight))

        for idx, (nbr, _) in enumerate(self.adj[v]):
            if nbr == u:
                self.adj[v][idx] = (u, weight)
                break
        else:
            self.adj[v].append((u, weight))

    def neighbors(self, u: str) -> list[tuple[str, float]]:
        """Return (neighbor, weight) pairs adjacent to node u.

        Why: Encapsulates adjacency list lookup for traversal algorithms.
        Time complexity: O(1).
        """
        return self.adj.get(u, [])


def connected_components_dfs(graph: Graph) -> list[list[str]]:
    """Find all connected components using iterative DFS with an explicit stack.

    Why: Recursion in Python hits RecursionError around depth 1000 on large
    chains; an explicit list-based stack avoids stack overflow while running in
    linear O(V + E) time.
    Time complexity: O(V + E) where V is nodes and E is edges.
    """
    visited: set[str] = set()
    components: list[list[str]] = []

    for start in sorted(graph.adj.keys()):
        if start in visited:
            continue

        component: list[str] = []
        stack: list[str] = [start]
        visited.add(start)

        while stack:
            current = stack.pop()
            component.append(current)
            for neighbor, _ in graph.adj[current]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    stack.append(neighbor)

        component.sort()
        components.append(component)

    return components


def connected_components_bfs(graph: Graph) -> list[list[str]]:
    """Find all connected components using BFS with a FIFO collections.deque.

    Why: Explores nodes level-by-level from each unvisited root and verifies
    equivalence with DFS connected components in O(V + E) time.
    Time complexity: O(V + E) where V is nodes and E is edges.
    """
    visited: set[str] = set()
    components: list[list[str]] = []

    for start in sorted(graph.adj.keys()):
        if start in visited:
            continue

        component: list[str] = []
        queue: deque[str] = deque([start])
        visited.add(start)

        while queue:
            current = queue.popleft()
            component.append(current)
            for neighbor, _ in graph.adj[current]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(neighbor)

        component.sort()
        components.append(component)

    return components


@dataclass
class PlagiarismGroup:
    """A connected component of >= 2 submissions linked above the threshold.

    Why: Summarizes a suspected copying ring with member IDs, edge details,
    and aggregate similarity metrics for CLI and web visualization.
    Time complexity: O(1) construction.
    """

    group_id: int
    members: list[str]
    size: int
    avg_score: float
    max_score: float
    risk: str
    strongest_pair: tuple[str, str]
    edges: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Serialize this PlagiarismGroup to a JSON-compatible dictionary.

        Why: Used when saving scan results and serving live API updates.
        Time complexity: O(M + E) for M members and E edges.
        """
        return {
            "group_id": self.group_id,
            "members": list(self.members),
            "size": self.size,
            "avg_score": self.avg_score,
            "max_score": self.max_score,
            "risk": self.risk,
            "strongest_pair": list(self.strongest_pair),
            "edges": list(self.edges),
        }


def build_similarity_graph(
    file_ids: Iterable[str],
    pair_results: Iterable[PairResult],
    threshold: float = config.THRESHOLD,
) -> Graph:
    """Construct a similarity Graph with edges for pairs scoring >= threshold.

    Why: Separates graph construction from clustering so live threshold sliders
    can rebuild groups instantly without re-running tokenization or LCS.
    Time complexity: O(V + P) where V is files and P is scored pairs.
    """
    graph = Graph(file_ids)
    for pair in pair_results:
        if pair.risk == "Not enough data":
            continue
        if pair.final_score >= threshold:
            graph.add_edge(pair.file_a, pair.file_b, pair.final_score)
    return graph


def find_plagiarism_groups(
    file_ids: Iterable[str],
    pair_results: list[PairResult],
    threshold: float = config.THRESHOLD,
    algorithm: str = "dfs",
) -> list[PlagiarismGroup]:
    """Identify plagiarism groups (connected components of size >= 2).

    Why: Isolated submissions (component size == 1) have no edges above threshold
    and are excluded so only connected clusters are reported as groups.
    Time complexity: O(V + E + G log G) where G is the number of groups.
    """
    graph = build_similarity_graph(file_ids, pair_results, threshold=threshold)
    if algorithm.lower() == "bfs":
        components = connected_components_bfs(graph)
    else:
        components = connected_components_dfs(graph)

    # Index internal edges by sorted member pair for fast group statistics
    edge_lookup: dict[tuple[str, str], PairResult] = {}
    for pair in pair_results:
        if pair.risk != "Not enough data" and pair.final_score >= threshold:
            key = tuple(sorted((pair.file_a, pair.file_b)))
            edge_lookup[key] = pair

    groups: list[PlagiarismGroup] = []
    for comp in components:
        if len(comp) < 2:
            continue

        member_set = set(comp)
        internal_edges: list[dict] = []
        scores: list[float] = []
        best_score = -1.0
        strongest = (comp[0], comp[1])

        for i in range(len(comp)):
            for j in range(i + 1, len(comp)):
                u, v = comp[i], comp[j]
                if u not in member_set or v not in member_set:
                    continue
                pair = edge_lookup.get((u, v))
                if pair is not None:
                    scores.append(pair.final_score)
                    internal_edges.append(
                        {
                            "source": pair.file_a,
                            "target": pair.file_b,
                            "score": pair.final_score,
                            "risk": pair.risk,
                        }
                    )
                    if pair.final_score > best_score:
                        best_score = pair.final_score
                        strongest = (pair.file_a, pair.file_b)

        avg_score = round(sum(scores) / len(scores), 1) if scores else 0.0
        max_score = round(max(scores), 1) if scores else 0.0
        groups.append(
            PlagiarismGroup(
                group_id=0,  # Assigned after sorting
                members=comp,
                size=len(comp),
                avg_score=avg_score,
                max_score=max_score,
                risk=config.get_risk_level(max_score),
                strongest_pair=strongest,
                edges=internal_edges,
            )
        )

    groups.sort(key=lambda g: (-g.max_score, -g.avg_score, -g.size, g.members[0]))
    for idx, grp in enumerate(groups, start=1):
        grp.group_id = idx

    return groups
