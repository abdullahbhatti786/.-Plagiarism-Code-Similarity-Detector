"""Starter template for Assignment 3: Utilities & BankAccount."""


def find_max(numbers):
    """Return the largest number in a non-empty list."""
    pass


def average(numbers):
    """Return the arithmetic mean of numbers, or 0.0 if empty."""
    pass


def count_vowels(text):
    """Count how many vowels appear in text."""
    pass


def is_palindrome(text):
    """Return True if alphanumeric characters of text read the same forwards and backwards."""
    pass


class BankAccount:
    """Simple bank account supporting deposits and withdrawals."""

    def __init__(self, owner, balance=0.0):
        self.owner = owner
        self.balance = float(balance)
