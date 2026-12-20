# Breaks every shared warning but TW002 (file length), which check_rules.sh tests on a generated
# file. check_rules.sh expects python_warnings.py to report every code below.
import logging

logger = logging.getLogger(__name__)


def long_function(count: int) -> int:  # TW001: over 30 lines of code
    total = count
    total += 1
    total += 2
    total += 3
    total += 4
    total += 5
    total += 6
    total += 7
    total += 8
    total += 9
    total += 10
    total += 11
    total += 12
    total += 13
    total += 14
    total += 15
    total += 16
    total += 17
    total += 18
    total += 19
    total += 20
    total += 21
    total += 22
    total += 23
    total += 24
    total += 25
    total += 26
    total += 27
    total += 28
    total += 29
    return total


def banned_name() -> int:
    data = 1  # TW003
    return data


def stray_output() -> None:
    print("done")  # TW004
