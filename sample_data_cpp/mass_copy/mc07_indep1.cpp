#include <algorithm>
#include <vector>
#include <iostream>
#include <algorithm>
using namespace std;

int knapsack01(int capacity, const vector<int>& weights, const vector<int>& profits) {
    int items = static_cast<int>(weights.size());
    vector<vector<int>> table(items + 1, vector<int>(capacity + 1, 0));
    for (int item = 1; item <= items; ++item) {
        int wt = weights[item - 1];
        int val = profits[item - 1];
        for (int cap = 0; cap <= capacity; ++cap) {
            table[item][cap] = table[item - 1][cap];
            if (wt <= cap) {
                table[item][cap] = max(table[item][cap], table[item - 1][cap - wt] + val);
            }
        }
    }
    return table[items][capacity];
}

int main() {
    vector<int> w = {2, 3, 4, 5};
    vector<int> v = {3, 4, 5, 6};
    cout << "Max profit: " << knapsack01(5, w, v) << "\n";
    return 0;
}
