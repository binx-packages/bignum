#!/usr/bin/env python3
"""Writes tests/data/*.txt.gz: what Python's int and fractions answer, for the tests to
compare with.

    python3 -I tools/vectors.py tests/data            the files of the repository
    python3 -I tools/vectors.py /some/folder 7 10     another seed, 10 times as many cases

One case a line: the operation, the numbers it takes, "=", and the answers. Numbers are in
base 16 with a sign, but for the counts, which are in base 10.
"""
import decimal
import gzip
import math
import os
import random
import struct
import sys
from fractions import Fraction

sys.set_int_max_str_digits(0)
FOLDER = sys.argv[1]
SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 2026
TIMES = int(sys.argv[3]) if len(sys.argv) > 3 else 1
random.seed(SEED)
LETTERS = "0123456789abcdefghijklmnopqrstuvwxyz"

# Sizes where the way of working changes: limbs of 52 bits, 4 limbs, 112, 180, 220...
EDGES = [1, 2, 51, 52, 53, 62, 63, 64, 65, 103, 104, 105, 156, 207, 208, 209, 260]
LONG = [52 * n + d for n in (48, 95, 96, 97, 111, 112, 113) for d in (-1, 0, 1)]
LONGER = [52 * n + d for n in (160, 179, 180, 181, 219, 220, 221, 359, 360, 361, 480) for d in (0, 1)]


def size(most):
    pick = random.random()
    if pick < 0.35:
        return random.choice(EDGES)
    if pick < 0.75:
        return random.randint(1, 400)
    if pick < 0.93 or most < 3000:
        return random.randint(1, 2100)
    if pick < 0.985 or most < 20000:
        return random.choice(LONG + [random.randint(1, 6000)])
    return random.choice(LONGER + [random.randint(1, most)])


def number(bits):
    pick = random.random()
    if pick < 0.6:
        return random.getrandbits(bits)
    if pick < 0.7:
        return (1 << bits) - 1
    if pick < 0.8:
        return 1 << (bits - 1)
    if pick < 0.85:
        return random.randint(0, 9)
    n = 0
    while n.bit_length() < bits:
        run = random.randint(1, 90)
        n = (n << run) | ((1 << run) - 1 if random.random() < 0.5 else 0) | 1
    return n


def some(most=6000):
    n = number(size(most))
    return -n if random.random() < 0.4 else n


def h(n):
    return "%x" % n


def in_base(n, base):
    if n == 0:
        return "0"
    out, left = [], abs(n)
    while left:
        left, digit = divmod(left, base)
        out.append(LETTERS[digit])
    return ("-" if n < 0 else "") + "".join(reversed(out))


def down(a, b):
    q = abs(a) // abs(b)
    return -q if (a < 0) != (b < 0) else q


def rounded(a, b, how):
    if b < 0:
        a, b = -a, -b
    q, r = divmod(a, b)
    if r == 0:
        return q
    if how == "floor":
        return q
    if how == "ceiling":
        return q + 1
    if how == "down":
        return q if a > 0 else q + 1
    if how == "up":
        return q + 1 if a > 0 else q
    if 2 * r != b:
        return q if 2 * r < b else q + 1
    if how == "half-even":
        return q + (q & 1)
    if how == "half-up":
        return q + 1 if a > 0 else q
    return q if a > 0 else q + 1


ROUNDINGS = ["down", "up", "floor", "ceiling", "half-up", "half-down", "half-even"]


def float_bits(x):
    return "%x" % struct.unpack(">Q", struct.pack(">d", x))[0]


def to_float(n, d=1):
    try:
        return float_bits(n / d)
    except OverflowError:
        return float_bits(-math.inf if (n < 0) != (d < 0) else math.inf)


def is_prime(n):
    if n < 2:
        return False
    for p in (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41):
        if n % p == 0:
            return n == p
    d, r = n - 1, 0
    while d % 2 == 0:
        d //= 2
        r += 1
    for a in [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41] + [random.randrange(2, n - 1) for _ in range(12)]:
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True


