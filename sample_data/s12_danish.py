"""Danish: Ayesha's logic with every for loop rewritten as a while loop."""


def find_max(numbers):
    if not numbers:
        return None
    peak = numbers[0]
    pos = 1
    while pos < len(numbers):
        val = numbers[pos]
        if val > peak:
            peak = val
        pos += 1
    return peak


def average(numbers):
    if not numbers:
        return 0.0
    acc = 0.0
    idx = 0
    while idx < len(numbers):
        acc = acc + float(numbers[idx])
        idx += 1
    return round(acc / len(numbers), 2)


def count_vowels(text):
    vowel_map = {"a": True, "e": True, "i": True, "o": True, "u": True}
    lowered = text.lower()
    total = 0
    idx = 0
    while idx < len(lowered):
        ch = lowered[idx]
        if vowel_map.get(ch, False):
            total += 1
        idx += 1
    return total


def is_palindrome(text):
    clean_chars = []
    idx = 0
    while idx < len(text):
        c = text[idx]
        if c.isalnum():
            clean_chars.append(c.lower())
        idx += 1
    left = 0
    right = len(clean_chars) - 1
    while left < right:
        if clean_chars[left] != clean_chars[right]:
            return False
        left += 1
        right -= 1
    return True


class BankAccount:
    def __init__(self, owner, balance=0.0):
        self.meta = {"owner": owner, "funds": float(balance), "log": []}

    def deposit_many(self, amounts):
        idx = 0
        while idx < len(amounts):
            amt = amounts[idx]
            if amt > 0:
                self.meta["funds"] += amt
                self.meta["log"].append(("IN", amt))
            idx += 1
        return self.meta["funds"]

    def withdraw_many(self, amounts):
        idx = 0
        while idx < len(amounts):
            amt = amounts[idx]
            if 0 < amt <= self.meta["funds"]:
                self.meta["funds"] -= amt
                self.meta["log"].append(("OUT", amt))
            idx += 1
        return self.meta["funds"]

    def apply_batch(self, operations):
        idx = 0
        while idx < len(operations):
            op = operations[idx]
            tag = op[0]
            value = op[1]
            if tag == "IN":
                self.deposit_many([value])
            elif tag == "OUT":
                self.withdraw_many([value])
            idx += 1
        return self.meta["funds"]
