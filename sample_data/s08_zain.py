# Zain - formatted and commented differently from Usman

def _check_populated(items):
    # Guard against empty collections
    if items is None or len(items) == 0:
        raise RuntimeError("Empty input")


def find_max(items):
    _check_populated(items)
    ordered = sorted(items, reverse=True)

    return ordered[0]


def average(items):
    # Return 0.0 when nothing is passed
    try:
        _check_populated(items)
    except RuntimeError:
        return 0.0

    total_sum = 0.0
    pos = 0

    while pos < len(items):
        total_sum += items[pos]
        pos += 1

    return round(total_sum / len(items), 4)


def count_vowels(raw_str):
    # Tally each vowel in a dictionary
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
    # Basic account wrapper
    def __init__(self, client, starting=0.0, cap=5000.0):
        self.client = client
        self.cash = float(starting)
        self.cap = float(cap)
        self.ops = 0

    def deposit(self, val):
        # Enforce positive deposit within limit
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
