"""Bounded stage-one ECM, Montgomery X:Z arithmetic and Suyama curves.

This is NOT a full production ECM engine: no stage two, large-prime extension,
GPU acceleration, or balanced-large-semiprime runtime guarantee is provided.
"""
from gmpy2 import mpz, gcd, invert


def xdouble(point, a24, modulus):
    x,z = point
    plus = (x+z)**2 % modulus
    minus = (x-z)**2 % modulus
    difference = (plus-minus) % modulus
    return plus*minus % modulus, difference*(minus+a24*difference) % modulus


def xadd(p, q, difference, modulus):
    a = (p[0]+p[1])*(q[0]-q[1]) % modulus
    b = (p[0]-p[1])*(q[0]+q[1]) % modulus
    return difference[1]*(a+b)**2 % modulus, difference[0]*(a-b)**2 % modulus


def ladder(point, scalar, a24, modulus):
    if scalar == 0:
        return mpz(1),mpz(0)
    if scalar < 0:
        raise ValueError('invalid_mode')
    r0,r1 = point,xdouble(point,a24,modulus)
    for bit in bin(scalar)[3:]:
        if bit == '0':
            r1,r0 = xadd(r0,r1,point,modulus),xdouble(r0,a24,modulus)
        else:
            r0,r1 = xadd(r0,r1,point,modulus),xdouble(r1,a24,modulus)
    return r0


def stage_one(n, sigmas, prime_powers, budget, curves=4):
    modulus = mpz(n)
    if n % 2 == 0:
        return 2
    for attempt in range(curves):
        budget.check()
        budget.tick()
        budget.ecm_curves += 1
        sigma = mpz(sigmas(attempt))
        u,v = (sigma*sigma-5) % modulus,4*sigma % modulus
        x,z = u**3 % modulus,v**3 % modulus
        denominator = 16*x*v % modulus
        budget.gcd_calls += 1
        d = int(gcd(denominator,modulus))
        if 1 < d < n:
            return d
        if d != 1:
            budget.ecm_rejected += 1
            continue
        a24 = (v-u)**3*(3*u+v)*invert(denominator,modulus) % modulus
        budget.gcd_calls += 1
        d = int(gcd(a24*(a24-1),modulus))
        if 1 < d < n:
            return d
        if d != 1:
            budget.ecm_rejected += 1
            continue
        point = (x,z)
        for power in prime_powers:
            budget.check()
            budget.tick(power.bit_length())
            budget.ecm_ladder_bits += power.bit_length()
            point = ladder(point,power,a24,modulus)
            budget.gcd_calls += 1
            d = int(gcd(point[1],modulus))
            if 1 < d < n:
                return d
            if d == n:
                # Both components have reached infinity, or a degenerate
                # projective representation occurred. It is NOT a factor.
                break
    return None
