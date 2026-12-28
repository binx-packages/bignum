# bignum

Whole numbers of any size, exact fractions, and floats of any precision, for [BinX](https://binx-lang.org). What Go has in `math/big` (`Int`, `Rat` and `Float`) and Rust in `num-bigint`, `num-rational` and `num-integer`, in one package.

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

  print(bignum.big_float(2, 200)?.sqrt()?.text())    // 1.41421356237309504880168872420969807856967187537694807317668
  print(n.format(bignum.Format(group: " "))?)        // 123 456 789 012 345 678 901 234 567 890
}
```

- **Exact.** Compared with Python and Go on 21,710 cases in every test run, and on some 900,000 more with other seeds while it was written.
- **Fast on long numbers.** Two numbers of 100,000 digits multiply in 0.75 ms, 3 times faster than Go and 4 times faster than Rust. On numbers of 128 bits it takes 1 to 4 times as long as the faster of the two: [the whole table](#speed).
- **Made for text from outside.** A limit on the digits, a time that hardly grows faster than the length, and failures with the reason.
- **Not for secret keys.** The time an operation takes says something about its numbers: [read why](#not-for-secret-keys).

It's written in BinX only, and asks for no permission.

## Installing

```sh
binx add github.com/binx-packages/bignum
```

## Contents

- [Three types](#three-types)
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
- [Floats of any precision](#floats-of-any-precision)
- [Writing for people](#writing-for-people)
- [Settings and limits](#settings-and-limits)
- [Not for secret keys](#not-for-secret-keys)
- [Compared with Go and Rust](#compared-with-go-and-rust)
- [Speed](#speed)
- [How it works](#how-it-works)
- [Limits](#limits)
- [Tests](#tests)

## Three types

`BigInt` is a whole number of any size, and `Fraction` one whole number over another: both are exact. `BigFloat` is a Float with as many bits as you say, and it rounds as a Float does. They're values, like an Int: nothing changes them, and each function gives a new one.

BinX has no operators for types of a package, so `a + b` is `a.add(b)`. Where a function takes a `BigInt`, it takes an Int too: `n.add(1)`. Where one takes a `Fraction`, it takes an Int, a `BigInt` or a Decimal. Where one takes a `BigFloat`, it takes an Int or a `BigInt`.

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

It takes no spaces, no commas and no digits of other alphabets. A text of more than 100,000 digits is refused before any work. That many digits take 3 ms to read and 7 ms to write. Python does this work digit by digit up to 4,300 digits and then stops, because of the same danger.

What you do with the number afterwards has a cost too. `power`, `shift_left`, `factorial` and their like refuse an answer of more than 64 million bits. But some work is slow on numbers that are only long: at 2,048 bits, `power_mod` takes 4 ms and `is_prime` 12 ms, and each time the length doubles they take up to 8 times more: at 10,000 digits, `power_mod` takes 7 seconds. For numbers from a client, check `n.bit_length()` first.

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
- `to_float()` is the nearest Float, and `inf` when the number is over the biggest one. `nearest_float()` says on which side of the number it is too: its `value` is the Float, and its `side` is `"below"`, `"exact"` or `"above"`. A `Fraction` and a `BigFloat` have both functions.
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

## Floats of any precision

A `BigFloat` keeps as many bits as you ask for, from 1 to 64 million, and a power of two. 53 bits are a Float, 113 a Float of 128 bits, and each decimal digit needs 3.33 bits: 200 bits are 60 digits.

```binx
bignum.big_float(2, 100)?                            // 2
bignum.big_float(0.1, 100)?                          // 0.1000000000000000055511151231258
bignum.big_float(bignum.fraction(1, 3)?, 100)?       // 0.3333333333333333333333333333335
bignum.parse_float("0.1", 100)?                      // 0.1
bignum.parse_float("-1.5e-3", 53)?                   // -0.0015
bignum.parse_float("1e1000000", 53)?                 // 1e1000000
```

`big_float(x, precision)` takes an Int, a Float, a Decimal, a `BigInt`, a `Fraction` or another `BigFloat`. The second line has the digits of the Float that's nearest to 0.1: write numbers like that as a text or a Decimal.

```binx
let x = bignum.big_float(1.5, 53)?
x.add(1)                             // 2.5
x.subtract(2)                        // -0.5
x.multiply(-3)?                      // -4.5
x.divide(4)?                         // 0.375
x.square()?                          // 2.25
x.sqrt()?                            // 1.224744871391589
x.negate()                           // -1.5
x.times_power_of_two(10)?            // 1536
```

**Rounding.** Every answer is the exact one, rounded once. It has the bits of the longer of the two numbers, and rounds the way the first one says: `"half-even"`, unless you ask for another of the [seven roundings](#dividing-and-rounding). Both are fields, `x.precision` and `x.rounding`, and `with_precision(bits)?` and `with_rounding(way)` give the same number with others. `x.side` says where the last function left the number, next to the exact answer: `"below"`, `"exact"` or `"above"`. `is_exact()` is the short way to ask.

```binx
let down = bignum.big_float_with(1, bignum.FloatSettings(precision: 24, rounding: "down"))?
let third = down.divide(3)?
third                                // 0.3333333
third.is_exact()                     // false
third.with_precision(5)?             // 0.33
```

**No infinity, no `NaN`, no -0.** In Go, a division by 0 gives `+Inf`, and a mistake goes on to the end of the program. Here a division by 0, a root below 0, and an answer with an exponent over 2,147,483,647 either way (Go's limits) fail where they happen, with their reason. That's why `multiply`, `divide`, `square` and `sqrt` want a `?`, and `add` and `subtract` don't. Nothing becomes 0 because it's small.

**Text.** `text()` has the fewest digits that `parse_float` reads back as the same number. From 22 digits before the point, or 6 zeros after it, it has an exponent.

```binx
let c = bignum.big_float(299792458, 53)?
c.text()                             // 299792458
c.decimal_text(2, "half-up")?        // 299792458.00
c.scientific_text(3, "half-up")?     // 3.00e8
c.hex_text()                         // 0x1.1de784ap28
```

`hex_text()` is exact and short, and it's what C, Go and Python write for a Float too. `parse_float_with(text, settings)` reads it back with `prefixes: true`:

| `FloatSettings` | Without it | What it does |
|---|---|---|
| `precision` | 128 | The bits |
| `rounding` | `"half-even"` | How the number is rounded, and what's calculated from it |
| `base` | 10 | The base of a text: 2, 8, 10 or 16 |
| `most_digits` | 100,000 | A longer text is refused |
| `underscores` | `false` | Takes `1_000.5` |
| `prefixes` | `false` | Takes `0x1.8p3`, `0o17` and `0b1.1`, which say the base |

After a number, `e` is the exponent in base 10, and `p` a power of two in any base. A text like `1e2000000000` costs nothing: a power of ten that long is never worked out whole.

**Other types.** `to_int()` gives `none` when the number isn't whole or doesn't fit. `floor()?`, `ceil()?`, `trunc()?` and `round(way)?` give a `BigInt`; `to_fraction()?` is exact; `to_decimal(places, way)?`, `to_float()` and `nearest_float()` round. The first five and `to_decimal` fail when the answer would have more than 64 million bits, or more digits than a Decimal.

**Comparing.** `compare`, `equals`, `less_than`, `greater_than`, `at_least` and `at_most` compare the numbers. `==` looks at the settings too, so the same number with another precision isn't `==`: use `equals`. There are `min`, `max`, `sign`, `abs`, `is_zero`, `is_negative`, `is_positive` and `is_whole` too.

`size_exponent()` is the exponent that Go's `MantExp` gives, and `least_precision()` how many bits the number really needs.

## Writing for people

`format` lays a number out, with the settings of a `Format`. Say only what you change:

```binx
let n = bignum.of(-1234567)
n.format(bignum.Format(group: ","))?                            // -1,234,567
n.format(bignum.Format(group: " ", places: 2, point: ","))?     // -1 234 567,00
n.format(bignum.Format(width: 12, align: "zeros"))?             // -00001234567
bignum.of(42).format(bignum.Format(sign: "plus"))?              // +42
bignum.of(255).format(bignum.Format(base: 16, prefix: true))?   // 0xff

