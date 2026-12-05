"""Generate the CodeSleuth sample assignment dataset.

Creates a realistic 50-60 line introductory Python assignment covering
find_max, average, count_vowels, is_palindrome, and a small BankAccount class,
alongside 12 student submissions representing different copying and honest scenarios.
"""

from __future__ import annotations

import os


SAMPLE_DIR = os.path.dirname(os.path.abspath(__file__))

TEMPLATE_CODE = '''"""Starter template for Assignment 3: Utilities & BankAccount."""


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
'''

S01_ALI = '''"""Assignment 3 solution."""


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
'''

S02_SARA = '''# Student: Sara - complete submission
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
'''

S03_HAMZA = '''# Reordered functions with extra harmless lines added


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
'''

S04_AYESHA = '''"""Independent solution by Ayesha using for-loops, tuples, and dict state."""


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
'''

S05_BILAL = '''"""Independent solution by Bilal using built-ins, slicing, and integer cents."""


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
'''

S06_NOOR = '''"""Original B implementation by Noor with validation helpers."""


def _ensure_non_empty(seq):
    if seq is None or len(seq) == 0:
        raise RuntimeError("Input sequence cannot be empty")


def find_max(numbers):
    _ensure_non_empty(numbers)
    sorted_vals = sorted(numbers, reverse=True)
    return sorted_vals[0]


def average(numbers):
    try:
        _ensure_non_empty(numbers)
    except RuntimeError:
        return 0.0
    acc = 0.0
    index = 0
    while index < len(numbers):
        acc += numbers[index]
        index += 1
    return round(acc / len(numbers), 4)


def count_vowels(text):
    freq = {}
    for letter in text.casefold():
        if letter in {"a", "e", "i", "o", "u"}:
            freq[letter] = freq.get(letter, 0) + 1
    return sum(freq.values())


def is_palindrome(text):
    buf = [c.casefold() for c in text if c.isalnum()]
    rev = list(reversed(buf))
    return buf == rev


class BankAccount:
    def __init__(self, owner, balance=0.0, limit=5000.0):
        self.owner = owner
        self.balance = float(balance)
        self.limit = float(limit)
        self.tx_count = 0

    def deposit(self, amount):
        if amount <= 0 or amount > self.limit:
            return "rejected"
        self.balance += amount
        self.tx_count += 1
        return "accepted"

    def withdraw(self, amount):
        if amount <= 0 or amount > self.balance or amount > self.limit:
            return "rejected"
        self.balance -= amount
        self.tx_count += 1
        return "accepted"

    def statement(self):
        return (self.owner, self.balance, self.tx_count)
'''

S07_USMAN = '''"""Usman's submission (renamed copy of Noor)."""


def _check_populated(data):
    if data is None or len(data) == 0:
        raise RuntimeError("Sequence must have elements")


def find_max(arr):
    _check_populated(arr)
    ordered = sorted(arr, reverse=True)
    return ordered[0]


def average(arr):
    try:
        _check_populated(arr)
    except RuntimeError:
        return 0.0
    total_sum = 0.0
    pos = 0
    while pos < len(arr):
        total_sum += arr[pos]
        pos += 1
    return round(total_sum / len(arr), 4)


def count_vowels(raw_str):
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
    def __init__(self, client, starting=0.0, cap=5000.0):
        self.client = client
        self.cash = float(starting)
        self.cap = float(cap)
        self.ops = 0

    def deposit(self, val):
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
'''

S08_ZAIN = '''# Zain - formatted and commented differently from Usman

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
'''

# s09_fatima: submitted only the untouched starter template
S09_FATIMA = TEMPLATE_CODE

# s10_omar: incomplete tiny stub (< 30 tokens -> "Not enough data")
S10_OMAR = '''def find_max(nums):
    return max(nums)
'''

