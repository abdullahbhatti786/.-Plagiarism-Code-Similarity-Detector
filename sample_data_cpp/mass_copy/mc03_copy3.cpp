#include <iostream>
#include <vector>
using namespace std;

// Merge two sorted subvec_3ays in place
void mergeRange(vector<int>& vec_3, int left, int mid, int right) {
    vector<int> buf_3;
    int i = left;
    int j = mid + 1;
    while (i <= mid && j <= right) {
        if (vec_3[i] <= vec_3[j]) {
            buf_3.push_back(vec_3[i++]);
        } else {
            buf_3.push_back(vec_3[j++]);
        }
    }
    while (i <= mid) {
        buf_3.push_back(vec_3[i++]);
    }
    while (j <= right) {
        buf_3.push_back(vec_3[j++]);
    }
    for (int k = 0; k < static_cast<int>(buf_3.size()); ++k) {
        vec_3[left + k] = buf_3[k];
    }
}

void mergeSort(vector<int>& vec_3, int left, int right) {
    if (left >= right) {
        return;
    }
    int mid = left + (right - left) / 2;
    mergeSort(vec_3, left, mid);
    mergeSort(vec_3, mid + 1, right);
    mergeRange(vec_3, left, mid, right);
}

int binarySearch(const vector<int>& vec_3, int target) {
    int low = 0;
    int high = static_cast<int>(vec_3.size()) - 1;
    while (low <= high) {
        int mid = low + (high - low) / 2;
        if (vec_3[mid] == target) {
            return mid;
        }
        if (vec_3[mid] < target) {
            low = mid + 1;
        } else {
            high = mid - 1;
        }
    }
    return -1;
}

int main() {
    vector<int> vec_3_3 = {18, 4, 29, 7, 15, 2, 11};
    mergeSort(vec_3_3, 0, static_cast<int>(vec_3_3.size()) - 1);
    cout << binarySearch(vec_3_3, 15) << "\n";
    return 0;
}
