"""Reproducible in-process measurements, never a claim of A1 superiority.

Run: .venv/bin/python -m benchmarks.measure > docs/performance.json
Timings exclude HTTP, worker startup, frontend work, and API caches.
Reference kernels live in the repository; no private/scratch file is required.
"""
from datetime import datetime, timezone
from importlib.metadata import version
from math import isqrt
import json
import platform
from random import Random
from statistics import median
from time import perf_counter

import mpmath as mp
import sympy as sp

from server.engine import factor, prime_query, inverse_li, sat


def timed(call, repetitions=5):
    times = []
    result = None
    for _ in range(repetitions):
        start = perf_counter()
        result = call()
        times.append((perf_counter()-start)*1000)
    return {'median_ms':round(median(times),6),'samples_ms':[round(v,6) for v in times]},result


def sieve_count(n):
    flags = bytearray(b'\x01')*(n+1)
    flags[:2] = b'\x00\x00'
    for p in range(2,isqrt(n)+1):
        if flags[p]:
            flags[p*p::p] = b'\x00'*((n-p*p)//p+1)
    return sum(flags)


def bisection_li(n):
    target = mp.mpf(n)
    lo,hi = mp.mpf(2),target*(mp.log(target+2)+mp.log(mp.log(target+3))+2)
    for _ in range(220):
        mid = (lo+hi)/2
        if mp.li(mid) < target:
            lo = mid
        else:
            hi = mid
    return (lo+hi)/2


def exhaustive_sat(cnf):
    variables = sorted({abs(v) for c in cnf for v in c})
    visited = 0
    for mask in range(2**len(variables)):
        visited += 1
        assignment = {v:bool(mask & (1 << i)) for i,v in enumerate(variables)}
        if all(any(assignment[abs(v)] == (v>0) for v in c) for c in cnf):
            return True,visited
    return False,visited


def run():
    rng = Random(2026)
    rows = []
    # Preset public seed and bit ranges, not filtered for wins.
    for bits in (36,40,44,48,52,56,60,64):
        p = int(sp.nextprime(rng.randrange(2**(bits//2-1),2**(bits//2))))
        q = int(sp.nextprime(rng.randrange(2**(bits//2-1),2**(bits//2))))
        n = str(p*q)
        row = {'n':n,'bits':int(n).bit_length()}
        for name,guided,kernel in [('floyd_python_a1',True,'floyd'),('brent_gmp_a1',True,'brent'),('brent_gmp_prng',False,'brent')]:
            timing,r = timed(lambda:factor(n,guided=guided,seed=2026,profile='rho',kernel=kernel,seconds=1.5,steps=800_000))
            row[name] = {**timing, **{k:r[k] for k in ('complete','verified','poly_evaluations','gcd_calls','cofactor')}}
        rows.append(row)
    old,old_count = timed(lambda:sieve_count(10**7),3)
    native,native_count = timed(lambda:prime_query(str(10**7)),5)
    assert str(old_count) == native_count['value'] == '664579'
    with mp.workdps(70):
        bisect,bisect_x = timed(lambda:bisection_li(2**300))
        newton,(newton_x,iterations) = timed(lambda:inverse_li(2**300))
        assert abs(bisect_x-newton_x)/newton_x < mp.mpf('1e-50')
    cnf = [[1],[-1]]+[[v,-v] for v in range(2,17)]
    exhaustive,reference = timed(lambda:exhaustive_sat(cnf),3)
    dpll,solved = timed(lambda:sat(cnf))
    assert reference[0] == solved['satisfiable'] == False
    paired = [r['floyd_python_a1']['median_ms']/r['brent_gmp_a1']['median_ms'] for r in rows if r['floyd_python_a1']['complete'] and r['brent_gmp_a1']['complete']]
    return {
        'recorded_utc':datetime.now(timezone.utc).isoformat(),
        'environment':{'python':platform.python_version(),'machine':platform.machine(),'platform':platform.system(),
                       'versions':{k:version(k) for k in ('sympy','gmpy2','mpmath','primecountpy')}},
        'scope':'In-process kernel measurements; exclude HTTP, spawn and cache. Small fixed sample, no statistical or complexity claim.',
        'seed':2026,'repetitions_factor':5,'factor_rows':rows,
        'factor_comparison':{'both_complete_cases':len(paired),'median_paired_floyd_over_brent':round(median(paired),4) if paired else None,
                             'a1_speedup_proven':False,'note':'Floyd versus Brent uses identical A1-Gram seed mapping; both algorithm and integer backend change. PRNG comparison is separate. Rho-only, no Fermat/p-1 prepasses.'},
        'prime_count_1e7':{'python_sieve':old,'primecount':native,'value':str(old_count)},
        'inverse_li_rank_2pow300':{'bisection_220':bisect,'safeguarded_newton':newton,'newton_iterations':iterations,'exact_prime':False},
        'crafted_sat_unit_contradiction':{'exhaustive':exhaustive,'dpll':dpll,'exhaustive_nodes':reference[1],'dpll_nodes':solved['visited'],
                                          'note':'Deliberately propagation-friendly UNSAT case, not representative of arbitrary SAT.'},
    }


if __name__ == '__main__':
    print(json.dumps(run(),indent=2))