def jacobi(a, n):
    a, sign = a % n, 1
    while a:
        while a % 2 == 0:
            a //= 2
            if n % 8 in (3, 5):
                sign = -sign
        a, n = n, a
        if a % 4 == 3 and n % 4 == 3:
            sign = -sign
        a %= n
    return sign if n == 1 else 0


def root(a, n):
    low, high = 0, 1 << (a.bit_length() // n + 1)
    while low < high:
        middle = (low + high + 1) // 2
        if middle**n <= a:
            low = middle
        else:
            high = middle - 1
    return low


def integers():
    for _ in range(1500 * TIMES):
        a, b = some(26000), some(26000)
        if random.random() < 0.08:
            b = a + random.randint(-1, 1)
        yield ["arith", h(a), h(b), "=", h(a + b), h(a - b), h(a * b), str((a > b) - (a < b))]
        if b:
            yield ["divide", h(a), h(b), "=", h(down(a, b)), h(a - b * down(a, b)), h(a % abs(b))]
    for _ in range(60 * TIMES):
        # Quotients whose limbs are all ones, or zeros, and dividends 1 under a multiple.
        b = abs(some(14000)) or 1
        a = b * abs(some(14000)) + random.choice([0, 1, b - 1, b // 2])
        yield ["divide", h(a), h(b), "=", h(a // b), h(a % b), h(a % b)]
    for _ in range(500 * TIMES):
        a, b = some(600), random.choice([some(300), random.randint(-12, 12)]) or 3
        if random.random() < 0.4:
            a = b * some(300) + (b // 2 if b % 2 == 0 else 0)
        yield ["round", h(a), h(b), "="] + [h(rounded(a, b, how)) for how in ROUNDINGS]
    for _ in range(300 * TIMES):
        a = some(20000)
        yield ["square", h(a), "=", h(a * a)]


def bits():
    for _ in range(600 * TIMES):
        a, b = some(2000), some(2000)
        yield ["logic", h(a), h(b), "=", h(a & b), h(a | b), h(a ^ b), h(a & ~b), h(~a)]
        k = random.choice([0, 1, 51, 52, 53, 104, random.randint(0, 500)])
        low = (abs(a) & -abs(a)).bit_length() - 1 if a else 0
        yield ["bits", h(a), str(k), "=", h(a << k), h(a >> k), str(a >> k & 1), h(a ^ 1 << k), str(a.bit_length()), str(low), str(bin(a).count("1"))]


def powers():
    for _ in range(150 * TIMES):
        a, n = some(300), random.randint(0, 40)
        yield ["power", h(a), str(n), "=", h(a**n)]
    for i in range(260 * TIMES):
        m = max(1, number(size(2100) if i % 12 else random.choice([52 * 112, 52 * 112 + 1, 5000])))
        if random.random() < 0.6:
            m |= 1
        a, e = some(2100), abs(some(300 if m.bit_length() > 700 else 700))
        yield ["power_mod", h(a), h(e), h(m), "=", h(pow(a, e, m))]
    for _ in range(300 * TIMES):
        a, m = some(1500), max(1, abs(some(1500)))
        yield ["inverse", h(a), h(m), "=", h(pow(a, -1, m)) if math.gcd(a, m) == 1 else "none"]
    for _ in range(400 * TIMES):
        a, b, c = some(3000), some(3000), some(400)
        if random.random() < 0.6:
            a, b = a * c, b * c
        yield ["gcd", h(a), h(b), "=", h(math.gcd(a, b)), h(math.lcm(a, b))]
    for _ in range(300 * TIMES):
        a = abs(some(9000))
        if random.random() < 0.4:
            a = max(0, a * a + random.randint(-1, 1))
        yield ["sqrt", h(a), "=", h(math.isqrt(a)), str(int(math.isqrt(a) ** 2 == a))]
    for _ in range(200 * TIMES):
        a, n = abs(some(1500)), random.choice([3, 3, 4, 5, 7, 10, 64, 1000])
        if random.random() < 0.4:
            a = max(0, number(random.randint(1, 60)) ** n + random.randint(-1, 1))
        yield ["root", h(a), str(n), "=", h(root(a, n))]


def texts():
    for base in range(2, 37):
        for _ in range(8 * TIMES):
            a = some(900)
            yield ["text", h(a), str(base), "=", in_base(a, base)]
    for i in range(60 * TIMES):
        a = number(random.randint(1500, 30000)) * random.choice([1, -1])
        yield ["text", h(a), "10", "=", str(a)]
    for k in (14, 15, 16, 29, 30, 31, 449, 450, 451, 899, 900, 901, 1800, 3600, 7200):
        for a in (10**k, 10**k - 1, 10**k + 1):
            yield ["text", h(a), "10", "=", str(a)]
    for _ in range(400 * TIMES):
        a = some(700)
        count = (a + (a < 0)).bit_length() // 8 + 1
        yield ["bytes", h(a), "=", a.to_bytes(count, "big", signed=True).hex(), abs(a).to_bytes((a.bit_length() + 7) // 8, "little").hex() or "-"]
    for _ in range(500 * TIMES):
        a = random.choice([some(300), number(random.randint(1, 64)) << random.randint(0, 80), (number(54) << 60) + random.randint(-1, 1)])
        yield ["float", h(a), "=", to_float(a)]
    for bits in (1022, 1023, 1024, 1025):
        for a in ((1 << bits) - 1, 1 << bits, ((1 << 54) - 1) << (bits - 54), ((1 << 54) - 1) << (bits - 54) - 1):
            yield ["float", h(a), "=", to_float(a)]


# Numbers that fool one half of the test: strong pseudoprimes to the base 2 (OEIS A001262),
# extra strong Lucas pseudoprimes (A217719), Carmichael numbers (A002997), and one of 397
# digits... of Arnault's kind, made here: p * (k * (p - 1) + 1).
FOOLERS = [2047, 3277, 4033, 4681, 8321, 15841, 29341, 42799, 49141, 52633, 65281, 74665, 80581, 85489, 88357, 90751,
           989, 3239, 5777, 10877, 27971, 29681, 30739, 31631, 39059, 72389, 73919, 75077, 100127, 113573, 125249,
           561, 1105, 1729, 2465, 2821, 6601, 8911, 3215031751, 2152302898747, 3474749660383, 341550071728321,
           3825123056546413051, 318665857834031151167461, 3317044064679887385961981]


def primes():
    for n in list(range(-3, 300)) + FOOLERS:
        yield ["prime", h(n), "=", str(int(is_prime(n)))]
    for bits in [20, 40, 51, 52, 53, 60, 64, 80, 128, 200] * (4 * TIMES) + [512, 1024]:
        n = random.getrandbits(bits) | 1
        yield ["prime", h(n), "=", str(int(is_prime(n)))]
        after = n + 2
        while not is_prime(after):
            after += 2
        yield ["prime", h(after), "=", "1"]
        yield ["next_prime", h(n), "=", h(after)]
        # The product of two primes near each other, a square, and p * (2p - 1).
        yield ["prime", h(after * after), "=", "0"]
        yield ["prime", h(after * (2 * after - 1)), "=", str(int(is_prime(after * (2 * after - 1))))]
        a = random.getrandbits(bits)
        yield ["sqrt_mod", h(a), h(after), "=", str(jacobi(a, after))]
    for k in (2203, 2207):
        yield ["prime", h((1 << k) - 1), "=", str(int(k == 2203))]
    for _ in range(300 * TIMES):
        a, n = some(400), abs(some(400)) | 1
        yield ["jacobi", h(a), h(n), "=", str(jacobi(a, n))]


def slashed(f):
    return h(f.numerator) + "/" + h(f.denominator)


def fractions():
    def one():
        bits = random.choice([4, 10, 60, 300])
        return Fraction(random.getrandbits(bits) * random.choice([1, -1]), random.getrandbits(bits) + 1)

    for _ in range(600 * TIMES):
        a, b = one(), one()
        if random.random() < 0.1:
            b = Fraction(b.numerator, a.denominator)
        yield ["fraction", slashed(a), slashed(b), "=", slashed(a + b), slashed(a - b), slashed(a * b), slashed(a / b) if b else "none", str((a > b) - (a < b)), h(math.trunc(a)), h(math.floor(a)), h(math.ceil(a))]
        n = random.randint(-6, 6) if a else 2
        yield ["fraction_power", slashed(a), str(n), "=", slashed(a**n)]
    for _ in range(400 * TIMES):
        a, places = one(), random.randint(0, 30)
        if random.random() < 0.4:
            a = Fraction(2 * random.randint(-999, 999) + 1, 2 * 10**places)
        out = []
        for how in ROUNDINGS:
            n = rounded(a.numerator * 10**places, a.denominator, how)
            digits = str(abs(n)).rjust(places + 1, "0")
            out.append(("-" if n < 0 else "") + (digits[:-places] + "." + digits[-places:] if places else digits))
        yield ["decimal", slashed(a), str(places), "="] + out
        most = random.choice([1, 2, 10, 1000, 1 << 40])
        yield ["simplest", slashed(a), h(most), "=", slashed(a.limit_denominator(most))]
    for _ in range(500 * TIMES):
        a = one() * Fraction(2) ** random.choice([0, 0, random.randint(-1200, 1100), random.randint(-1080, -1000)])
        yield ["fraction_float", slashed(a), "=", to_float(a.numerator, a.denominator)]
        x = random.choice([random.uniform(-10, 10), random.uniform(0, 1) * 2.0 ** random.randint(-1074, 1023)])
        yield ["float_fraction", float_bits(x), "=", slashed(Fraction(x))]
    for _ in range(300 * TIMES):
        digits = str(random.getrandbits(random.choice([1, 30, 200])))
        point = random.randint(0, len(digits))
        text = random.choice(["", "-", "+"]) + digits[:point] + "." + digits[point:]
        if random.random() < 0.5:
            text += random.choice("eE") + str(random.randint(-60, 60))
        yield ["read", text, "=", slashed(Fraction(text))]


def kept(f, bits, how):
    """The fraction f rounded to so many bits, and its side."""
    if f == 0:
        return f, "exact"
    size = abs(f)
    exponent = size.numerator.bit_length() - size.denominator.bit_length() - bits
    step = Fraction(2) ** exponent
    if size / step >= 1 << bits:
        step *= 2
    n = rounded((f / step).numerator, (f / step).denominator, how)
    found = n * step
    return found, "exact" if found == f else "below" if found < f else "above"


def in_bits(f):
    """A fraction whose denominator is a power of two, as its bits, p and an exponent."""
    if f == 0:
        return "0p0"
    zeros = (f.numerator & -f.numerator).bit_length() - 1
    return h(f.numerator >> zeros) + "p" + str(zeros - (f.denominator.bit_length() - 1))


def scientific(f, digits, how):
    if f == 0:
        return "0" + ("." + "0" * (digits - 1) if digits > 1 else "") + "e0"
    ten = 0
    while abs(f) >= Fraction(10) ** (ten + 1):
        ten += 1
    while abs(f) < Fraction(10) ** ten:
        ten -= 1
    n = f / Fraction(10) ** (ten - digits + 1)
    n = rounded(n.numerator, n.denominator, how)
    if abs(n) == 10**digits:
        n, ten = n // 10, ten + 1
    text = str(abs(n))
    return ("-" if n < 0 else "") + text[0] + ("." + text[1:] if digits > 1 else "") + "e" + str(ten)


def shortest(x):
    """What repr says of a Float, always with an exponent."""
    _, digits, exponent = decimal.Decimal(repr(x)).as_tuple()
    text = "".join(map(str, digits))
    ten, text = len(text) + exponent - 1, text.rstrip("0")
    return ("-" if x < 0 else "") + text[0] + ("." + text[1:] if len(text) > 1 else "") + "e" + str(ten)


def floats():
    def one(bits):
        n = number(random.randint(1, bits)) or 1
        return Fraction(n * random.choice([1, -1])) * Fraction(2) ** random.choice([0, -bits, random.randint(-2 * bits, bits)])

    for _ in range(700 * TIMES):
        bits = random.choice([1, 2, 5, 24, 52, 53, 100, 104, 300])
        a, how = kept(one(bits), bits, "down")[0], random.choice(ROUNDINGS)
        n = random.choice([some(400), random.randint(-99, 99)]) or 1
        out = []
        for f in (a + n, a - n, a * n, a / n):
            found, side = kept(f, bits, how)
            out += [in_bits(found), side]
        yield ["with_int", in_bits(a), str(bits), h(n), how, "="] + out + [str((a > n) - (a < n))]

        f = Fraction(one(60).numerator, abs(one(bits).numerator))
        found, side = kept(f, bits, how)
        yield ["from_fraction", slashed(f), str(bits), how, "=", in_bits(found), side]

        a = abs(a)
        if random.random() < 0.3:
            a = a * a
        exponent = 4 * bits + 60
        size = a * 4**exponent
        root = math.isqrt(size.numerator // size.denominator)
        exact = Fraction(root, 2**exponent)
        if exact * exact != a:
            exact += Fraction(1, 2 ** (exponent + 1))
        found, side = kept(exact, bits, how)
        yield ["sqrt", in_bits(a), str(4 * bits), str(bits), how, "=", in_bits(found), side]
    for _ in range(400 * TIMES):
        a, places, digits = one(random.choice([5, 53, 200])), random.randint(0, 12), random.randint(1, 12)
        if random.random() < 0.3:
            a = Fraction(2 * random.randint(-999, 999) + 1, 2 ** random.randint(1, 5))
        for how in random.sample(ROUNDINGS, 3):
            n = rounded(a.numerator * 10**places, a.denominator, how)
            text = str(abs(n)).rjust(places + 1, "0")
            text = ("-" if n < 0 else "") + (text[:-places] + "." + text[-places:] if places else text)
            yield ["digits", in_bits(a), how, str(places), str(digits), "=", text, scientific(a, digits, how), h(rounded(a.numerator, a.denominator, how)), slashed(a)]
        x = struct.unpack(">d", struct.pack(">Q", random.getrandbits(63)))[0]
        if x and x - x == 0 and abs(x) > 2.3e-308:
            yield ["shortest", float_bits(x), "=", shortest(x), h(Fraction(x).numerator) if x == int(x) else "-"]


def formats():
    for _ in range(900 * TIMES):
        sign, align = random.choice("-+ "), random.choice(["<", ">", "^", "0"])
        width, group = random.choice([0, random.randint(0, 45)]), random.choice(["", ","])
        layout = ("" if align == "0" else align) + sign + "%s" + ("0" if align == "0" else "") + (str(width) if width else "") + group
        words = {"<": "left", ">": "right", "^": "center", "0": "zeros"}[align], {"-": "minus", "+": "plus", " ": "space"}[sign], str(width), "comma" if group else "none"
        n = some(120)
        yield ["int", h(n), *words, "10", "false", "="] + [ascii_of(format(n, layout % ""))]
        base, letter = random.choice([(2, "b"), (8, "o"), (16, "x"), (16, "X")])
        prefix = random.choice(["", "#"])
        under = "_" if group else ""
        yield ["int", h(n), words[0], words[1], str(width), "under" if group else "none", str(base) + ("X" if letter == "X" else ""), "true" if prefix else "false", "=", ascii_of(format(n, (layout % prefix).rstrip(",") + under + letter))]
        f, places = Fraction(some(100), 1 + abs(some(90))), random.randint(0, 9)
        yield ["fraction", slashed(f), *words, str(places), "=", ascii_of(format(f, (layout % "").replace(sign, sign + "z", 1) + "." + str(places) + "f"))]


def ascii_of(text):
    """Spaces would cut the line."""
    return text.replace(" ", "~")


for name, cases in (("integers", integers), ("bits", bits), ("powers", powers), ("texts", texts), ("primes", primes), ("fractions", fractions), ("floats", floats), ("formats", formats)):
    lines = "".join(" ".join(case) + "\n" for case in cases())
    # No time in the header, so the same seed makes the same file.
    with open(os.path.join(FOLDER, name + ".txt.gz"), "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", filename="", mtime=0) as out:
        out.write(lines.encode())
    print(name, lines.count("\n"), "cases")