let rate = bignum.fraction(200000, 3)?
rate.format(bignum.Format(places: 2, group: ","))?              // 66,666.67

let mass = bignum.parse_float("5.9722e24", 53)?
mass.format(bignum.Format(style: "scientific", places: 1))?     // 6.0e24
mass.format(bignum.Format(group: " "))?                         // 5 972 200 000 000 000 000 000 000
```

| Setting | Without it | What it does |
|---|---|---|
| `group` | none | What goes between groups of digits: `","`, `" "`, a narrow space |
| `group_size` | 3 | The digits of a group |
| `places` | see below | The digits after the point |
| `rounding` | `"half-up"` | How they're rounded, once |
| `point` | `"."` | The decimal point: `","` in French |
| `sign` | `"minus"` | Before a number that isn't below 0: nothing, a `+` (`"plus"`) or a space (`"space"`) |
| `width` | 0 | The fewest letters of the text |
| `align` | `"right"` | Where the number goes in them: `"left"`, `"center"`, or `"zeros"`, on the right with zeros in front |
| `least_digits` | 1 | The fewest digits before the point, with zeros in front: 7 is `007` with 3 |
| `base` | 10 | From 2 to 36, for a `BigInt` |
| `prefix` | `false` | `0b`, `0o` or `0x` before bases 2, 8 and 16, for a `BigInt` |
| `capitals` | `false` | `FF`, `1E9` |
| `style` | `"plain"` | For a `BigFloat`: `"scientific"` (`1.5e9`) or `"hexadecimal"` (`0x1.8p3`) |

Without `places`, a `BigInt` has no point, a `BigFloat` has as many digits as `text()`, and a `Fraction` fails, because most have decimals without end. A setting that the number can't follow fails too (Invalid) and says why, as `base: 16` for a `Fraction`. With `align: "zeros"` and groups, the zeros are in groups too, as in Python: the text can be one letter wider than `width`, because a number doesn't start with a comma.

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

Raise `most_digits` with care for fractions. A million digits as a whole number take 50 ms, but a fraction of two such numbers has to lose their common divisors, and that takes 9 seconds. With 100,000 digits, it's 0.1 seconds.

## Not for secret keys

**Don't use this package with private keys**: RSA, Diffie-Hellman, elliptic curves, signatures. Its operations take more or less time depending on the numbers, and someone who measures many of them can work out a secret. The memory isn't wiped either. Go says the same of `math/big`. Use BinX's `crypto` module, or a library made for this.

Public numbers are fine: checking a signature with a public key, ids, puzzles, learning.

## Compared with Go and Rust

Everything that Go's `Int`, `Rat` and `Float` do, and what `num-bigint`, `num-integer` and `num-rational` do, has a function here, but for what [Limits](#limits) lists.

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
| `nearest_float` | `Float64`, with its accuracy | – |
| `big_float`, `parse_float` | `big.Float`, `ParseFloat` | – |
| `precision`, `rounding`, `side` | `Prec`, `Mode`, `Acc` | – |
| `with_precision`, `with_rounding` | `SetPrec`, `SetMode` | – |
| `"half-even"`, `"half-up"`, `"down"`, `"up"`, `"floor"`, `"ceiling"` | `ToNearestEven`, `ToNearestAway`, `ToZero`, `AwayFromZero`, `ToNegativeInf`, `ToPositiveInf` | – |
| `times_power_of_two`, `size_exponent`, `least_precision` | `SetMantExp`, `MantExp`, `MinPrec` | – |
| `text`, `scientific_text`, `decimal_text`, `hex_text` of a `BigFloat` | `Text` with `'g'` and -1, `'e'`, `'f'`, `'x'` | – |
| `format` | `Format`, by `fmt.Sprintf("%+20d")`; no groups | `{:+20}`; no groups |

## Speed

Each operation makes a new number. 128 bits are 39 digits, and 2,048 bits, 617. On an Apple M1:

| 128 bits | bignum | tuned | Go | Rust |
|---|---|---|---|---|
| Add | 57 ns | 53 ns | **24 ns** | 51 ns |
| Multiply | 55 ns | 57 ns | 32 ns | **27 ns** |
| Square | 46 ns | 46 ns | 31 ns | **27 ns** |
| Divide 256 bits by 128 | 229 ns | 229 ns | 132 ns | **101 ns** |
| To text | 214 ns | 198 ns | 163 ns | **109 ns** |
| From text | 275 ns | 244 ns | 287 ns | **73 ns** |
| Square root | 351 ns | 351 ns | 344 ns | **153 ns** |
| `gcd` | 549 ns | **488 ns** | 542 ns | 1.59 µs |
| `power_mod` | 7.81 µs | 7.81 µs | **6.53 µs** | 7.82 µs |
| `inverse_mod` | 1.46 µs | 1.40 µs | **778 ns** | 11.9 µs |
| Add two fractions | 1.46 µs | 1.34 µs | **1.30 µs** | 5.63 µs |

| 2,048 bits | bignum | tuned | Go | Rust |
|---|---|---|---|---|
| Add | 88 ns | 92 ns | **49 ns** | 100 ns |
| Multiply | 854 ns | 854 ns | **536 ns** | 921 ns |
| Square | 671 ns | 641 ns | **439 ns** | 924 ns |
| Divide 4,096 bits by 2,048 | 2.20 µs | 2.20 µs | **1.17 µs** | 2.44 µs |
| To text | **2.69 µs** | **2.69 µs** | 3.11 µs | 4.92 µs |
| From text | 2.56 µs | 2.20 µs | 3.79 µs | **1.18 µs** |
| Square root | 3.05 µs | **2.93 µs** | 5.54 µs | 3.84 µs |
| `gcd` | 9.77 µs | **9.28 µs** | 10.1 µs | 40.9 µs |
| `power_mod` | 4.00 ms | 3.75 ms | **2.77 ms** | 3.61 ms |
| `inverse_mod` | 21.5 µs | 20.5 µs | **14.4 µs** | 459 µs |

| 100,000 digits | bignum | tuned | Go | Rust |
|---|---|---|---|---|
| Add | 6.84 µs | 8.79 µs | **4.34 µs** | 8.79 µs |
| Multiply | 750 µs | **719 µs** | 2.28 ms | 3.04 ms |
| Square | **500 µs** | **500 µs** | 1.45 ms | 3.14 ms |
| Divide 200,000 digits by 100,000 | **3.75 ms** | **3.75 ms** | 4.69 ms | 8.65 ms |
| To text | 6.50 ms | 6.50 ms | **3.86 ms** | 8.22 ms |
| From text | 2.50 ms | **2.38 ms** | 6.91 ms | 9.31 ms |
| Square root | **2.25 ms** | **2.25 ms** | 25.3 ms | 27.5 ms |
| `gcd` | 86.0 ms | 81.0 ms | **66.9 ms** | 551 ms |

| Others | bignum | tuned | Go | Rust |
|---|---|---|---|---|
| `is_prime` of 2^521 - 1 | 312 µs | **297 µs** | 304 µs | – |
| `factorial(1000)` | 21.5 µs | **20.5 µs** | 40.0 µs | 49.5 µs |
| 1/3 + 2/7 | 244 ns | 244 ns | **167 ns** | 251 ns |

| `BigFloat`, 128 bits | bignum | tuned | Go |
|---|---|---|---|
| Add | 259 ns | 259 ns | **63 ns** |
| Multiply | 191 ns | 183 ns | **63 ns** |
| Divide | 427 ns | 427 ns | **199 ns** |
| Square root | 854 ns | 854 ns | **473 ns** |
| To text, the shortest | **2.20 µs** | 2.32 µs | 3.19 µs |
| From text | 1.10 µs | 1.04 µs | **820 ns** |

| `BigFloat`, 2,048 bits | bignum | tuned | Go |
|---|---|---|---|
| Add | 397 ns | 366 ns | **112 ns** |
| Multiply | 1.04 µs | 977 ns | **577 ns** |
| Divide | 2.44 µs | 2.56 µs | **1.41 µs** |
| Square root | 6.35 µs | 6.10 µs | **5.72 µs** |
| To text, the shortest | 14.2 µs | **13.7 µs** | 316 µs |
| From text | 7.81 µs | **6.84 µs** | 8.81 µs |

"bignum" is the default build. "Tuned" is `--unchecked --no-preempt`, which turns off the checks of overflow and of list indexes. It changes little, because the arithmetic already runs in the loops that the compiler hands to LLVM.

**Where it wins, and why.** Long numbers are multiplied with a Fourier transform. Go and Rust stop at Karatsuba and Toom-3, whose time grows faster. Division, square roots and reading a text are made of products, so they win too. The shortest text of a long `BigFloat` is written faster than in Go for the same reason.

**Where it loses, and why.** At 2,048 bits, Go's assembly adds products of 64 bits by 64 with the processor's carry, and BinX can't reach the carry: so a limb here has 52 bits, which leave room for sums, and there are 1.5 times more products. Each product takes the same time as Go's. At 128 bits, the arithmetic is short and the rest counts: a new list and a new number, some 15 ns each, and a call into the compiled loops. A `BigFloat` pays this several times in each function, so short ones take 2 to 4 times as long as Go's. If your numbers fit in 38 digits, a Decimal is faster than all of this.

How it was measured: `bench/run.sh`, Go 1.25.4, num-bigint 0.4.8, five rounds taking turns, the best of each, and the three programs give the same answers. The computer was shared with other work (load average 10 to 22), so the best round counts, and you should measure again before you rely on small differences. The clock of BinX counts milliseconds, so each number is the average over 15 ms or more.

## How it works

A number is a sign and a list of limbs: digits in base 2^52, the lowest first.

**Why 52 bits.** An Int has 64. The product of two limbs is cut in two halves of 52 bits, and an Int holds the sum of 2,047 halves: so a long product adds up whole columns first, and moves the carries once, at the end. Without a carry to wait for, the processor works on several products at the same time. A Float has 53 bits, so a limb fits in one too, which the Fourier transform and the quotients of a division use.

The others were measured, on products of 256 to 4,096 bits: 60 bits take the same time as 52, because moving the carries costs what the shorter numbers save, and 64 bits take 15 to 40% more from 2,048 bits on.

**Multiplying.** The school's way up to 160 limbs (8,320 bits), Karatsuba up to 220, and then a Fourier transform on Floats. The transform's digits are as wide as a bound on its rounding allows, so its answer is exact and not only likely: the proof is at the top of [`limbs/fourier.bx`](limbs/fourier.bx). Every size was measured with `bench/sizes.bx`.

**The rest.** Division goes the school's way up to 950 limbs, and then multiplies by an inverse found with Newton's method. `gcd` is Lehmer's. `power_mod` is Montgomery's, with a sliding window. Texts are cut in halves again and again, so reading and writing cost little more than some products.

**A `BigFloat`** is a sign, limbs, and the power of two that they count. Each function works out the exact answer, or enough bits of it and whether something is left, and rounds that once. Between base 2 and base 10 there can be a power of ten with millions of digits: it's worked out to some 60 bits more than needed, with a bound on what that loses. When the lowest and the highest number that it can be round to the same answer, that's the answer. If not, it starts again with twice the bits.

## Limits

- **It isn't constant-time**, so it isn't for secret keys: [above](#not-for-secret-keys).
- **Never decode JSON from outside into a type with a `BigInt` or a `Fraction` field.** BinX has no private fields, so `json.decode` would fill the limbs with whatever the text says, and such a number can stop the program or make it run for ever. Make the field a String, and use `parse` and `.text()`. JSON numbers lose their last digits in many languages anyway, so a text is the usual way to send them. With a `BigFloat` field, the program doesn't compile. The other two don't have that guard, because it makes sums of small numbers 2 to 10% slower.
- **No sines, logarithms or powers with a fraction** for a `BigFloat`. Go's `big.Float` has none either.
- **No infinity, no `NaN` and no -0**: [a failure instead](#floats-of-any-precision).
- **A `BigFloat` is written in base 10 or 16 only.** Go's formats `'b'` and `'p'` are for looking inside: `x.limbs` and `x.exponent` do that.
- **No operators**: `a.add(b)`, and not `a + b`. The language has none for types of a package.
- **No changing in place.** Go's `z.Add(x, y)` uses the memory of `z` again. In BinX a value never changes, so no other part of the program can see your number become another one. The price is a new list for each operation, some 15 ns.
- **No type without a sign**, as Rust's `BigUint`. A `BigInt` does its work: `parse` and `from_digits` give what the text says, `from_bytes`, `random_below` and `modulo` never give a number below 0, and `n.is_negative()` is the check to make on what comes from outside. `subtract` can go below 0, where a `BigUint` would panic.
- **`gcd` has no fast way for very long numbers.** Neither have Go and Rust. 100,000 digits take 0.1 s, and a million, 9 s. Fractions of long numbers pay this at each step.
- **The longest answers** of powers, shifts and factorials have 64 million bits. `add` and `multiply` can go on.
- **`parse_fraction` doesn't read hexadecimal fractions** (`0x1.8p3`), as Go's `Rat.SetString` does: `parse_float_with` does, and its `to_fraction()` is exact.
- **There's no Float of 32 bits.** `with_precision(24)` rounds as one, but for numbers under 2^-126, where a Float of 32 bits has fewer.
- **No list of divisors, no factoring.**

## Tests

```sh
./test.sh
```

58 tests, and every line of the package runs. `./test.sh` is `binx test --coverage --min 100`.

| File in `tests/` | What it checks |
|---|---|
| `integers_test.bx`, `bits_test.bx`, `powers_test.bx`, `texts_test.bx`, `primes_test.bx`, `fractions_test.bx` | 12,155 cases against Python's `int` and `fractions`: random numbers, all ones, powers of two, long runs of the same bit, and lengths around each change of method |
| `api_test.bx`, `fraction_api_test.bx` | Each function on a small number, and the text of each failure |
| `floats_test.bx`, `formats_test.bx` | 6,400 cases more: a `BigFloat` against `fractions` rounded by Python, in the seven ways, and `format` against Python's |
| `go_floats_test.bx` | 3,155 cases against Go's `big.Float`: calculating, texts both ways, on which side the answer is |
| `float_api_test.bx`, `format_api_test.bx` | Each function and each setting, exponents of 2 billion, and the text of each failure |
| `kernels_test.bx` | Very long products and divisions, both sides of each size where the way changes, each half of the prime test, a long gap between primes |
| `hostile_test.bx` | 40,000 random texts, texts of a million digits, exponents that nobody can write out, the slowest fraction that a text can ask for |

One answer isn't Go's. Above a power of two, the numbers are twice as far from each other as under it. Go doesn't look at that when it shortens a text, so it can write a power of two with digits that read back as the number before. Here they read back as the number itself.

`tools/vectors.py` writes Python's cases and `tools/go` Go's, with another seed and as many as you want: see [CONTRIBUTING.md](CONTRIBUTING.md). `examples/montreal.bx` is a program that uses most of the package.

## License

Apache-2.0: see [LICENSE](LICENSE) and [NOTICE](NOTICE).
