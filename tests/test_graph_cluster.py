"""Unit tests for engine.graph_cluster."""

import random

from engine.graph_cluster import (
    Graph,
    connected_components_bfs,
    connected_components_dfs,
    find_plagiarism_groups,
)
from engine.scoring import PairResult


def test_dfs_and_bfs_match_on_100_random_graphs():
    rng = random.Random(2026)
    for _ in range(100):
        n = rng.randint(2, 30)
        nodes = [f"s{i:02d}" for i in range(n)]
        g = Graph(nodes)
        edge_prob = rng.uniform(0.05, 0.35)
        for i in range(n):
            for j in range(i + 1, n):
                if rng.random() < edge_prob:
                    g.add_edge(nodes[i], nodes[j], rng.uniform(55.0, 99.0))

        dfs_comps = sorted(connected_components_dfs(g))
        bfs_comps = sorted(connected_components_bfs(g))
        assert dfs_comps == bfs_comps


def test_isolated_nodes_are_not_groups():
    file_ids = ["s01", "s02", "s03", "s04"]
    pairs = [
        PairResult("s01", "s02", 90.0, 85.0, 88.0, "High", 12, 3, 5),
        PairResult("s03", "s04", 20.0, 15.0, 18.0, "None", 0, 0, 0),
    ]
    groups = find_plagiarism_groups(file_ids, pairs, threshold=55)
    assert len(groups) == 1
    assert groups[0].members == ["s01", "s02"]
    assert groups[0].size == 2
    assert groups[0].max_score == 88.0
    assert groups[0].avg_score == 88.0


def test_transitive_chain_forms_one_group_and_respects_threshold():
    file_ids = ["a", "b", "c", "d"]
    pairs = [
        PairResult("a", "b", 80.0, 80.0, 80.0, "High", 10, 2, 4),
        PairResult("b", "c", 60.0, 60.0, 60.0, "Medium", 6, 1, 2),
        PairResult("c", "d", 40.0, 40.0, 40.0, "Low", 3, 1, 0),
    ]
    groups_55 = find_plagiarism_groups(file_ids, pairs, threshold=55)
    assert [g.members for g in groups_55] == [["a", "b", "c"]]
    assert groups_55[0].max_score == 80.0
    assert groups_55[0].avg_score == 70.0

    groups_75 = find_plagiarism_groups(file_ids, pairs, threshold=75)
    assert [g.members for g in groups_75] == [["a", "b"]]
