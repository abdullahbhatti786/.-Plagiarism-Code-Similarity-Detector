#include <iostream>
#include <vector>
using namespace std;

int rootOf(vector<int>& dsu, int x) {
    while (dsu[x] != x) {
        dsu[x] = dsu[dsu[x]];
        x = dsu[x];
    }
    return x;
}

bool joinNodes(vector<int>& dsu, vector<int>& depth, int a, int b) {
    int ra = rootOf(dsu, a);
    int rb = rootOf(dsu, b);
    if (ra == rb) return false;
    if (depth[ra] < depth[rb]) {
        dsu[ra] = rb;
    } else if (depth[ra] > depth[rb]) {
        dsu[rb] = ra;
    } else {
        dsu[rb] = ra;
        depth[ra]++;
    }
    return true;
}

void floydWarshall(int n, vector<vector<int>>& dist) {
    for (int k = 0; k < n; ++k) {
        for (int i = 0; i < n; ++i) {
            for (int j = 0; j < n; ++j) {
                if (dist[i][k] + dist[k][j] < dist[i][j]) {
                    dist[i][j] = dist[i][k] + dist[k][j];
                }
            }
        }
    }
}

int countReachable(int n, const vector<vector<int>>& dist, int limit) {
    int reach = 0;
    for (int u = 0; u < n; ++u) {
        for (int v = 0; v < n; ++v) {
            if (u != v && dist[u][v] <= limit) {
                reach++;
            }
        }
    }
    return reach;
}
