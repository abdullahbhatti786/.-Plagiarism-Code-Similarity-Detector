"""Usman's submission (renamed copy of Noor)."""


def _check_populated(data):
    if data is None or len(data) == 0:
        raise RuntimeError("Sequence must have elements")


def find_max(arr):
    _check_populated(arr)
    ordered = sorted(arr, reverse=True)
    return ordered[0]


def average(arr):
    try:
        _check_populated(arr)
    except RuntimeError:
        return 0.0
    total_sum = 0.0
    pos = 0
    while pos < len(arr):
        total_sum += arr[pos]
        pos += 1
    return round(total_sum / len(arr), 4)


def count_vowels(raw_str):
    counts = {}
    for ch in raw_str.casefold():
        if ch in {"a", "e", "i", "o", "u"}:
            counts[ch] = counts.get(ch, 0) + 1
    return sum(counts.values())


def is_palindrome(raw_str):
    letters = [x.casefold() for x in raw_str if x.isalnum()]
    flipped = list(reversed(letters))
    return letters == flipped


class BankAccount:
    def __init__(self, client, starting=0.0, cap=5000.0):
        self.client = client
        self.cash = float(starting)
        self.cap = float(cap)
        self.ops = 0

    def deposit(self, val):
        if val <= 0 or val > self.cap:
            return "rejected"
        self.cash += val
        self.ops += 1
        return "accepted"

    def withdraw(self, val):
        if val <= 0 or val > self.cash or val > self.cap:
            return "rejected"
        self.cash -= val
        self.ops += 1
        return "accepted"

    def statement(self):
        return (self.client, self.cash, self.ops)
