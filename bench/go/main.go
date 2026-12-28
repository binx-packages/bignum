// The same work as bench.bx, with Go's math/big.
package main

import (
	"fmt"
	"math/big"
	"sort"
	"time"
)

func measure(name string, f func() uint64) {
	calls := 1
	for {
		t := time.Now()
		for i := 0; i < calls; i++ {
			f()
		}
		if time.Since(t) >= 15*time.Millisecond {
			break
		}
		calls *= 2
	}
	times := []float64{}
	var answer uint64
	for turn := 0; turn < 5; turn++ {
		t := time.Now()
		for i := 0; i < calls; i++ {
			answer = f()
		}
		times = append(times, float64(time.Since(t).Nanoseconds())/float64(calls))
	}
	sort.Float64s(times)
	fmt.Printf("%s %.2f %d\n", name, times[2], answer&0xFFFFFFFF)
}

func low(n *big.Int) uint64 { return uint64(n.Bits()[0]) }

func number(base int64, bits int) *big.Int {
	mask := new(big.Int).Lsh(big.NewInt(1), uint(bits))
	n := new(big.Int).Exp(big.NewInt(base), big.NewInt(int64(bits)), mask)
	return n.SetBit(n, bits-1, 1)
}

func run(name string, bits int) {
	a, b := number(3, bits), number(5, bits)
	product := new(big.Int).Mul(a, b)
	product.Add(product, big.NewInt(12345))
	text := a.String()
	measure("add-"+name, func() uint64 { return low(new(big.Int).Add(a, b)) })
	measure("multiply-"+name, func() uint64 { return low(new(big.Int).Mul(a, b)) })
	measure("square-"+name, func() uint64 { return low(new(big.Int).Mul(a, a)) })
	measure("divide-"+name, func() uint64 { return low(new(big.Int).Quo(product, b)) })
	measure("to-text-"+name, func() uint64 { return uint64(len(a.String())) })
	measure("from-text-"+name, func() uint64 { n, _ := new(big.Int).SetString(text, 10); return low(n) })
	measure("sqrt-"+name, func() uint64 { return low(new(big.Int).Sqrt(a)) })
	measure("gcd-"+name, func() uint64 { return low(new(big.Int).GCD(nil, nil, a, b)) })
	if bits < 5000 {
		two := new(big.Int).Lsh(big.NewInt(1), uint(bits))
		measure("power-mod-"+name, func() uint64 { return low(new(big.Int).Exp(a, a, b)) })
		measure("inverse-mod-"+name, func() uint64 { return low(new(big.Int).ModInverse(a, two)) })
	}
}

func runFloat(name string, prec uint) {
	made := func() *big.Float { return new(big.Float).SetPrec(prec) }
	size := func(x *big.Float) uint64 { return uint64(x.MantExp(nil)) }
	x := made().Sqrt(made().SetInt64(2))
	y := made().Quo(made().SetInt64(1), made().SetInt64(3))
	text := x.Text('g', -1)
	measure("float-add-"+name, func() uint64 { return size(made().Add(x, y)) })
	measure("float-multiply-"+name, func() uint64 { return size(made().Mul(x, y)) })
	measure("float-divide-"+name, func() uint64 { return size(made().Quo(x, y)) })
	measure("float-sqrt-"+name, func() uint64 { return size(made().Sqrt(x)) })
	measure("float-to-text-"+name, func() uint64 { return uint64(len(x.Text('g', -1))) })
	measure("float-from-text-"+name, func() uint64 { z, _ := made().SetString(text); return size(z) })
}

func main() {
	run("128", 128)
	run("2048", 2048)
	run("100k", 332190)

	prime := new(big.Int).Sub(new(big.Int).Lsh(big.NewInt(1), 521), big.NewInt(1))
	measure("is-prime-521", func() uint64 {
		if prime.ProbablyPrime(0) {
			return 1
		}
		return 0
	})
	measure("factorial-1000", func() uint64 { return uint64(new(big.Int).MulRange(1, 1000).BitLen()) })
	third, seventh := big.NewRat(1, 3), big.NewRat(2, 7)
	measure("fraction-add-small", func() uint64 { return low(new(big.Rat).Add(third, seventh).Num()) })
	f := new(big.Rat).SetFrac(number(3, 128), number(5, 128))
	g := new(big.Rat).SetFrac(number(7, 128), number(11, 128))
	measure("fraction-add-128", func() uint64 { return low(new(big.Rat).Add(f, g).Num()) })

	runFloat("128", 128)
	runFloat("2048", 2048)
}
