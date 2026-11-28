"""Bounded factor-search kernels. No kernel may report an unverified divisor."""
from hashlib import shake_256
from math import gcd, isqrt
from time import monotonic

from gmpy2 import mpz, gcd as fast_gcd, powmod


class Budget:
    """Work units are polynomial evaluations, Fermat trials, or exponent bits.

    These units are reproducible counters, NOT equal-cost CPU operations.
    Rho-only comparisons count polynomial evaluations identically in both kernels.
    """
    def __init__(self, seconds=5, steps=350_000):
        self.end = monotonic() + seconds
        self.limit = steps
        self.steps = 0
        self.gcd_calls = 0
        self.poly_evaluations = 0
        self.collision_replays = 0
        self.ecm_curves = 0
        self.ecm_ladder_bits = 0
        self.ecm_rejected = 0

    def check(self):
        if self.steps >= self.limit or monotonic() >= self.end:
            raise TimeoutError()

    def tick(self, count=1):
        if self.steps + count > self.limit:
            raise TimeoutError()
        self.steps += count
        # A single native powmod is always small and bounded by a small B1 here.
        if self.steps % 64 < count and monotonic() >= self.end:
            raise TimeoutError()


def centered_features(n, a1, gram):
    """Exact, small residue features; A1 itself is never changed."""
    primes = (2,3,5,7,11,13,17,19,23,29,31,37,41,43,47,53,59,61,67)
    r = [((n % p) + p//2) % p - p//2 for p in primes]
    z = [sum(row[j]*r[i] for i,row in enumerate(a1)) for j in range(6)]
    w = [sum(gram[j][k]*z[k] for k in range(6)) for j in range(6)]
    return {'residues':r, 'coordinates':z, 'gram_coordinates':w}


def gram_schedule(n, attempt, a1, gram):
    """Experimental A1-Gram v1 seeds: SHAKE(N, G A1^T r(N), attempt).

    No claim of a factoring theorem, speedup, or global novelty. Both full N
    and geometric features are included; r alone is periodic modulo primorial 67.
    """
    w = centered_features(n,a1,gram)['gram_coordinates']
    width = (n.bit_length()+7)//8 + 16
    blob = shake_256(('A1-Gram-v1|'+str(n)+'|'+str(w)+'|'+str(attempt)).encode()).digest(2*width)
    y = int.from_bytes(blob[:width], 'big') % (n-2) + 2
    c = int.from_bytes(blob[width:], 'big') % (n-1) + 1
    return y,c


def brent(n, parameters, budget, batch=64):
    """Brent cycle detection with batch GCD and collision replay."""
    n = mpz(n)
    if n % 2 == 0:
        return 2
    def advance(y,c,count):
        # Charge/check once per bounded chunk, not once per polynomial evaluation.
        # This removes Python callback/clock overhead from the GMP hot loop.
        while count:
            budget.check()
            size = min(count,128,budget.limit-budget.steps)
            for _ in range(size):
                y = (y*y+c) % n
            budget.steps += size
            budget.poly_evaluations += size
            count -= size
        return y
    for attempt in range(64):
        budget.check()
        y,c = map(mpz, parameters(attempt))
        r, g = 1, mpz(1)
        while g == 1:
            x = y
            y = advance(y,c,r)
            k = 0
            while k < r and g == 1:
                ys = y
                q = mpz(1)
                budget.check()
                size = min(batch,r-k,budget.limit-budget.steps)
                for _ in range(size):
                    y = (y*y+c) % n
                    q = q * abs(x-y) % n
                budget.steps += size
                budget.poly_evaluations += size
                budget.gcd_calls += 1
                g = fast_gcd(q,n)
                k += batch
            r *= 2
        if g == n:
            budget.collision_replays += 1
            # A product can hide several factors or a full-cycle collision.
            # Replay precisely the last batch, with GCD after each evaluation.
            g = mpz(1)
            while g == 1:
                ys = advance(ys,c,1)
                budget.gcd_calls += 1
                g = fast_gcd(abs(x-ys),n)
        if 1 < g < n:
            return int(g)
    raise TimeoutError()


def floyd_reference(n, parameters, budget):
    """Previous Python-integer kernel, retained only for reproducible comparisons.

    Three polynomial evaluations per iteration, versus one in a Brent step.
    The shared budget therefore charges THREE work units here.
    """
    for attempt in range(64):
        x,c = parameters(attempt)
        y,d = x,1
        while d == 1:
            budget.tick(3)
            budget.poly_evaluations += 3
            x = (x*x+c) % n
            y = (y*y+c) % n
            y = (y*y+c) % n
            budget.gcd_calls += 1
            d = gcd(abs(x-y),n)
        if 1 < d < n:
            return d
    raise TimeoutError()


def fermat(n, budget, trials=32):
    """A bounded close-factor prepass, not a general fast factorization method."""
    a = isqrt(n)
    if a*a < n:
        a += 1
    for _ in range(trials):
        budget.tick()
        b2 = a*a-n
        b = isqrt(b2)
        if b*b == b2 and 1 < a-b < n:
            return a-b
        a += 1
    return None


def pminus1(n, prime_powers, budget, base=2):
    """Stage-one Pollard p-1. Helps ONLY when p-1 is B1-power-smooth."""
    a = mpz(base)
    modulus = mpz(n)
    budget.gcd_calls += 1
    d = int(fast_gcd(a,modulus))
    if 1 < d < n:
        return d
    for power in prime_powers:
        budget.tick(power.bit_length())
        a = powmod(a,power,modulus)
    budget.gcd_calls += 1
    d = int(fast_gcd(a-1,modulus))
    return d if 1 < d < n else None
