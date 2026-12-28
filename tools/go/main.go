// Writes tests/data/go_floats.txt.gz: what Go's big.Float answers, for tests/floats_test.bx
// to compare with.
//
//	cd tools/go && go run . ../../tests/data/go_floats.txt.gz          the repository's file
//	cd tools/go && go run . /some/folder/go_floats.txt.gz 7 20000      another seed, more cases
//
// One case a line, as in tools/vectors.py. A number is its bits in base 16, "p" and the
// exponent of the lowest: 5p-1 is 2.5.
package main

import (
	"compress/gzip"
	"fmt"
	"io"
	"math"
	"math/big"
	"math/rand"
	"os"
	"strconv"
	"strings"
)

var modes = []struct {
	name string
	mode big.RoundingMode
}{
	{"half-even", big.ToNearestEven}, {"half-up", big.ToNearestAway}, {"down", big.ToZero},
	{"up", big.AwayFromZero}, {"floor", big.ToNegativeInf}, {"ceiling", big.ToPositiveInf},
}

var sides = map[big.Accuracy]string{big.Below: "below", big.Exact: "exact", big.Above: "above"}

var random *rand.Rand

func number(prec uint, spread int) *big.Float {
	bits := 1 + random.Intn(int(prec))
	n := new(big.Int).Rand(random, new(big.Int).Lsh(big.NewInt(1), uint(bits)))
	switch random.Intn(6) {
	case 0:
		n.Sub(new(big.Int).Lsh(big.NewInt(1), uint(bits)), big.NewInt(1))
	case 1:
		n.Lsh(big.NewInt(1), uint(bits-1))
	}
	if n.Sign() == 0 {
		n.SetInt64(1)
	}
	if random.Intn(2) == 0 {
		n.Neg(n)
	}
	x := new(big.Float).SetPrec(prec).SetInt(n)
	return x.SetMantExp(x, random.Intn(2*spread+1)-spread-bits)
}

func shown(x *big.Float) string {
	if x.Sign() == 0 {
		return "0p0"
	}
	mant := new(big.Float)
	exp := x.MantExp(mant)
	bits := int(x.MinPrec())
	mant.SetMantExp(mant, bits)
	n, _ := mant.Int(nil)
	return n.Text(16) + "p" + strconv.Itoa(exp-bits)
}

func main() {
	seed, count := int64(2026), 700
	if len(os.Args) > 2 {
		s, _ := strconv.Atoi(os.Args[2])
		seed = int64(s)
		count, _ = strconv.Atoi(os.Args[3])
	}
	random = rand.New(rand.NewSource(seed))
	file, err := os.Create(os.Args[1])
	if err != nil {
		panic(err)
	}
	packed := gzip.NewWriter(file)
	write(packed, count)
	packed.Close()
	file.Close()
}

func write(out io.Writer, count int) {
	precisions := []uint{1, 2, 3, 10, 24, 51, 52, 53, 54, 64, 103, 104, 105, 113, 200, 237, 520, 1000}
	for i := 0; i < count; i++ {
		prec := precisions[random.Intn(len(precisions))]
		spread := []int{0, 5, int(prec), 3*int(prec) + 10}[random.Intn(4)]
		m := modes[random.Intn(len(modes))]
		a, b := number(prec, spread), number(precisions[random.Intn(len(precisions))], spread)
		if random.Intn(8) == 0 {
			// Near each other, so that most of the bits go.
			b = new(big.Float).SetPrec(prec).Add(a, new(big.Float).SetMantExp(big.NewFloat(1), a.MantExp(nil)-int(prec)))
			if b.Sign() == 0 {
				b = a
			}
		}
		p := max(a.Prec(), b.Prec())
		z := func() *big.Float { return new(big.Float).SetPrec(p).SetMode(m.mode) }
		sum, less, times, over := z().Add(a, b), z().Sub(a, b), z().Mul(a, b), z().Quo(a, b)
		fmt.Fprintf(out, "calculate %s %d %s %d %s = %s %s %s %s %s %s %s %s %d\n", shown(a), a.Prec(), shown(b), b.Prec(), m.name,
			shown(sum), sides[sum.Acc()], shown(less), sides[less.Acc()], shown(times), sides[times.Acc()], shown(over), sides[over.Acc()], a.Cmp(b))
		if a.Sign() > 0 {
			// Go's Sqrt rounds to the nearest even, whatever the mode, and gives no side.
			fmt.Fprintf(out, "sqrt %s %d = %s\n", shown(a), prec, shown(new(big.Float).SetPrec(prec).Sqrt(a)))
		}

		if random.Intn(4) == 0 {
			a = number(prec, 20000)
		}
		digits, places := 1+random.Intn(40), random.Intn(30)
		fixed := "-"
		if e := a.MantExp(nil); e < 2000 {
			fixed = strings.TrimPrefix(a.Text('f', places), "-")
		}
		fmt.Fprintf(out, "text %s %d %d %d = %s %s %s %s\n", shown(a), prec, digits, places, a.Text('e', -1), a.Text('x', -1), a.Text('e', digits-1), fixed)
		f, side := a.Float64()
		fmt.Fprintf(out, "float %s %d = %x %s\n", shown(a), prec, math.Float64bits(f), sides[side])

		text := strconv.Itoa(random.Intn(1000000))
		for len(text) < random.Intn(60) {
			text += strconv.Itoa(random.Intn(1000000))
		}
		at := random.Intn(len(text) + 1)
		text = text[:at] + "." + text[at:]
		size := []int{3, 40, 400, 30000}[random.Intn(4)]
		text += "e" + strconv.Itoa(random.Intn(2*size)-size)
		if random.Intn(2) == 0 {
			text = "-" + text
		}
		x, _, err := big.ParseFloat(text, 10, prec, m.mode)
		if err != nil {
			panic(err)
		}
		fmt.Fprintf(out, "read %s %d %s = %s %s\n", text, prec, m.name, shown(x), sides[x.Acc()])
	}
}
