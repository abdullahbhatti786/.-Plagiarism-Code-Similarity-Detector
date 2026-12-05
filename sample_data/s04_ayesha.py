"""Independent solution by Ayesha using for-loops, tuples, and dict state."""


def find_max(numbers):
    if not numbers:
        return None
    peak = numbers[0]
    for pos, val in enumerate(numbers):
        if pos > 0 and val > peak:
            peak = val
    return peak


def average(numbers):
    if not numbers:
        return 0.0
    parts = [float(x) for x in numbers]
    acc = 0.0
    for p in parts:
        acc = acc + p
    return round(acc / len(parts), 2)


def count_vowels(text):
    vowel_map = {"a": True, "e": True, "i": True, "o": True, "u": True}
    hits = [1 for ch in text.lower() if vowel_map.get(ch, False)]
    total = 0
    for h in hits:
        total += h
    return total


def is_palindrome(text):
    clean_chars = [c.lower() for c in text if c.isalnum()]
    n = len(clean_chars)
    for i in range(n // 2):
        if clean_chars[i] != clean_chars[n - 1 - i]:
            return False
    return True


class BankAccount:
    def __init__(self, owner, balance=0.0):
        self.meta = {"owner": owner, "funds": float(balance), "log": []}

    def deposit_many(self, amounts):
        for amt in amounts:
            if amt > 0:
                self.meta["funds"] += amt
                self.meta["log"].append(("IN", amt))
        return self.meta["funds"]

    def withdraw_many(self, amounts):
        for amt in amounts:
            if 0 < amt <= self.meta["funds"]:
                self.meta["funds"] -= amt
                self.meta["log"].append(("OUT", amt))
        return self.meta["funds"]

    def apply_batch(self, operations):
        for tag, value in operations:
            if tag == "IN":
                self.deposit_many([value])
            elif tag == "OUT":
                self.withdraw_many([value])
        return self.meta["funds"]
