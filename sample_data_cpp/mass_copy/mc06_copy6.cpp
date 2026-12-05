#include <iostream>
#include <vector>
using namespace std;

// Merge two sorted subvec_6ays in place
void mergeRange(vector<int>& vec_6, int left, int mid, int right) {
    vector<int> buf_6;
    int i = left;
    int j = mid + 1;
    while (i <= mid && j <= right) {
        if (vec_6[i] <= vec_6[j]) {
            buf_6.push_back(vec_6[i++]);
        } else {
            buf_6.push_back(vec_6[j++]);
        }
    }
    while (i <= mid) {
        buf_6.push_back(vec_6[i++]);
    }
    while (j <= right) {
        buf_6.push_back(vec_6[j++]);
    }
    for (int k = 0; k < static_cast<int>(buf_6.size()); ++k) {
        vec_6[left + k] = buf_6[k];
    }
}

void mergeSort(vector<int>& vec_6, int left, int right) {
    if (left >= right) {
        return;
    }
    int mid = left + (right - left) / 2;
    mergeSort(vec_6, left, mid);
    mergeSort(vec_6, mid + 1, right);
    mergeRange(vec_6, left, mid, right);
}

int binarySearch(const vector<int>& vec_6, int target) {
    int low = 0;
    int high = static_cast<int>(vec_6.size()) - 1;
    while (low <= high) {
        int mid = low + (high - low) / 2;
        if (vec_6[mid] == target) {
            return mid;
        }
        if (vec_6[mid] < target) {
            low = mid + 1;
        } else {
            high = mid - 1;
        }
    }
    return -1;
}

int main() {
    vector<int> vec_6_6 = {18, 4, 29, 7, 15, 2, 11};
    mergeSort(vec_6_6, 0, static_cast<int>(vec_6_6.size()) - 1);
    cout << binarySearch(vec_6_6, 15) << "\n";
    return 0;
}
