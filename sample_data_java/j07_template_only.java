package edu.ds.starter;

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
