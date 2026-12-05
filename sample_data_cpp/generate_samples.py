"""Generate synthetic C++ similarity test dataset (stdlib only)."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

FILES: dict[str, str] = {
    "template.cpp": """#include <iostream>
#include <vector>
using namespace std;

vector<int> readNumbers(int count) {
    vector<int> data(count);
    for (int idx = 0; idx < count; ++idx) {
        cin >> data[idx];
    }
    return data;
}

void printAnswer(const string& label, int value) {
    cout << label << ": " << value << "\\n";
}
""",
    "c01_ali.cpp": """#include <iostream>
#include <vector>
using namespace std;

// Merge two sorted subarrays in place
void mergeRange(vector<int>& arr, int left, int mid, int right) {
    vector<int> temp;
    int i = left;
    int j = mid + 1;
    while (i <= mid && j <= right) {
        if (arr[i] <= arr[j]) {
            temp.push_back(arr[i++]);
        } else {
            temp.push_back(arr[j++]);
        }
    }
    while (i <= mid) {
        temp.push_back(arr[i++]);
    }
    while (j <= right) {
        temp.push_back(arr[j++]);
    }
    for (int k = 0; k < static_cast<int>(temp.size()); ++k) {
        arr[left + k] = temp[k];
    }
}

void mergeSort(vector<int>& arr, int left, int right) {
    if (left >= right) {
        return;
    }
    int mid = left + (right - left) / 2;
    mergeSort(arr, left, mid);
    mergeSort(arr, mid + 1, right);
    mergeRange(arr, left, mid, right);
}

int binarySearch(const vector<int>& arr, int target) {
    int low = 0;
    int high = static_cast<int>(arr.size()) - 1;
    while (low <= high) {
        int mid = low + (high - low) / 2;
        if (arr[mid] == target) {
            return mid;
        }
        if (arr[mid] < target) {
            low = mid + 1;
        } else {
            high = mid - 1;
        }
    }
    return -1;
}

int main() {
    vector<int> nums = {18, 4, 29, 7, 15, 2, 11};
    mergeSort(nums, 0, static_cast<int>(nums.size()) - 1);
    cout << binarySearch(nums, 15) << "\\n";
    return 0;
}
""",
    "c02_sara.cpp": """#include <vector>
#include <iostream>
using namespace std;

/* Rewritten identifiers and comments from Ali's sorting module */
void combineParts(vector<int>& items, int start, int pivot, int finish) {
    vector<int> scratch;
    int ptrA = start;
    int ptrB = pivot + 1;
    while (ptrA <= pivot && ptrB <= finish) {
        if (items[ptrA] <= items[ptrB]) {
            scratch.push_back(items[ptrA++]);
        } else {
            scratch.push_back(items[ptrB++]);
        }
    }
    while (ptrA <= pivot) {
        scratch.push_back(items[ptrA++]);
    }
    while (ptrB <= finish) {
        scratch.push_back(items[ptrB++]);
    }
    for (int idx = 0; idx < static_cast<int>(scratch.size()); ++idx) {
        items[start + idx] = scratch[idx];
    }
}

void sortSlice(vector<int>& items, int start, int finish) {
    if (start >= finish) {
        return;
    }
    int pivot = start + (finish - start) / 2;
    sortSlice(items, start, pivot);
    sortSlice(items, pivot + 1, finish);
    combineParts(items, start, pivot, finish);
}

int lookupValue(const vector<int>& items, int key) {
    int lo = 0;
    int hi = static_cast<int>(items.size()) - 1;
    while (lo <= hi) {
        int mid = lo + (hi - lo) / 2;
        if (items[mid] == key) {
            return mid;
        }
        if (items[mid] < key) {
            lo = mid + 1;
        } else {
            hi = mid - 1;
        }
    }
    return -1;
}

int main() {
    vector<int> values = {18, 4, 29, 7, 15, 2, 11};
    sortSlice(values, 0, static_cast<int>(values.size()) - 1);
    cout << lookupValue(values, 15) << "\\n";
    return 0;
}
""",
    "c03_hamza.cc": """#include <iostream>
#include <vector>
using namespace std;

vector<int> readNumbers(int count) {
    vector<int> data(count);
    for (int idx = 0; idx < count; ++idx) {
        cin >> data[idx];
    }
    return data;
}

void printAnswer(const string& label, int value) {
    cout << label << ": " << value << "\\n";
}

void mergeRange(vector<int>& seq, int l, int m, int r) {
    vector<int> buf;
    int p = l;
    int q = m + 1;
    while (p <= m && q <= r) {
        if (seq[p] <= seq[q]) {
            buf.push_back(seq[p++]);
        } else {
            buf.push_back(seq[q++]);
        }
    }
    while (p <= m) {
        buf.push_back(seq[p++]);
    }
    while (q <= r) {
        buf.push_back(seq[q++]);
    }
    for (int t = 0; t < static_cast<int>(buf.size()); ++t) {
        seq[l + t] = buf[t];
    }
}

