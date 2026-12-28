# Contributing to bignum

Thanks for helping! bignum is BinX's package for whole numbers of any size, exact fractions and floats of any precision.

## Reporting a problem or an idea

Questions and open-ended ideas go to the [discussions board](https://github.com/orgs/binx-lang/discussions), shared by every BinX repository. For a bug or a concrete change, use the issue forms: they ask for what's needed to act on it (the numbers, what bignum answers, what you expected, `binx --version`). Search the issues first; it may already be there. A security problem (a crash or a hang on hostile input) goes to GitHub's private [Report a vulnerability](https://github.com/binx-packages/bignum/security/advisories/new) form, never a public issue.

## Pull requests

Every change comes with a test, and `./test.sh` passes: it runs the tests and requires every line of the package to run. A wrong answer that you fix gets a test with its numbers, that fails without the fix. Format with `binx fmt`, and say what changed in the README.

### Where things are

- `bignum.bx`: the door, with what makes a number.
- `integers/`: what a `BigInt` can do, one file for each topic. Signs, rounding and failures are here.
- `fractions/`: the same for a `Fraction`, and `floats/` for a `BigFloat`.
- `formats/`: numbers laid out: widths, groups, signs.
- `limbs/`: the arithmetic, on lists of limbs without a sign. A limb is 52 bits, the lowest first, and the highest is never 0. `limbs/limb.bx` says why 52.
- `made/`: a table that `tools/roots.py` writes. Never edit it by hand.

### Compared with Python and Go

`tests/data/` has what Python answers, and what Go does for a `BigFloat`. After a change in `limbs/`, compare many more, with another seed:

```sh
mkdir -p /tmp/cases
python3 -I tools/vectors.py /tmp/cases 7 10
(cd tools/go && go run . /tmp/cases/go_floats.txt.gz 7 5000)
BIGNUM_CASES=/tmp/cases binx test
```

### Speed

A change that touches speed comes with the table of `bench/run.sh` before and after. The sizes where the way of working changes (`FOURIER`, `NEWTON`...) come from `bench/sizes.bx`.

For anything bigger than a fix, open an issue first. One pull request per change.

Everything else (how to behave, what makes a good change) is in the [BinX contributing guide](https://github.com/binx-lang/compiler/blob/main/CONTRIBUTING.md).

## License of contributions

This repository is licensed under the [Apache License, Version 2.0](LICENSE). By sending a pull request, you agree that your contribution is licensed the same way (section 5 of the license), including its patent grant. Only send code you wrote yourself, or code whose license allows it.
