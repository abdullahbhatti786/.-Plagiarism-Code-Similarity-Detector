#include <iostream>
#include <vector>
using namespace std;

// Merge two sorted subvec_1ays in place
void mergeRange(vector<int>& vec_1, int left, int mid, int right) {
    vector<int> buf_1;
    int i = left;
    int j = mid + 1;
    while (i <= mid && j <= right) {
        if (vec_1[i] <= vec_1[j]) {
            buf_1.push_back(vec_1[i++]);
        } else {
            buf_1.push_back(vec_1[j++]);
        }
    }
    while (i <= mid) {
        buf_1.push_back(vec_1[i++]);
    }
    while (j <= right) {
        buf_1.push_back(vec_1[j++]);
    }
    for (int k = 0; k < static_cast<int>(buf_1.size()); ++k) {
        vec_1[left + k] = buf_1[k];
    }
}

void mergeSort(vector<int>& vec_1, int left, int right) {
    if (left >= right) {
        return;
    }
    int mid = left + (right - left) / 2;
    mergeSort(vec_1, left, mid);
    mergeSort(vec_1, mid + 1, right);
    mergeRange(vec_1, left, mid, right);
}

int binarySearch(const vector<int>& vec_1, int target) {
    int low = 0;
    int high = static_cast<int>(vec_1.size()) - 1;
    while (low <= high) {
        int mid = low + (high - low) / 2;
        if (vec_1[mid] == target) {
            return mid;
        }
        if (vec_1[mid] < target) {
            low = mid + 1;
        } else {
            high = mid - 1;
        }
    }
    return -1;
}

int main() {
    vector<int> vec_1_1 = {18, 4, 29, 7, 15, 2, 11};
    mergeSort(vec_1_1, 0, static_cast<int>(vec_1_1.size()) - 1);
    cout << binarySearch(vec_1_1, 15) << "\n";
    return 0;
}
