"""Generate synthetic Java similarity test dataset (stdlib only)."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

FILES: dict[str, str] = {
    "j01_copied_a.java": """package edu.ds.trees;

import java.util.ArrayList;
import java.util.List;

public class j01_copied_a {
    static class Node {
        int key;
        Node left;
        Node right;
        Node(int key) {
            this.key = key;
        }
    }

    private Node root;

    public void insert(int key) {
        root = insertRec(root, key);
    }

    private Node insertRec(Node node, int key) {
        if (node == null) {
            return new Node(key);
        }
        if (key < node.key) {
            node.left = insertRec(node.left, key);
        } else if (key > node.key) {
            node.right = insertRec(node.right, key);
        }
        return node;
    }

    public boolean contains(int key) {
        Node cur = root;
        while (cur != null) {
            if (key == cur.key) {
                return true;
            }
            cur = key < cur.key ? cur.left : cur.right;
        }
        return false;
    }

    public List<Integer> inorder() {
        List<Integer> out = new ArrayList<>();
        traverse(root, out);
        return out;
    }

    private void traverse(Node node, List<Integer> out) {
        if (node == null) return;
        traverse(node.left, out);
        out.add(node.key);
        traverse(node.right, out);
    }
}
""",
    "j02_copied_b.java": """package org.lab.bst;

import java.util.List;
import java.util.ArrayList;

public class j02_copied_b {
    static class TreeNode {
        int val;
        TreeNode l;
        TreeNode r;
        TreeNode(int v) {
            this.val = v;
        }
    }

    private TreeNode head;

    public void add(int v) {
        head = putNode(head, v);
    }

    private TreeNode putNode(TreeNode n, int v) {
        if (n == null) {
            return new TreeNode(v);
        }
        if (v < n.val) {
            n.l = putNode(n.l, v);
        } else if (v > n.val) {
            n.r = putNode(n.r, v);
        }
        return n;
    }

    public boolean exists(int v) {
        TreeNode ptr = head;
        while (ptr != null) {
            if (v == ptr.val) {
                return true;
            }
            ptr = v < ptr.val ? ptr.l : ptr.r;
        }
        return false;
    }

    public List<Integer> sortedValues() {
        List<Integer> res = new ArrayList<>();
        walkInorder(head, res);
        return res;
    }

    private void walkInorder(TreeNode n, List<Integer> res) {
        if (n == null) return;
        walkInorder(n.l, res);
        res.add(n.val);
        walkInorder(n.r, res);
    }
}
""",
    "j03_independent.java": """package edu.ds.graphs;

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
""",
    "j04_other.java": """package edu.ds.math;

public class j04_other {
    public static int[][] multiplyMatrices(int[][] left, int[][] right) {
        int rows = left.length;
        int cols = right[0].length;
        int inner = right.length;
        int[][] product = new int[rows][cols];

        for (int r = 0; r < rows; r++) {
            for (int k = 0; k < inner; k++) {
                int factor = left[r][k];
                for (int c = 0; c < cols; c++) {
                    product[r][c] += factor * right[k][c];
                }
            }
        }
        return product;
    }

    public static int[][] transpose(int[][] matrix) {
        int r = matrix.length;
        int c = matrix[0].length;
        int[][] copy = new int[c][r];
        for (int i = 0; i < r; i++) {
            for (int j = 0; j < c; j++) {
                copy[j][i] = matrix[i][j];
            }
        }
        return copy;
    }
}
""",
    "template.java": """package edu.ds.starter;

import java.util.List;

public class template {
    public static int sumItems(List<Integer> items) {
        int total = 0;
        for (int x : items) {
            total += x;
        }
        return total;
    }

    public static void printSummary(String tag, int value) {
        System.out.println(tag + ": " + value);
    }
}
""",
    "j05_reordered.java": """package edu.ds.alt;

import java.util.ArrayList;
import java.util.List;

public class j05_reordered {
    static class Node {
        int key;
        Node left;
        Node right;
        Node(int key) {
            this.key = key;
        }
    }

    private Node root;

    public List<Integer> inorder() {
        List<Integer> out = new ArrayList<>();
        traverse(root, out);
        return out;
    }

    private void traverse(Node node, List<Integer> out) {
        if (node == null) return;
        traverse(node.left, out);
        out.add(node.key);
        traverse(node.right, out);
    }

    public boolean contains(int key) {
        Node cur = root;
        int steps = 0;
        while (cur != null) {
            steps++;
            if (key == cur.key) {
                return true;
            }
            cur = key < cur.key ? cur.left : cur.right;
        }
        return false;
    }

    public void insert(int key) {
        root = insertRec(root, key);
    }

    private Node insertRec(Node node, int key) {
        if (node == null) {
            return new Node(key);
        }
        if (key < node.key) {
            node.left = insertRec(node.left, key);
        } else if (key > node.key) {
            node.right = insertRec(node.right, key);
        }
        return node;
    }
}
""",
    "j06_dijkstra.java": """package edu.ds.paths;

import java.util.Arrays;
import java.util.PriorityQueue;

public class j06_dijkstra {
    public static int[] shortestPath(int n, int[][][] adj, int source) {
        int[] dist = new int[n];
        Arrays.fill(dist, Integer.MAX_VALUE);
        dist[source] = 0;
        PriorityQueue<int[]> pq = new PriorityQueue<>((a, b) -> Integer.compare(a[0], b[0]));
        pq.offer(new int[]{0, source});

        while (!pq.isEmpty()) {
            int[] cur = pq.poll();
            int d = cur[0];
            int u = cur[1];
            if (d > dist[u]) continue;
            for (int[] edge : adj[u]) {
                int v = edge[0];
                int w = edge[1];
                if (dist[u] + w < dist[v]) {
                    dist[v] = dist[u] + w;
                    pq.offer(new int[]{dist[v], v});
                }
            }
        }
        return dist;
    }
}
""",
    "j07_template_only.java": """package edu.ds.starter;

import java.util.List;

public class j07_template_only {
    public static int sumItems(List<Integer> values) {
        int acc = 0;
        for (int v : values) {
            acc += v;
        }
        return acc;
    }

    public static void printSummary(String label, int val) {
        System.out.println(label + ": " + val);
    }
}
""",
    "j08_short.java": """public class j08_short {
    public static void main(String[] args) {
        System.out.println(42);
    }
}
""",
}


def generate() -> None:
    for fname, content in FILES.items():
        (BASE_DIR / fname).write_text(content, encoding="utf-8")


if __name__ == "__main__":
    generate()
    print(f"Generated {len(FILES)} files in {BASE_DIR}")
