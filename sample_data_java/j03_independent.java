package edu.ds.graphs;

import java.util.*;

public class j03_independent {
    public static Map<Integer, Integer> bfsDistances(List<List<Integer>> graph, int start) {
        Map<Integer, Integer> dist = new HashMap<>();
        Queue<Integer> queue = new ArrayDeque<>();
        dist.put(start, 0);
        queue.add(start);

        while (!queue.isEmpty()) {
            int u = queue.poll();
            int base = dist.get(u);
            for (int v : graph.get(u)) {
                if (!dist.containsKey(v)) {
                    dist.put(v, base + 1);
                    queue.add(v);
                }
            }
        }
        return dist;
    }

    public static void main(String[] args) {
        System.out.println("BFS utility ready");
    }
}
