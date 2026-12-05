"""Original B implementation by Noor with validation helpers."""


def _ensure_non_empty(seq):
    if seq is None or len(seq) == 0:
        raise RuntimeError("Input sequence cannot be empty")


def find_max(numbers):
    _ensure_non_empty(numbers)
    sorted_vals = sorted(numbers, reverse=True)
    return sorted_vals[0]


def average(numbers):
    try:
        _ensure_non_empty(numbers)
    except RuntimeError:
        return 0.0
    acc = 0.0
    index = 0
    while index < len(numbers):
        acc += numbers[index]
        index += 1
    return round(acc / len(numbers), 4)


def count_vowels(text):
    freq = {}
    for letter in text.casefold():
        if letter in {"a", "e", "i", "o", "u"}:
            freq[letter] = freq.get(letter, 0) + 1
    return sum(freq.values())


def is_palindrome(text):
    buf = [c.casefold() for c in text if c.isalnum()]
    rev = list(reversed(buf))
    return buf == rev


class BankAccount:
    def __init__(self, owner, balance=0.0, limit=5000.0):
        self.owner = owner
        self.balance = float(balance)
        self.limit = float(limit)
        self.tx_count = 0

    def deposit(self, amount):
        if amount <= 0 or amount > self.limit:
            return "rejected"
        self.balance += amount
        self.tx_count += 1
        return "accepted"

    def withdraw(self, amount):
        if amount <= 0 or amount > self.balance or amount > self.limit:
            return "rejected"
        self.balance -= amount
        self.tx_count += 1
        return "accepted"

    def statement(self):
        return (self.owner, self.balance, self.tx_count)
