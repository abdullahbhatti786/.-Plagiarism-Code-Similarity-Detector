# Student: Sara - complete submission
def find_max(seq):
    """Finds max element."""
    if not seq:
        raise ValueError("No items given")
    highest = seq[0]
    for elem in seq:
        if elem > highest:
            highest = elem
    return highest


def average(seq):
    # Compute mean value
    if not seq:
        return 0.0
    acc = 0.0
    n = 0
    for num in seq:
        acc += num
        n += 1
    return acc / n


def count_vowels(sentence):
    # Count standard English vowels
    vowel_chars = "aeiouAEIOU"
    total_hits = 0
    for letter in sentence:
        if letter in vowel_chars:
            total_hits += 1
    return total_hits


def is_palindrome(sentence):
    clean_text = ""
    for letter in sentence:
        if letter.isalnum():
            clean_text += letter.lower()
    lo = 0
    hi = len(clean_text) - 1
    while lo < hi:
        if clean_text[lo] != clean_text[hi]:
            return False
        lo += 1
        hi -= 1
    return True


class BankAccount:
    # Account model
    def __init__(self, holder, initial=0.0):
        self.holder = holder
        self.funds = float(initial)
        self.log = []

    def deposit(self, amt):
        if amt <= 0:
            return False
        self.funds += amt
        self.log.append(("credit", amt))
        return True

    def withdraw(self, amt):
        if amt <= 0 or amt > self.funds:
            return False
        self.funds -= amt
        self.log.append(("debit", amt))
        return True

    def get_balance(self):
        return self.funds