# s11_hira: shares ONLY find_max with s01_ali; everything else is original
S11_HIRA = '''"""Hira's submission: same find_max pattern, unique rest of file."""


def find_max(numbers):
    if not numbers:
        raise ValueError("Empty list provided")
    largest = numbers[0]
    for value in numbers:
        if value > largest:
            largest = value
    return largest


def average(numbers):
    valid = [float(n) for n in numbers if n is not None]
    return (sum(valid) / len(valid)) if valid else 0.0


def count_vowels(text):
    table = str.maketrans("", "", "bcdfghjklmnpqrstvwxyzBCDFGHJKLMNPQRSTVWXYZ ")
    only_vowels = [c for c in text.translate(table) if c.lower() in "aeiou"]
    return len(only_vowels)


def is_palindrome(text):
    stack = []
    filtered = []
    for ch in text:
        if ch.isalnum():
            low = ch.lower()
            stack.append(low)
            filtered.append(low)
    for ch in filtered:
        if ch != stack.pop():
            return False
    return True


class BankAccount:
    def __init__(self, owner, balance=0.0):
        self.owner = owner
        self.balance = float(balance)
        self._locked = False
        self._audit = []

    def lock(self):
        self._locked = True

    def deposit(self, amount):
        assert amount > 0, "Positive amount required"
        if self._locked:
            return None
        self.balance += amount
        self._audit.append(f"+{amount}")
        return self.balance

    def withdraw(self, amount):
        if self._locked or amount <= 0:
            return None
        if amount <= self.balance:
            self.balance -= amount
            self._audit.append(f"-{amount}")
            return amount
        return None
'''

# s12_danish: s04_ayesha with all for loops rewritten as while loops (known hard case)
S12_DANISH = '''"""Danish: Ayesha's logic with every for loop rewritten as a while loop."""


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
'''

FILES = {
    "template.py": TEMPLATE_CODE,
    "s01_ali.py": S01_ALI,
    "s02_sara.py": S02_SARA,
    "s03_hamza.py": S03_HAMZA,
    "s04_ayesha.py": S04_AYESHA,
    "s05_bilal.py": S05_BILAL,
    "s06_noor.py": S06_NOOR,
    "s07_usman.py": S07_USMAN,
    "s08_zain.py": S08_ZAIN,
    "s09_fatima.py": S09_FATIMA,
    "s10_omar.py": S10_OMAR,
    "s11_hira.py": S11_HIRA,
    "s12_danish.py": S12_DANISH,
}


MASS_COPY_DIR = os.path.join(os.path.dirname(SAMPLE_DIR), "sample_data_mass_copy")

# Separate small dataset (6 nearly identical copies + 4 independent files)
MASS_COPY_FILES = {
    "m01_copy1.py": S01_ALI,
    "m02_copy2.py": S02_SARA,
    "m03_copy3.py": S01_ALI.replace("largest", "max_val").replace("hits", "vowel_cnt"),
    "m04_copy4.py": S02_SARA.replace("top", "highest").replace("filtered", "clean_text"),
    "m05_copy5.py": S01_ALI.replace("cleaned", "clean_str").replace("history", "tx_log"),
    "m06_copy6.py": S02_SARA.replace("acc", "total_val").replace("funds", "cash"),
    "m07_indep1.py": S04_AYESHA,
    "m08_indep2.py": S05_BILAL,
    "m09_indep3.py": S06_NOOR,
    "m10_indep4.py": S11_HIRA,
}


def generate(output_dir: str = SAMPLE_DIR, mass_copy_dir: str = MASS_COPY_DIR) -> list[str]:
    """Write template.py, the 12 main samples, and the separate mass-copy scenario.

    Why: Provides reproducible benchmark datasets without mixing the mass-copy
    scenario into the primary 12-file assignment folder.
    Time complexity: O(T) where T is total bytes written.
    """
    os.makedirs(output_dir, exist_ok=True)
    written: list[str] = []
    for filename, content in FILES.items():
        path = os.path.join(output_dir, filename)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        written.append(path)

    os.makedirs(mass_copy_dir, exist_ok=True)
    for filename, content in MASS_COPY_FILES.items():
        path = os.path.join(mass_copy_dir, filename)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        written.append(path)

    return written


if __name__ == "__main__":
    paths = generate()
    print(f"Generated {len(paths)} sample files across {SAMPLE_DIR} and {MASS_COPY_DIR}")
