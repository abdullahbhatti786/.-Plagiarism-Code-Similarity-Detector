"""Hira's submission: same find_max pattern, unique rest of file."""


def find_max(numbers):
    if not numbers:
        raise ValueError("Empty list provided")
    largest = numbers[0]
    for value in numbers:
        if value > largest:
            largest = value
    return largest


def average(numbers):
    valid = [float(n) for n in numbers if n is not None]
    return (sum(valid) / len(valid)) if valid else 0.0


def count_vowels(text):
    table = str.maketrans("", "", "bcdfghjklmnpqrstvwxyzBCDFGHJKLMNPQRSTVWXYZ ")
    only_vowels = [c for c in text.translate(table) if c.lower() in "aeiou"]
    return len(only_vowels)


def is_palindrome(text):
    stack = []
    filtered = []
    for ch in text:
        if ch.isalnum():
            low = ch.lower()
            stack.append(low)
            filtered.append(low)
    for ch in filtered:
        if ch != stack.pop():
            return False
    return True


class BankAccount:
    def __init__(self, owner, balance=0.0):
        self.owner = owner
        self.balance = float(balance)
        self._locked = False
        self._audit = []

    def lock(self):
        self._locked = True

    def deposit(self, amount):
        assert amount > 0, "Positive amount required"
        if self._locked:
            return None
        self.balance += amount
        self._audit.append(f"+{amount}")
        return self.balance

    def withdraw(self, amount):
        if self._locked or amount <= 0:
            return None
        if amount <= self.balance:
            self.balance -= amount
            self._audit.append(f"-{amount}")
            return amount
        return None
