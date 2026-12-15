"""Exact, ordered selection mathematics for the standalone resolver."""

from __future__ import annotations

from decimal import Decimal
from math import gcd
from random import Random


def _integer_weights(weights: tuple[Decimal, ...]) -> tuple[int, ...]:
    """Convert finite nonnegative decimal weights to reduced integer ratios.

    Decimal.as_integer_ratio() is exact and independent of the ambient
    decimal context. The denominators divide a power of ten, but using an
    explicit least common multiple also handles reduced factors of 2 and 5.
    """
    ratios = tuple(weight.as_integer_ratio() for weight in weights)
    denominator = 1
    for _, divisor in ratios:
        denominator = denominator // gcd(denominator, divisor) * divisor
    integers = tuple(numerator * (denominator // divisor)
                     for numerator, divisor in ratios)
    common = 0
    for value in integers:
        common = gcd(common, value)
    # The parser guarantees at least one positive alternative.
    if common == 0:
        raise ValueError("At least one weight must be positive")
    return tuple(value // common for value in integers)


def _ticket(rng: Random, total: int) -> int:
    """Sample an unbiased integer in [0, total), without floating point.

    Rejection sampling avoids modulo bias. A deterministic single ticket
    consumes no random bits. Keep this algorithm stable for engine v1.
    """
    if total < 1:
        raise ValueError("Selection total must be positive")
    if total == 1:
        return 0
    bits = (total - 1).bit_length()
    while True:
        candidate = rng.getrandbits(bits)
        if candidate < total:
            return candidate


def _weighted_pick(rng: Random, weights: tuple[Decimal, ...]) -> tuple[int, int, int, int]:
    """Return index, ticket, selected integer weight and total integer weight."""
    integers = _integer_weights(weights)
    total = sum(integers)
    ticket = _ticket(rng, total)
    cumulative = 0
    for index, weight in enumerate(integers):
        cumulative += weight
        if ticket < cumulative:
            return index, ticket, weight, total
    raise AssertionError("Unreachable: ticket must belong to a positive interval")
