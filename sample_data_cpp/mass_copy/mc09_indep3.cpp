#include <utility>
#include <queue>
#include <vector>
#include <iostream>
#include <queue>
#include <utility>
using namespace std;

vector<int> shortestPaths(int n, const vector<vector<pair<int, int>>>& adj, int src) {
    const int INF = 1'000'000'000;
    vector<int> dist(n, INF);
    priority_queue<pair<int, int>, vector<pair<int, int>>, greater<pair<int, int>>> pq;
    dist[src] = 0;
    pq.push({0, src});

    while (!pq.empty()) {
        auto top = pq.top();
        pq.pop();
        int d = top.first;
        int u = top.second;
        if (d > dist[u]) {
            continue;
        }
        for (size_t idx = 0; idx < adj[u].size(); ++idx) {
            int v = adj[u][idx].first;
            int w = adj[u][idx].second;
            if (dist[u] + w < dist[v]) {
                dist[v] = dist[u] + w;
                pq.push({dist[v], v});
            }
        }
    }
    return dist;
}

int main() {
    vector<vector<pair<int, int>>> graph(4);
    graph[0].push_back({1, 5});
    graph[1].push_back({2, 3});
    graph[0].push_back({2, 12});
    graph[2].push_back({3, 2});
    vector<int> res = shortestPaths(4, graph, 0);
    for (int d : res) {
        cout << d << " ";
    }
    cout << "\n";
    return 0;
}