void mergeSort(vector<int>& seq, int l, int r) {
    if (l >= r) return;
    int m = l + (r - l) / 2;
    mergeSort(seq, l, m);
    mergeSort(seq, m + 1, r);
    mergeRange(seq, l, m, r);
}

int binarySearch(const vector<int>& seq, int wanted) {
    int left = 0;
    int right = static_cast<int>(seq.size()) - 1;
    while (left <= right) {
        int center = left + (right - left) / 2;
        if (seq[center] == wanted) return center;
        if (seq[center] < wanted) left = center + 1;
        else right = center - 1;
    }
    return -1;
}

int main() {
    vector<int> listA = {18, 4, 29, 7, 15, 2, 11};
    mergeSort(listA, 0, static_cast<int>(listA.size()) - 1);
    printAnswer("Index", binarySearch(listA, 15));
    return 0;
}
""",
    "c04_noor.cpp": """#include <iostream>
#include <vector>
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
    cout << "\\n";
    return 0;
}
""",
    "c05_usman.cpp": """#include <queue>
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
    cout << "\\n";
    return 0;
}
""",
    "c06_ayesha.cpp": """#include <iostream>
#include <vector>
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
    cout << "Max profit: " << knapsack01(5, w, v) << "\\n";
    return 0;
}
""",
    "c07_bilal.cpp": """#include <iostream>
#include <stack>
#include <string>
using namespace std;

bool bracketsBalanced(const string& expr) {
    stack<char> st;
    for (char ch : expr) {
        if (ch == '(' || ch == '[' || ch == '{') {
            st.push(ch);
        } else if (ch == ')' || ch == ']' || ch == '}') {
            if (st.empty()) {
                return false;
            }
            char open = st.top();
            st.pop();
            if ((ch == ')' && open != '(') ||
                (ch == ']' && open != '[') ||
                (ch == '}' && open != '{')) {
                return false;
            }
        }
    }
    return st.empty();
}

int evalPostfix(const string& expr) {
    stack<int> nums;
    for (char ch : expr) {
        if (ch >= '0' && ch <= '9') {
            nums.push(ch - '0');
        } else if (ch == '+' || ch == '-' || ch == '*') {
            int rhs = nums.top(); nums.pop();
            int lhs = nums.top(); nums.pop();
            if (ch == '+') nums.push(lhs + rhs);
            else if (ch == '-') nums.push(lhs - rhs);
            else nums.push(lhs * rhs);
        }
    }
    return nums.empty() ? 0 : nums.top();
}

int main() {
    cout << bracketsBalanced("{[()()]}") << " " << evalPostfix("53+2*") << "\\n";
    return 0;
}
""",
    "c08_omar.cpp": """#include <iostream>
using namespace std;

int main() {
    int x = 5;
    cout << x << "\\n";
    return 0;
}
""",
    "c09_fatima.cpp": """#include <iostream>
#include <vector>
using namespace std;

vector<int> readNumbers(int count) {
    vector<int> input(count);
    for (int i = 0; i < count; ++i) {
        cin >> input[i];
    }
    return input;
}

void printAnswer(const string& title, int result) {
    cout << title << ": " << result << "\\n";
}
""",
    "c10_chain1.cpp": """#include <iostream>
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
""",
    "c11_chain2.cpp": """#include <iostream>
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
""",
    "c12_chain3.cpp": """#include <iostream>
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
""",
    "c13_unterminated.cpp": """#include <iostream>
using namespace std;

int brokenSample(int n) {
    int sum = 0;
    for (int i = 0; i < n; ++i) {
        sum += i * 3;
    }
    const char* msg = "unterminated string inside student submission
    return sum;
}
""",
}

MASS_COPY_CPP: dict[str, str] = {
    f"mc0{i}_copy{i}.cpp": FILES["c01_ali.cpp"].replace("nums", f"arr_{i}").replace("arr", f"vec_{i}").replace("temp", f"buf_{i}")
    for i in range(1, 7)
}
MASS_COPY_CPP.update(
    {
        "mc07_indep1.cpp": FILES["c06_ayesha.cpp"].replace("#include <iostream>\n#include <vector>\n", "#include <algorithm>\n#include <vector>\n#include <iostream>\n"),
        "mc08_indep2.cpp": FILES["c07_bilal.cpp"],
        "mc09_indep3.cpp": FILES["c04_noor.cpp"].replace("#include <iostream>\n#include <vector>\n", "#include <utility>\n#include <queue>\n#include <vector>\n#include <iostream>\n"),
        "mc10_indep4.cpp": FILES["c12_chain3.cpp"].replace("#include <iostream>\n#include <vector>\n", "#include <cmath>\n#include <vector>\n"),
    }
)


def generate() -> None:
    for fname, content in FILES.items():
        (BASE_DIR / fname).write_text(content, encoding="utf-8")
    mc_dir = BASE_DIR / "mass_copy"
    mc_dir.mkdir(exist_ok=True)
    for fname, content in MASS_COPY_CPP.items():
        (mc_dir / fname).write_text(content, encoding="utf-8")


if __name__ == "__main__":
    generate()
    print(f"Generated {len(FILES)} main files + {len(MASS_COPY_CPP)} mass_copy files in {BASE_DIR}")
