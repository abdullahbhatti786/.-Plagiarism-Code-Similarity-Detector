"""Independent solution by Bilal using built-ins, slicing, and integer cents."""


def find_max(numbers):
    return max(numbers) if numbers else None


def average(numbers):
    return sum(numbers) / len(numbers) if len(numbers) > 0 else 0.0


def count_vowels(text):
    return sum(text.lower().count(v) for v in ("a", "e", "i", "o", "u"))


def is_palindrome(text):
    alnum = "".join(filter(str.isalnum, text)).lower()
    return alnum == alnum[::-1]


class BankAccount:
    MIN_DEPOSIT_CENTS = 100

    def __init__(self, owner, balance=0.0):
        self.owner = owner
        self._cents = int(round(balance * 100))
        self._frozen = False

    def freeze(self):
        self._frozen = True

    def deposit(self, amount):
        cents = int(round(amount * 100))
        if self._frozen or cents < self.MIN_DEPOSIT_CENTS:
            return 0
        self._cents += cents
        return self._cents / 100.0

    def withdraw(self, amount):
        cents = int(round(amount * 100))
        if self._frozen or cents <= 0 or cents > self._cents:
            return None
        self._cents -= cents
        return cents / 100.0

    def summary(self):
        dollars = self._cents / 100.0
        return f"{self.owner}: ${dollars:.2f}"
