#include <iostream>
#include <vector>
using namespace std;

// Merge two sorted subvec_2ays in place
void mergeRange(vector<int>& vec_2, int left, int mid, int right) {
    vector<int> buf_2;
    int i = left;
    int j = mid + 1;
    while (i <= mid && j <= right) {
        if (vec_2[i] <= vec_2[j]) {
            buf_2.push_back(vec_2[i++]);
        } else {
            buf_2.push_back(vec_2[j++]);
        }
    }
    while (i <= mid) {
        buf_2.push_back(vec_2[i++]);
    }
    while (j <= right) {
        buf_2.push_back(vec_2[j++]);
    }
    for (int k = 0; k < static_cast<int>(buf_2.size()); ++k) {
        vec_2[left + k] = buf_2[k];
    }
}

void mergeSort(vector<int>& vec_2, int left, int right) {
    if (left >= right) {
        return;
    }
    int mid = left + (right - left) / 2;
    mergeSort(vec_2, left, mid);
    mergeSort(vec_2, mid + 1, right);
    mergeRange(vec_2, left, mid, right);
}

int binarySearch(const vector<int>& vec_2, int target) {
    int low = 0;
    int high = static_cast<int>(vec_2.size()) - 1;
    while (low <= high) {
        int mid = low + (high - low) / 2;
        if (vec_2[mid] == target) {
            return mid;
        }
        if (vec_2[mid] < target) {
            low = mid + 1;
        } else {
            high = mid - 1;
        }
    }
    return -1;
}

int main() {
    vector<int> vec_2_2 = {18, 4, 29, 7, 15, 2, 11};
    mergeSort(vec_2_2, 0, static_cast<int>(vec_2_2.size()) - 1);
    cout << binarySearch(vec_2_2, 15) << "\n";
    return 0;
}
