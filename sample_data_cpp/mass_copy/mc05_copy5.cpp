#include <iostream>
#include <vector>
using namespace std;

// Merge two sorted subvec_5ays in place
void mergeRange(vector<int>& vec_5, int left, int mid, int right) {
    vector<int> buf_5;
    int i = left;
    int j = mid + 1;
    while (i <= mid && j <= right) {
        if (vec_5[i] <= vec_5[j]) {
            buf_5.push_back(vec_5[i++]);
        } else {
            buf_5.push_back(vec_5[j++]);
        }
    }
    while (i <= mid) {
        buf_5.push_back(vec_5[i++]);
    }
    while (j <= right) {
        buf_5.push_back(vec_5[j++]);
    }
    for (int k = 0; k < static_cast<int>(buf_5.size()); ++k) {
        vec_5[left + k] = buf_5[k];
    }
}

void mergeSort(vector<int>& vec_5, int left, int right) {
    if (left >= right) {
        return;
    }
    int mid = left + (right - left) / 2;
    mergeSort(vec_5, left, mid);
    mergeSort(vec_5, mid + 1, right);
    mergeRange(vec_5, left, mid, right);
}

int binarySearch(const vector<int>& vec_5, int target) {
    int low = 0;
    int high = static_cast<int>(vec_5.size()) - 1;
    while (low <= high) {
        int mid = low + (high - low) / 2;
        if (vec_5[mid] == target) {
            return mid;
        }
        if (vec_5[mid] < target) {
            low = mid + 1;
        } else {
            high = mid - 1;
        }
    }
    return -1;
}

int main() {
    vector<int> vec_5_5 = {18, 4, 29, 7, 15, 2, 11};
    mergeSort(vec_5_5, 0, static_cast<int>(vec_5_5.size()) - 1);
    cout << binarySearch(vec_5_5, 15) << "\n";
    return 0;
}
