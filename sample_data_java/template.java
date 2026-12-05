package edu.ds.starter;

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
