#include <vector>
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
    cout << lookupValue(values, 15) << "\n";
    return 0;
}
