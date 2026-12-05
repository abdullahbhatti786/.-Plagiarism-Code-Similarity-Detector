package org.lab.bst;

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
