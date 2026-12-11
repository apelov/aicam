"""Deterministic largest-remainder rounding for display (SPECIFICATION.md §6.3)."""

from fractions import Fraction


def largest_remainder(items, increment_pp: int, total_pp: int = 100) -> dict:
    """Round exact percentages to multiples of `increment_pp` summing to `total_pp`.

    `items` is an ordered sequence of (key, exact_percent: Fraction) whose values sum to
    `total_pp`. Their order is the tie-break order for equal remainders.
    """
    items = list(items)
    if sum((v for _, v in items), Fraction(0)) != total_pp:
        raise ValueError("values must sum to the target total")
    if total_pp % increment_pp:
        raise ValueError("total must be a multiple of the increment")
    scaled = [(key, Fraction(v) / increment_pp) for key, v in items]
    floors = {key: s.numerator // s.denominator for key, s in scaled}
    remaining = total_pp // increment_pp - sum(floors.values())
    order = sorted(range(len(scaled)), key=lambda i: (-(scaled[i][1] - floors[scaled[i][0]]), i))
    for i in order[:remaining]:
        floors[scaled[i][0]] += 1
    return {key: n * increment_pp for key, n in floors.items()}
