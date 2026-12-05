#include <iostream>
#include <stack>
#include <string>
using namespace std;

bool bracketsBalanced(const string& expr) {
    stack<char> st;
    for (char ch : expr) {
        if (ch == '(' || ch == '[' || ch == '{') {
            st.push(ch);
        } else if (ch == ')' || ch == ']' || ch == '}') {
            if (st.empty()) {
                return false;
            }
            char open = st.top();
            st.pop();
            if ((ch == ')' && open != '(') ||
                (ch == ']' && open != '[') ||
                (ch == '}' && open != '{')) {
                return false;
            }
        }
    }
    return st.empty();
}

int evalPostfix(const string& expr) {
    stack<int> nums;
    for (char ch : expr) {
        if (ch >= '0' && ch <= '9') {
            nums.push(ch - '0');
        } else if (ch == '+' || ch == '-' || ch == '*') {
            int rhs = nums.top(); nums.pop();
            int lhs = nums.top(); nums.pop();
            if (ch == '+') nums.push(lhs + rhs);
            else if (ch == '-') nums.push(lhs - rhs);
            else nums.push(lhs * rhs);
        }
    }
    return nums.empty() ? 0 : nums.top();
}

int main() {
    cout << bracketsBalanced("{[()()]}") << " " << evalPostfix("53+2*") << "\n";
    return 0;
}
