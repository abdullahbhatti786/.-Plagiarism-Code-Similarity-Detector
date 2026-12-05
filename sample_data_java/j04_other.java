package edu.ds.math;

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
