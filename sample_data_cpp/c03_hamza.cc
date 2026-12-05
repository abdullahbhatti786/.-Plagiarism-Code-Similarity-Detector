#include <iostream>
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
    cout << label << ": " << value << "\n";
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
