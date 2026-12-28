#!/usr/bin/env python3
"""Writes made/roots.bx: the points on the circle that limbs/fourier.bx starts from.

    python3 -I tools/roots.py > made/roots.bx

Point b is at the angle pi * (bits of b read from the lowest: 1/4, 1/8, 1/16...).
Worked out with 60 digits and rounded once, so each number is the Float nearest to
the true one, on any computer.
"""
from decimal import Decimal, getcontext

getcontext().prec = 60
COUNT = 1024


def arctan_inverse(n):
    total, power, k = Decimal(0), Decimal(1) / n, 0
    while abs(power) > Decimal(10) ** -58:
        total += power / (2 * k + 1) * (-1 if k % 2 else 1)
        power /= n * n
        k += 1
    return total


PI = 4 * (4 * arctan_inverse(5) - arctan_inverse(239))


def cos_sin(x):
    c, s, term, k = Decimal(0), Decimal(0), Decimal(1), 0
    while abs(term) > Decimal(10) ** -58:
        if k % 2 == 0:
            c += term * (-1 if k % 4 else 1)
        else:
            s += term * (-1 if k % 4 == 3 else 1)
        k += 1
        term = term * x / k
    return c, s


def turn(b):
    total, step = Decimal(0), Decimal(1) / 4
    while b:
        if b & 1:
            total += step
        b >>= 1
        step /= 2
    return total


print("""/*
  made/roots.bx: %d points on the circle, cosine then sine, for limbs/fourier.bx.
  Made by tools/roots.py: don't edit.
*/

let ROOTS: List[Float] = [""" % COUNT)
for b in range(COUNT):
    c, s = cos_sin(turn(b) * PI)
    print(f"  {float(c)!r}, {float(s)!r},")
print("]")
