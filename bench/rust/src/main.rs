// The same work as bench.bx, with Rust's num-bigint, num-integer and num-rational.
use num_bigint::BigInt;
use num_integer::Integer;
use num_rational::BigRational;
use num_traits::One;
use std::hint::black_box;
use std::time::Instant;

fn measure(name: &str, f: impl Fn() -> u64) {
    let mut calls = 1u64;
    loop {
        let t = Instant::now();
        for _ in 0..calls {
            black_box(f());
        }
        if t.elapsed().as_millis() >= 15 {
            break;
        }
        calls *= 2;
    }
    let mut times = vec![];
    let mut answer = 0;
    for _ in 0..5 {
        let t = Instant::now();
        for _ in 0..calls {
            answer = black_box(f());
        }
        times.push(t.elapsed().as_nanos() as f64 / calls as f64);
    }
    times.sort_by(f64::total_cmp);
    println!("{name} {:.2} {}", times[2], answer & 0xFFFF_FFFF);
}

fn low(n: &BigInt) -> u64 {
    n.iter_u64_digits().next().unwrap_or(0)
}

fn number(base: u32, bits: u32) -> BigInt {
    let mut n = BigInt::from(base).modpow(&BigInt::from(bits), &(BigInt::one() << bits));
    n.set_bit(bits as u64 - 1, true);
    n
}

fn run(name: &str, bits: u32) {
    let (a, b) = (&number(3, bits), &number(5, bits));
    let product = &(a * b + 12345);
    let text = a.to_string();
    measure(&format!("add-{name}"), || low(&(black_box(a) + b)));
    measure(&format!("multiply-{name}"), || low(&(black_box(a) * b)));
    measure(&format!("square-{name}"), || low(&(black_box(a) * a)));
    measure(&format!("divide-{name}"), || low(&(black_box(product) / b)));
    measure(&format!("to-text-{name}"), || black_box(a).to_string().len() as u64);
    measure(&format!("from-text-{name}"), || low(&black_box(&text).parse::<BigInt>().unwrap()));
    measure(&format!("sqrt-{name}"), || low(&black_box(a).sqrt()));
    measure(&format!("gcd-{name}"), || low(&black_box(a).gcd(b)));
    if bits < 5000 {
        let two = &(BigInt::one() << bits);
        measure(&format!("power-mod-{name}"), || low(&black_box(a).modpow(a, b)));
        measure(&format!("inverse-mod-{name}"), || low(&black_box(a).modinv(two).unwrap()));
    }
}

fn main() {
    run("128", 128);
    run("2048", 2048);
    run("100k", 332190);

    measure("factorial-1000", || (1..=1000u32).map(BigInt::from).product::<BigInt>().bits());
    let ratio = |a: BigInt, b: BigInt| BigRational::new(a, b);
    let (third, seventh) = (ratio(1.into(), 3.into()), ratio(2.into(), 7.into()));
    measure("fraction-add-small", || low((black_box(&third) + &seventh).numer()));
    let (f, g) = (ratio(number(3, 128), number(5, 128)), ratio(number(7, 128), number(11, 128)));
    measure("fraction-add-128", || low((black_box(&f) + &g).numer()));
}
