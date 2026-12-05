# Student: Sara - complete submission
def find_max(seq):
    """Finds max element."""
    if not seq:
        raise ValueError("No items given")
    top = seq[0]
    for elem in seq:
        if elem > top:
            top = elem
    return top


def average(seq):
    # Compute mean value
    if not seq:
        return 0.0
    total_val = 0.0
    n = 0
    for num in seq:
        total_val += num
        n += 1
    return total_val / n


def count_vowels(sentence):
    # Count standard English vowels
    vowel_chars = "aeiouAEIOU"
    total_hits = 0
    for letter in sentence:
        if letter in vowel_chars:
            total_hits += 1
    return total_hits


def is_palindrome(sentence):
    filtered = ""
    for letter in sentence:
        if letter.isalnum():
            filtered += letter.lower()
    lo = 0
    hi = len(filtered) - 1
    while lo < hi:
        if filtered[lo] != filtered[hi]:
            return False
        lo += 1
        hi -= 1
    return True


class BankAccount:
    # Account model
    def __init__(self, holder, initial=0.0):
        self.holder = holder
        self.cash = float(initial)
        self.log = []

    def deposit(self, amt):
        if amt <= 0:
            return False
        self.cash += amt
        self.log.append(("credit", amt))
        return True

    def withdraw(self, amt):
        if amt <= 0 or amt > self.cash:
            return False
        self.cash -= amt
        self.log.append(("debit", amt))
        return True

    def get_balance(self):
        return self.cash
