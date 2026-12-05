#include <iostream>
#include <vector>
using namespace std;

int findRoot(vector<int>& parent, int node) {
    while (parent[node] != node) {
        parent[node] = parent[parent[node]];
        node = parent[node];
    }
    return node;
}

bool uniteSets(vector<int>& parent, vector<int>& rankArr, int u, int v) {
    int ru = findRoot(parent, u);
    int rv = findRoot(parent, v);
    if (ru == rv) return false;
    if (rankArr[ru] < rankArr[rv]) {
        parent[ru] = rv;
    } else if (rankArr[ru] > rankArr[rv]) {
        parent[rv] = ru;
    } else {
        parent[rv] = ru;
        rankArr[ru]++;
    }
    return true;
}

int sieveCount(int limit) {
    vector<bool> prime(limit + 1, true);
    int total = 0;
    for (int p = 2; p <= limit; ++p) {
        if (!prime[p]) continue;
        total++;
        for (int mult = p * 2; mult <= limit; mult += p) {
            prime[mult] = false;
        }
    }
    return total;
}
