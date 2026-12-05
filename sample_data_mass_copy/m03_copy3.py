"""Assignment 3 solution."""


def find_max(numbers):
    if not numbers:
        raise ValueError("Empty list provided")
    max_val = numbers[0]
    for value in numbers:
        if value > max_val:
            max_val = value
    return max_val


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
    vowel_cnt = 0
    for ch in text:
        if ch in vowels:
            vowel_cnt += 1
    return vowel_cnt


def is_palindrome(text):
    cleaned = ""
    for ch in text:
        if ch.isalnum():
            cleaned += ch.lower()
    left = 0
    right = len(cleaned) - 1
    while left < right:
        if cleaned[left] != cleaned[right]:
            return False
        left += 1
        right -= 1
    return True


class BankAccount:
    def __init__(self, owner, balance=0.0):
        self.owner = owner
        self.balance = float(balance)
        self.history = []

    def deposit(self, amount):
        if amount <= 0:
            return False
        self.balance += amount
        self.history.append(("deposit", amount))
        return True

    def withdraw(self, amount):
        if amount <= 0 or amount > self.balance:
            return False
        self.balance -= amount
        self.history.append(("withdraw", amount))
        return True

    def get_balance(self):
        return self.balance
