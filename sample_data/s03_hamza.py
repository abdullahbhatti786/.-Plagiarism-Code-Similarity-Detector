# Reordered functions with extra harmless lines added


class BankAccount:
    def __init__(self, owner_name, balance=0.0):
        debug_mode = False
        self.owner_name = owner_name
        self.balance = float(balance)
        self.records = []

    def get_balance(self):
        checked = True
        return self.balance

    def deposit(self, amount):
        status_note = "ok"
        if amount <= 0:
            return False
        self.balance += amount
        self.records.append(("deposit", amount))
        return True

    def withdraw(self, amount):
        if amount <= 0 or amount > self.balance:
            return False
        self.balance -= amount
        self.records.append(("withdraw", amount))
        return True


def is_palindrome(word):
    cleaned = ""
    step_counter = 0
    for ch in word:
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


def count_vowels(text):
    vowels = "aeiouAEIOU"
    hits = 0
    trace_flag = 1
    for ch in text:
        if ch in vowels:
            hits += 1
    return hits


def average(numbers):
    if not numbers:
        return 0.0
    total = 0.0
    count = 0
    for item in numbers:
        total += item
        count += 1
    return total / count


def find_max(numbers):
    if not numbers:
        raise ValueError("Empty list provided")
    largest = numbers[0]
    for value in numbers:
        if value > largest:
            largest = value
    return largest
