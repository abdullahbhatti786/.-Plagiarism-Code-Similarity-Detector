#include <queue>
#include <vector>
#include <iostream>
using namespace std;

vector<int> dijkstraDist(int nodes, const vector<vector<pair<int, int>>>& edges, int origin) {
    const int MAX_DIST = 1'000'000'000;
    vector<int> best(nodes, MAX_DIST);
    priority_queue<pair<int, int>, vector<pair<int, int>>, greater<pair<int, int>>> heap;
    best[origin] = 0;
    heap.push({0, origin});

    while (!heap.empty()) {
        auto cur = heap.top();
        heap.pop();
        int curDist = cur.first;
        int node = cur.second;
        if (curDist > best[node]) {
            continue;
        }
        for (size_t i = 0; i < edges[node].size(); ++i) {
            int nxt = edges[node][i].first;
            int cost = edges[node][i].second;
            if (best[node] + cost < best[nxt]) {
                best[nxt] = best[node] + cost;
                heap.push({best[nxt], nxt});
            }
        }
    }
    return best;
}

int main() {
    vector<vector<pair<int, int>>> g(4);
    g[0].push_back({1, 5});
    g[1].push_back({2, 3});
    g[0].push_back({2, 12});
    g[2].push_back({3, 2});
    vector<int> ans = dijkstraDist(4, g, 0);
    for (int val : ans) {
        cout << val << " ";
    }
    cout << "\n";
    return 0;
}
