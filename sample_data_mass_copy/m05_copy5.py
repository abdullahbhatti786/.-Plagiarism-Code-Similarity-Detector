"""Assignment 3 solution."""


def find_max(numbers):
    if not numbers:
        raise ValueError("Empty list provided")
    largest = numbers[0]
    for value in numbers:
        if value > largest:
            largest = value
    return largest


def average(numbers):
    if not numbers:
        return 0.0
    total = 0.0
    count = 0
    for item in numbers:
        total += item
        count += 1
    return total / count


def count_vowels(text):
    vowels = "aeiouAEIOU"
    hits = 0
    for ch in text:
        if ch in vowels:
            hits += 1
    return hits


def is_palindrome(text):
    clean_str = ""
    for ch in text:
        if ch.isalnum():
            clean_str += ch.lower()
    left = 0
    right = len(clean_str) - 1
    while left < right:
        if clean_str[left] != clean_str[right]:
            return False
        left += 1
        right -= 1
    return True


class BankAccount:
    def __init__(self, owner, balance=0.0):
        self.owner = owner
        self.balance = float(balance)
        self.tx_log = []

    def deposit(self, amount):
        if amount <= 0:
            return False
        self.balance += amount
        self.tx_log.append(("deposit", amount))
        return True

    def withdraw(self, amount):
        if amount <= 0 or amount > self.balance:
            return False
        self.balance -= amount
        self.tx_log.append(("withdraw", amount))
        return True

    def get_balance(self):
        return self.balance
