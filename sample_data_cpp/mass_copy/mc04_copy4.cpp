#include <iostream>
#include <vector>
using namespace std;

// Merge two sorted subvec_4ays in place
void mergeRange(vector<int>& vec_4, int left, int mid, int right) {
    vector<int> buf_4;
    int i = left;
    int j = mid + 1;
    while (i <= mid && j <= right) {
        if (vec_4[i] <= vec_4[j]) {
            buf_4.push_back(vec_4[i++]);
        } else {
            buf_4.push_back(vec_4[j++]);
        }
    }
    while (i <= mid) {
        buf_4.push_back(vec_4[i++]);
    }
    while (j <= right) {
        buf_4.push_back(vec_4[j++]);
    }
    for (int k = 0; k < static_cast<int>(buf_4.size()); ++k) {
        vec_4[left + k] = buf_4[k];
    }
}

void mergeSort(vector<int>& vec_4, int left, int right) {
    if (left >= right) {
        return;
    }
    int mid = left + (right - left) / 2;
    mergeSort(vec_4, left, mid);
    mergeSort(vec_4, mid + 1, right);
    mergeRange(vec_4, left, mid, right);
}

int binarySearch(const vector<int>& vec_4, int target) {
    int low = 0;
    int high = static_cast<int>(vec_4.size()) - 1;
    while (low <= high) {
        int mid = low + (high - low) / 2;
        if (vec_4[mid] == target) {
            return mid;
        }
        if (vec_4[mid] < target) {
            low = mid + 1;
        } else {
            high = mid - 1;
        }
    }
    return -1;
}

int main() {
    vector<int> vec_4_4 = {18, 4, 29, 7, 15, 2, 11};
    mergeSort(vec_4_4, 0, static_cast<int>(vec_4_4.size()) - 1);
    cout << binarySearch(vec_4_4, 15) << "\n";
    return 0;
}
