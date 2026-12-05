#include <iostream>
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
    cout << title << ": " << result << "\n";
}
