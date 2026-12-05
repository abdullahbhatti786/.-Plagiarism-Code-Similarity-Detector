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
