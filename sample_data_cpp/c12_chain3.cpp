#include <iostream>
#include <vector>
using namespace std;

void allPairsDist(int nodes, vector<vector<int>>& mat) {
    for (int mid = 0; mid < nodes; ++mid) {
        for (int src = 0; src < nodes; ++src) {
            for (int dst = 0; dst < nodes; ++dst) {
                if (mat[src][mid] + mat[mid][dst] < mat[src][dst]) {
                    mat[src][dst] = mat[src][mid] + mat[mid][dst];
                }
            }
        }
    }
}

int countPairsWithin(int nodes, const vector<vector<int>>& mat, int cap) {
    int cnt = 0;
    for (int s = 0; s < nodes; ++s) {
        for (int d = 0; d < nodes; ++d) {
            if (s != d && mat[s][d] <= cap) {
                cnt++;
            }
        }
    }
    return cnt;
}

long long modPower(long long base, long long exp, long long mod) {
    long long res = 1 % mod;
    base %= mod;
    while (exp > 0) {
        if (exp & 1) res = (res * base) % mod;
        base = (base * base) % mod;
        exp >>= 1;
    }
    return res;
}
