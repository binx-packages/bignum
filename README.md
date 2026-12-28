# bignum

Whole numbers of any size and exact fractions, for [BinX](https://binx-lang.org). What Go has in `math/big` (`Int` and `Rat`) and Rust in `num-bigint`, `num-rational` and `num-integer`, in one package.

```binx
import bignum

fn main() -> ! {
  let n = bignum.parse("123456789012345678901234567890")?
  print(n.add(1).text())                             // 123456789012345678901234567891
  print(n.divide(7)?.text())                         // 17636684144620811271604938270
  print(bignum.of(2).power(100)?.text())             // 1267650600228229401496703205376
  print(bignum.factorial(30)?.text())                // 265252859812191058636308480000000

  let third = bignum.fraction(1, 3)?
  print(third.add(third).add(third).text())          // 1
  print(third.decimal_text(5, "half-up")?)           // 0.33333
}
```

- **Exact.** Compared with Python on 12,155 cases in every test run, and on some 190,000 more with other seeds while it was written.
- **Fast on long numbers.** Two numbers of 100,000 digits multiply in 0.75 ms, 3 times faster than Go and 4 times faster than Rust. On numbers of 128 bits it's 2 to 6 times slower than they are: [the whole table](#speed).
- **Made for text from outside.** A limit on the digits, a time that hardly grows faster than the length, and failures with the reason.
- **Not for secret keys.** The time an operation takes says something about its numbers: [read why](#not-for-secret-keys).

It's written in BinX only, and asks for no permission.

## Installing

```sh
binx add github.com/binx-packages/bignum
```

## Contents

- [Two types](#two-types)
- [Making a number](#making-a-number)
- [Text from outside](#text-from-outside)
- [Calculating](#calculating)
- [Dividing and rounding](#dividing-and-rounding)
- [Comparing](#comparing)
- [Powers and roots](#powers-and-roots)
- [Divisors, and calculating modulo](#divisors-and-calculating-modulo)
- [Primes](#primes)
- [Bits](#bits)
- [Counting](#counting)
- [Random numbers](#random-numbers)
- [Back to other types](#back-to-other-types)
- [Fractions](#fractions)
- [Settings and limits](#settings-and-limits)
- [Not for secret keys](#not-for-secret-keys)
- [Compared with Go and Rust](#compared-with-go-and-rust)
- [Speed](#speed)
- [How it works](#how-it-works)
- [Limits](#limits)
- [Tests](#tests)

## Two types

`BigInt` is a whole number of any size, and `Fraction` one whole number over another. Both are values, like an Int: nothing changes them, and each function gives a new one.

BinX has no operators for types of a package, so `a + b` is `a.add(b)`. Where a function takes a `BigInt`, it takes an Int too: `n.add(1)`. Where one takes a `Fraction`, it takes an Int, a `BigInt` or a Decimal.

A number goes into a text with `.text()`: `"{n.text()} stars"`. In the examples below, the comment says what `.text()` gives.

A calculation that can't fail gives its answer. One that can (a division by zero, a root of a number below 0) gives a result, so it wants a `?`. All these failures are of the kind `Invalid`, and their text says what was wrong: in a web server, that's a 422 for the client.

## Making a number

```binx
bignum.of(42)                                        // 42
bignum.parse("-1234")?                               // -1234
bignum.parse_base("ff", 16)?                         // 255
bignum.from_digits([12, 34], 100)?                   // 1234
bignum.from_float(1e22)?                             // 10000000000000000000000
bignum.from_decimal(120.00)?                         // 120
bignum.from_bytes("Hi".to_bytes(), "big")            // 18537
bignum.from_signed_bytes("Hi".to_bytes(), "little")  // 26952
bignum.ZERO                                          // 0
```

`ONE`, `TWO` and `TEN` are there too.

| Function | What it reads |
|---|---|
| `of(n)` | An Int. `n.big()` is the same |
| `parse(text)` | Digits in base 10, with a `+` or a `-` before them or not |
| `parse_base(text, base)` | The same in a base from 2 to 36. After 9 come letters, small or capital |
| `parse_with(text, settings)` | The same with [settings](#settings-and-limits): underscores, `0x`, the most digits |
| `from_digits(digits, base)` | A list of digits from the highest, in a base from 2 to 256 |
| `from_float(x)` | A Float. Fails when it isn't whole: `2.5`, `NaN` |
| `from_decimal(d)` | A Decimal. Fails when it isn't whole |
| `from_bytes(bytes, order)` | Bytes as a number from 0 up |
| `from_signed_bytes(bytes, order)` | Bytes as computers keep an Int (two's complement): below 0 when the highest bit is 1. This is what certificates and Java's `BigInteger` have |

The order of the bytes is `"big"` (the highest first: networks, keys, Java) or `"little"` (the lowest first: files of Intel and ARM computers).

## Text from outside

`parse` says no to everything that isn't a number, and says why:

```binx
match bignum.parse("514-555") {
  ok(n) -> print(n.text())
  err(e) -> print(e.message)      // "514-555" isn't a whole number in base 10
}
```

It takes no spaces, no commas and no digits of other alphabets. A text of more than 100,000 digits is refused before any work. That many digits take 3 ms to read and 8 ms to write. Python does this work digit by digit up to 4,300 digits and then stops, because of the same danger.

What you do with the number afterwards has a cost too. `power`, `shift_left`, `factorial` and their like refuse an answer of more than 64 million bits. But some work is slow on numbers that are only long: at 2,048 bits, `power_mod` takes 5 ms and `is_prime` 14 ms, and each time the length doubles they take up to 8 times more: at 10,000 digits, `power_mod` takes 7 seconds. For numbers from a client, check `n.bit_length()` first.

## Calculating

```binx
bignum.of(7).add(5)                  // 12
bignum.of(7).subtract(9)             // -2
bignum.of(7).multiply(-6)            // -42
bignum.of(12).square()               // 144
bignum.of(7).negate()                // -7
bignum.of(-7).abs()                  // 7
bignum.of(-7).sign()                 // -1
bignum.of(-7).is_odd()               // true
```

`sign()` is -1, 0 or 1. `is_zero`, `is_negative`, `is_positive`, `is_even` and `is_odd` answer yes or no.

## Dividing and rounding

```binx
bignum.of(-7).divide(2)?                             // -3
bignum.of(-7).remainder(2)?                          // -1
bignum.of(-7).modulo(2)?                             // 1
bignum.of(-7).divided(2, "floor")?.quotient          // -4
bignum.of(-7).divided(2, "floor")?.remainder         // 1
bignum.of(23).to_multiple(5, "ceiling")?             // 25
bignum.of(23).is_multiple_of(5)                      // false
```

- `divide` and `remainder` do what `/` and `%` do with two Ints: toward zero.
- `modulo` is never below 0. Hours of a clock and days of a week want this one.
- `divided(by, rounding)` gives both, rounded as you say, and `quotient * by + remainder` is always the number you had. `divided_euclid(by)` gives both with a remainder that's never below 0.

The ways to round are an enum, `Rounding`, that the editor completes:

| | 7 / 2 | -7 / 2 | 5 / 2 |
|---|---|---|---|
| `"down"`, toward zero | 3 | -3 | 2 |
| `"up"`, away from zero | 4 | -4 | 3 |
| `"floor"`, to the number below | 3 | -4 | 2 |
| `"ceiling"`, to the number above | 4 | -3 | 3 |
| `"half-up"`, the nearest, and a half away from zero | 4 | -4 | 3 |
| `"half-down"`, the nearest, and a half toward zero | 3 | -3 | 2 |
| `"half-even"`, the nearest, and a half to the even one | 4 | -4 | 2 |

## Comparing

`==` compares two `BigInt`. The others take an Int too:

```binx
bignum.of(5).equals(5)               // true
bignum.of(5).less_than(6)            // true
bignum.of(5).at_least(6)             // false
bignum.of(5).compare(6)              // -1
bignum.of(-5).compare_abs(4)         // 1
bignum.of(5).max(8)                  // 8
```

Also `greater_than`, `at_most` and `min`. `compare` gives -1, 0 or 1, and `compare_abs` compares without the signs.

## Powers and roots

```binx
bignum.of(3).power(40)?                              // 12157665459056928801
bignum.of(3).power_mod(1000, 7)?                     // 4
bignum.of(3).power_mod(-1, 7)?                       // 5
bignum.of(3).inverse_mod(7)?                         // 5
bignum.of(17).sqrt()?                                // 4
bignum.of(49).is_square()                            // true
bignum.of(-30).cbrt()                                // -3
bignum.of(1000000).root(6)?                          // 10
bignum.of(10).sqrt_mod(13)?                          // 7
```

- `power_mod(exponent, modulus)` never works out the whole power, so the exponent can be a long number. The answer is from 0 to `modulus - 1`, whatever the signs.
- `inverse_mod(m)` is the `x` for which `n * x` is 1 modulo `m`. It fails when there's none.
- Roots go down to a whole number, toward zero.
- `sqrt_mod(prime)` is an `x` whose square is this number modulo a prime. The other one is `prime - x`. `jacobi(n)` says if there's one.
- `power_within(exponent, most_bits)` is `power` with a limit of yours.

## Divisors, and calculating modulo

```binx
bignum.of(12).gcd(18)                // 6
bignum.of(4).lcm(6)                  // 12
bignum.of(240).gcd_shares(46).x      // -9
bignum.of(240).gcd_shares(46).y      // 47
```

`gcd_shares` is the extended Euclidean algorithm: `240 * -9 + 46 * 47` is 2, their `gcd`.

## Primes

```binx
bignum.of(97).is_prime()                             // true
bignum.of(1000000).next_prime()                      // 1000003
bignum.of(97).is_prime_after(32)?                    // true
```

`is_prime` does the test of Baillie, PSW: Miller-Rabin with the base 2, and a strong Lucas test. It's never wrong when it says no, nor below 2^64. Above that, nobody has ever found a number that fools it, though some should exist. For numbers that an enemy chose, `is_prime_after(32)` adds 32 rounds of Miller-Rabin with random bases.

`bignum.random_prime(bits)` makes one.

## Bits

A number below 0 reads as an Int does, with ones for ever above its highest bit:

```binx
bignum.of(12).bit_and(10)            // 8
bignum.of(12).bit_or(10)             // 14
bignum.of(12).bit_xor(10)            // 6
bignum.of(12).bit_and_not(10)        // 4
bignum.of(12).bit_not()              // -13
bignum.of(1).shift_left(70)?         // 1180591620717411303424
bignum.of(-5).shift_right(1)?        // -3
bignum.of(5).bit(2)                  // true
bignum.of(5).with_bit(1, true)?      // 7
bignum.of(5).with_bit_turned(0)?     // 4
bignum.of(255).bit_length()          // 8
bignum.of(255).count_ones()          // 8
bignum.of(40).trailing_zeros()       // 3
bignum.of(7).trailing_ones()         // 3
```

`bit_length` and `count_ones` look at the size, without the sign.

## Counting

```binx
bignum.factorial(20)?                                // 2432902008176640000
bignum.binomial(49, 6)?                              // 13983816
bignum.multinomial([1, 4, 4, 2])?                    // 34650
bignum.product_of_range(10, 12)?                     // 1320
bignum.sum([bignum.of(1), bignum.of(2)])             // 3
bignum.product([bignum.of(3), bignum.of(4)])         // 12
```

`binomial(49, 6)` is the number of ways to choose 6 balls out of 49, and `multinomial([1, 4, 4, 2])` the ways to order the letters of MISSISSIPPI. `product` multiplies two by two, which is much faster than one after the other when the list is long.

## Random numbers

```binx
let ticket = bignum.random_below(1000000)?           // from 0 to 999999
let dice = bignum.random_between(1, 6)?              // from 1 to 6
let id = bignum.random_bits(128)?                    // from 0 to 2^128 - 1
let prime = bignum.random_prime(256)?                // of exactly 256 bits
```

They come from the operating system's secure source, and each number is as likely as the others.

## Back to other types

```binx
bignum.of(-1234).text()                              // -1234
bignum.of(255).text_base(16)?                        // ff
bignum.of(1234).to_float()                           // 1234.0
bignum.of(258).to_bytes("big").hex()                 // 0102
bignum.of(258).to_bytes_of(4, "little")?.hex()       // 02010000
bignum.of(-300).to_signed_bytes("big").hex()         // fed4
```

- `to_int()` and `to_decimal()` give `none` when the number doesn't fit: over 9,223,372,036,854,775,807, or over 38 digits.
- `to_float()` is the nearest Float, and `inf` when the number is over the biggest one.
- `to_bytes(order)` has no zeros in front and no sign. `to_bytes_of(count, order)` fills up to a size, for a format with fixed widths, and fails when the number needs more.
- `digits(base)` gives the digits as a list of Ints, from the highest, in a base from 2 to 256.
- `n.limbs` and `n.negative` are how the number is kept (see [How it works](#how-it-works)). Read them if you like, but make numbers with the functions above.

## Fractions

```binx
bignum.fraction(6, -8)?                              // -3/4
bignum.parse_fraction("3/4")?                        // 3/4
bignum.parse_fraction("0.75")?                       // 3/4
bignum.parse_fraction("-1.5e-3")?                    // -3/2000
bignum.fraction_from_float(0.1)?                     // 3602879701896397/36028797018963968
bignum.of(3).fraction()                              // 3
```

A fraction is always in its shortest form, with a denominator from 1 up, so `==` compares two of them. A Float isn't what its text says, as the example shows: for 0.1, use a Decimal (`price.fraction()`) or a text.

```binx
let f = bignum.fraction(-7, 2)?
f.add(1)                             // -5/2
f.subtract(1)                        // -9/2
f.multiply(4)                        // -14
f.divide(3)?                         // -7/6
f.remainder(1)?                      // -1/2
f.power(-2)?                         // 4/49
f.reciprocal()?                      // -2/7
f.negate()                           // 7/2
f.abs()                              // 7/2
f.floor()                            // -4
f.ceil()                             // -3
f.trunc()                            // -3
f.after_point()                      // -1/2
f.round("half-even")                 // -4
f.is_whole()                         // false
f.numerator                          // -7
f.denominator                        // 2
```

It compares as a `BigInt` does: `compare`, `equals`, `less_than`, `greater_than`, `at_least`, `at_most`, `min`, `max`, and has `sign`, `is_zero`, `is_negative` and `is_positive`.

As decimals, with the places that you choose:

```binx
let share = bignum.fraction(2, 3)?
share.text()                         // 2/3
share.decimal_text(5, "half-up")?    // 0.66667
share.to_decimal(2, "half-up")?      // 0.67
share.to_float()                     // 0.6666666666666666
```

- `decimal_places()` says how many places write it exactly: 3 for `3/8`, and `none` for `1/3`, whose decimals never end.
- `simplest(most)` is the nearest fraction whose denominator is at most `most`:

```binx
bignum.parse_fraction("3.14159265")?.simplest(10)?   // 22/7
bignum.parse_fraction("3.14159265")?.simplest(1000)? // 355/113
```

## Settings and limits

`parse_with` and `parse_fraction_with` take a `Reading`. Say only what you change:

```binx
let how = bignum.Reading(underscores: true, prefixes: true)
bignum.parse_with("1_000_000", how)?                 // 1000000
bignum.parse_with("0xff", how)?                      // 255
```

| Setting | Without it | What it does |
|---|---|---|
| `base` | 10 | The base of the digits, from 2 to 36. Fractions are always in base 10 |
| `most_digits` | 100,000 | A longer text is refused. In a fraction, the zeros that an exponent adds count too |
| `underscores` | `false` | Takes `1_000`: an underscore between two digits |
| `prefixes` | `false` | Takes `0x`, `0o` and `0b`, which say the base. Whole numbers only |

Three constants say the limits: `MOST_DIGITS` (100,000), `MOST_BITS` (64 million bits, 19 million digits, the longest answer of `power`, `shift_left`, `factorial`, `random_bits` and their like) and `MOST_PLACES` (a million, for `decimal_text`). For `power`, `power_within` takes another. `add` and `multiply` have no limit: their answers are as long as what you give them.

Raise `most_digits` with care for fractions. A million digits as a whole number take 50 ms, but a fraction of two such numbers has to lose their common divisors, and that takes 18 seconds. With 100,000 digits, it's 0.2 seconds.

## Not for secret keys

**Don't use this package with private keys**: RSA, Diffie-Hellman, elliptic curves, signatures. Its operations take more or less time depending on the numbers, and someone who measures many of them can work out a secret. The memory isn't wiped either. Go says the same of `math/big`. Use BinX's `crypto` module, or a library made for this.

Public numbers are fine: checking a signature with a public key, ids, puzzles, learning.

## Compared with Go and Rust

Everything that Go's `Int` and `Rat` do, and what `num-bigint`, `num-integer` and `num-rational` do, has a function here, but for what [Limits](#limits) lists.

| Here | Go `math/big` | Rust `num-*` |
|---|---|---|
| `parse`, `parse_base` | `SetString` | `parse`, `from_str_radix` |
| `text`, `text_base` | `String`, `Text` | `to_string`, `to_str_radix` |
| `divide`, `remainder` | `Quo`, `Rem` | `/`, `%` |
| `divided_euclid`, `modulo` | `Div`, `Mod`, `DivMod` | `div_euclid`, `rem_euclid` |
| `divided(by, "floor")` | – | `div_mod_floor` |
| The seven roundings | – | floor and ceiling |
| `to_multiple` | – | `next_multiple_of`, `prev_multiple_of` |
| `power_mod`, `inverse_mod` | `Exp`, `ModInverse` | `modpow`, `modinv` |
| `gcd`, `gcd_shares`, `lcm` | `GCD`, no `lcm` | `gcd`, `extended_gcd`, `lcm` |
| `sqrt`, `cbrt`, `root` | `Sqrt` only | `sqrt`, `cbrt`, `nth_root` |
| `is_prime`, `next_prime`, `random_prime` | `ProbablyPrime`, `rand.Prime` | – |
| `sqrt_mod`, `jacobi` | `ModSqrt`, `Jacobi` | – |
| `binomial`, `product_of_range` | `Binomial`, `MulRange` | `binomial` |
| `factorial`, `multinomial` | – | `multinomial` |
| `to_bytes_of` | `FillBytes` | – |
| `to_signed_bytes`, `from_signed_bytes` | – | `to_signed_bytes_be`, `from_signed_bytes_be` |
| `with_bit`, `trailing_zeros` | `SetBit`, `TrailingZeroBits` | `set_bit`, `trailing_zeros` |
| `random_below`, `random_between` | `rand.Int` | `gen_bigint_range` |
| `fraction`, `parse_fraction` | `NewRat`, `Rat.SetString` | `BigRational::new`, no decimals in a text |
| `decimal_text` | `FloatString`, half away from zero | – |
| `decimal_places` | `FloatPrec` | – |
| `simplest` | – | `approximate_float`, from a Float |

## Speed

Each operation makes a new number. 128 bits are 39 digits, and 2,048 bits, 617. On an Apple M1:

| 128 bits | bignum | tuned | Go | Rust |
|---|---|---|---|---|
| Add | 57 ns | 53 ns | **25 ns** | 51 ns |
| Multiply | 92 ns | 80 ns | 33 ns | **27 ns** |
| Square | 84 ns | 72 ns | 32 ns | **27 ns** |
| Divide 256 bits by 128 | 427 ns | 397 ns | 134 ns | **102 ns** |
| To text | 229 ns | 214 ns | 165 ns | **110 ns** |
| From text | 275 ns | 244 ns | 288 ns | **73 ns** |
| Square root | 580 ns | 519 ns | 343 ns | **158 ns** |
| `gcd` | 1.10 µs | 0.98 µs | **0.53 µs** | 1.64 µs |
| `power_mod` | 20.5 µs | 20.5 µs | **6.5 µs** | 8.2 µs |
| `inverse_mod` | 3.05 µs | 2.81 µs | **0.79 µs** | 12.2 µs |
| Add two fractions | 3.30 µs | 2.93 µs | **1.33 µs** | 5.58 µs |

| 2,048 bits | bignum | tuned | Go | Rust |
|---|---|---|---|---|
| Add | 92 ns | 92 ns | **48 ns** | 102 ns |
| Multiply | 1.10 µs | 1.04 µs | **0.52 µs** | 0.95 µs |
| Square | 0.79 µs | 0.73 µs | **0.43 µs** | 0.95 µs |
| Divide 4,096 bits by 2,048 | 3.17 µs | 3.17 µs | **1.13 µs** | 2.50 µs |
| To text | 6.10 µs | 5.86 µs | **3.19 µs** | 4.96 µs |
| From text | 3.66 µs | 3.30 µs | 3.90 µs | **1.21 µs** |
| Square root | 4.39 µs | 4.39 µs | 5.71 µs | **3.99 µs** |
| `gcd` | 27.3 µs | 25.4 µs | **10.3 µs** | 42.1 µs |
| `power_mod` | 5.00 ms | 4.75 ms | **2.85 ms** | 3.71 ms |
| `inverse_mod` | 46.9 µs | 44.9 µs | **14.9 µs** | 477 µs |

| 100,000 digits | bignum | tuned | Go | Rust |
|---|---|---|---|---|
| Add | 6.84 µs | 8.79 µs | **4.44 µs** | 9.05 µs |
| Multiply | 0.75 ms | **0.72 ms** | 2.34 ms | 3.17 ms |
| Square | 0.50 ms | **0.47 ms** | 1.52 ms | 3.13 ms |
| Divide 200,000 digits by 100,000 | 4.00 ms | **3.62 ms** | 4.73 ms | 8.62 ms |
| To text | 8.00 ms | 7.50 ms | **3.90 ms** | 8.17 ms |
| From text | 2.62 ms | **2.50 ms** | 7.14 ms | 9.28 ms |
| Square root | **2.38 ms** | **2.38 ms** | 25.3 ms | 27.2 ms |
| `gcd` | 187 ms | 159 ms | **68.9 ms** | 545 ms |

| Others | bignum | tuned | Go | Rust |
|---|---|---|---|---|
| `is_prime` of 2^521 - 1 | 0.81 ms | 0.78 ms | **0.31 ms** | – |
| `factorial(1000)` | 29.3 µs | **26.4 µs** | 41.3 µs | 49.5 µs |
| 1/3 + 2/7 | 244 ns | 244 ns | **174 ns** | 280 ns |

"bignum" is the default build. "Tuned" is `--unchecked --no-preempt`, which turns off the checks of overflow and of list indexes. It changes little, because the arithmetic already runs in the loops that the compiler hands to LLVM.

**Where it wins, and why.** Long numbers are multiplied with a Fourier transform. Go and Rust stop at Karatsuba and Toom-3, whose time grows faster. Division, square roots and reading a text are made of products, so they win too.

**Where it loses, and why.** At 2,048 bits Go is 2 times faster, because it's written in assembly around an instruction that BinX can't reach: 64 bits by 64 bits, with all 128 bits of the answer. At 128 bits, the arithmetic is short and the rest counts: a new list for each number, and calls into the compiled loops, some 30 ns each. If your numbers fit in 38 digits, a Decimal is faster than all of this.

How it was measured: `bench/run.sh`, Go 1.25.4, num-bigint 0.4.8, three rounds taking turns, the best of each, and the three programs give the same answers. The computer was shared with other work (load average 6 to 13): earlier rounds agreed within 10%, but measure again before you rely on small differences. The clock of BinX counts milliseconds, so each number is the average over 15 ms or more.

## How it works

A number is a sign and a list of limbs: digits in base 2^52, the lowest first.

**Why 52 bits.** BinX multiplies two Ints of 64 bits and keeps the lower 64 bits of the answer. The upper ones, which long multiplication needs, are lost. So each column of a product is added up twice: once in Ints, which keep the low 64 bits exactly, and once in Floats, which keep the high ones and are wrong by a little. The two together give the exact sum, as long as the Floats are wrong by less than half of 2^64, and [`limbs/limb.bx`](limbs/limb.bx) proves that up to 112 products. A Float has 53 bits, so a limb of 52 fits.

The others were measured too, on a product of 2,048 bits: 1.0 µs with 52 bits, 1.3 to 1.6 µs with digits of 24 bits in Floats, 2.1 µs with 28 bits in Ints, 2.3 µs with limbs of 64 bits cut in halves, 4.9 µs with limbs of 32 bits.

**Multiplying.** Column by column up to 4 limbs, the school's way up to 112 (5,824 bits), Karatsuba up to 180, and then a Fourier transform on Floats. The transform's digits are as wide as a bound on its rounding allows, so its answer is exact and not only likely: the proof is at the top of [`limbs/fourier.bx`](limbs/fourier.bx). Every size was measured with `bench/sizes.bx`.

**The rest.** Division goes the school's way up to 900 limbs, and then multiplies by an inverse found with Newton's method. `gcd` is Lehmer's. `power_mod` is Montgomery's, with a sliding window. Texts are cut in halves again and again, so reading and writing cost little more than some products.

## Limits

- **It isn't constant-time**, so it isn't for secret keys: [above](#not-for-secret-keys).
- **Never decode JSON from outside into a type with a `BigInt` or a `Fraction` field.** BinX has no private fields, so `json.decode` would fill the limbs with whatever the text says, and such a number can stop the program or make it run for ever. Make the field a String, and use `parse` and `.text()`. JSON numbers lose their last digits in many languages anyway, so a text is the usual way to send them.
- **No floats of any precision**, like Go's `big.Float`: no sines or logarithms. A `Fraction` with `decimal_text` is exact, and covers sums, products and divisions.
- **No operators**: `a.add(b)`, and not `a + b`. The language has none for types of a package.
- **No changing in place.** Go's `z.Add(x, y)` uses the memory of `z` again. Here each operation makes a list.
- **One type, with a sign.** Rust has `BigUint` too. Here, `is_negative()` tells.
- **`gcd` has no fast way for very long numbers.** Neither have Go and Rust. 100,000 digits take 0.2 s, and a million, 18 s. Fractions of long numbers pay this at each step.
- **The longest answers** of powers, shifts and factorials have 64 million bits. `add` and `multiply` can go on.
- **`Rat.SetString`'s hexadecimal fractions** (`0x1.8p3`) aren't read. Nor does `text_base` write the `0x`.
- **`to_float` doesn't say on which side it rounded**, as Go's `Float64` does. Compare `fraction_from_float(x)?` with the number to know. There's no Float of 32 bits.
- **No widths nor signs in the text**, as Go's `%+20d`: use `pad_left`.
- **No list of divisors, no factoring.**

## Tests

```sh
./test.sh
```

39 tests, and every line of the package runs. `./test.sh` is `binx test --coverage --min 100`.

| File in `tests/` | What it checks |
|---|---|
| `integers_test.bx`, `bits_test.bx`, `powers_test.bx`, `texts_test.bx`, `primes_test.bx`, `fractions_test.bx` | 12,155 cases against Python's `int` and `fractions`: random numbers, all ones, powers of two, long runs of the same bit, and lengths around each change of method |
| `api_test.bx`, `fraction_api_test.bx` | Each function on a small number, and the text of each failure |
| `kernels_test.bx` | Very long products and divisions, each half of the prime test, a long gap between primes |
| `hostile_test.bx` | 20,000 random texts, texts of a million digits, the slowest fraction that a text can ask for |

`tools/vectors.py` writes the cases, with another seed and as many as you want: see [CONTRIBUTING.md](CONTRIBUTING.md). `examples/montreal.bx` is a program that uses most of the package.

## License

Apache-2.0: see [LICENSE](LICENSE) and [NOTICE](NOTICE).
