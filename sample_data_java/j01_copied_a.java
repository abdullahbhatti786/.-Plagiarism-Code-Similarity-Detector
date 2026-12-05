package edu.ds.trees;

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
