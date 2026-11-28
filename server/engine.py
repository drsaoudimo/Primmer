"""Bounded number-theory experiments. Integers cross the API as decimal strings."""
from functools import lru_cache
from math import gcd, isqrt, prod
from random import Random
from time import monotonic
from server.ecm import stage_one

import mpmath as mp
import sympy as sp
from sympy.matrices.normalforms import smith_normal_form
from primecountpy import prime_pi, nth_prime
from server.algorithms import Budget, brent, floyd_reference, fermat, pminus1, gram_schedule, centered_features

A1 = (
    (7,286,200,176,120,165), (206,75,129,109,123,111),
    (43,52,99,128,111,110), (98,135,112,78,118,64),
    (77,227,93,88,69,60), (34,30,73,54,45,83),
    (182,88,75,85,54,53), (89,59,37,35,38,29),
    (18,45,60,49,62,55), (78,96,29,22,24,13),
    (14,11,11,18,12,12), (30,52,52,44,28,28),
    (20,56,40,31,50,40), (46,42,29,19,36,25),
    (22,17,19,26,30,20), (15,21,11,8,8,19),
    (5,8,8,11,11,8), (3,9,5,4,7,3), (6,3,5,4,5,6),
)
DET = 2791565409721962556837460


def integer(value, minimum=2, max_bits=1024):
    text = str(value).strip()
    # Reject malformed data, don't silently delete signs or punctuation.
    if not text.isascii() or not text.isdecimal() or len(text) > 310:
        raise ValueError('invalid_integer')
    n = int(text)
    if n < minimum or n.bit_length() > max_bits:
        raise ValueError('out_of_range')
    return n


@lru_cache(maxsize=1)
def gram_integer():
    return tuple(tuple(sum(row[i]*row[j] for row in A1) for j in range(6)) for i in range(6))


@lru_cache(maxsize=4)
def smooth_prime_powers(bound=1000):
    powers = []
    for prime in sp.primerange(2,bound+1):
        power = int(prime)
        while power*prime <= bound:
            power *= int(prime)
        powers.append(power)
    return tuple(powers)


def factor(n, guided=True, seed=42, seconds=5, steps=350_000, profile='hybrid', kernel='brent'):
    n = integer(n)
    if profile not in ('hybrid','rho') or kernel not in ('brent','floyd'):
        raise ValueError('invalid_mode')
    start = monotonic()
    budget = Budget(seconds,steps)
    rng = Random(seed)
    factors, pending = [], [n]
    phases = {'perfect_power':0, 'fermat':0, 'p_minus_1':0, 'ecm_stage1':0, 'rho':0}
    def parameters(current, attempt):
        return (gram_schedule(current,attempt,A1,gram_integer()) if guided
                else (rng.randrange(2,current),rng.randrange(1,current)))
    try:
        while pending:
            # Keep the current residual on the stack across every interruptible step.
            budget.check()
            current = pending[-1]
            if current == 1:
                pending.pop()
                continue
            for p in (2,3,5,7,11,13,17,19,23,29,31,37,41,43,47):
                while current % p == 0:
                    factors.append(p)
                    current //= p
                    pending[-1] = current
            if current == 1:
                pending.pop()
                continue
            if sp.isprime(current):
                factors.append(current)
                pending.pop()
                continue
            power = sp.perfect_power(current)
            if power:
                base, exponent = map(int,power)
                pending.pop()
                pending.extend([base]*exponent)
                phases['perfect_power'] += 1
                continue
            d = None
            if profile == 'hybrid':
                d = fermat(current,budget)
                if d:
                    phases['fermat'] += 1
                elif current.bit_length() >= 64:
                    d = pminus1(current,smooth_prime_powers(),budget)
                    if d:
                        phases['p_minus_1'] += 1
                if d is None and current.bit_length() >= 96:
                    sigmas = lambda attempt: (6+gram_schedule(current,attempt+1_000_000,A1,gram_integer())[0] % (current-6)
                                               if guided else rng.randrange(6,current))
                    d = stage_one(current,sigmas,smooth_prime_powers(),budget,curves=4)
                    if d:
                        phases['ecm_stage1'] += 1
            if d is None:
                search = brent if kernel == 'brent' else floyd_reference
                d = search(current,lambda attempt: parameters(current,attempt),budget)
                phases['rho'] += 1
            if not 1 < d < current or current % d:
                raise ArithmeticError('invalid divisor from kernel')
            pending.pop()
            pending.extend([d,current//d])
    except TimeoutError:
        pass
    factors.sort()
    remaining = prod(pending)
    verified = prod(factors)*remaining == n
    if not verified:
        raise ArithmeticError('factor product invariant failed')
    return {
        'n':str(n), 'bits':n.bit_length(), 'digits':len(str(n)),
        'factors':[{'value':str(p),'status':'prime' if p < 2**64 else 'probable_prime'} for p in factors],
        'cofactor':str(remaining), 'complete':remaining == 1, 'verified':verified,
        'steps':budget.steps, 'work_unit_definition':'rho polynomial evaluations / Fermat trials / p-1 exponent bits / ECM curve setups and scalar bits; not equal CPU costs',
        'poly_evaluations':budget.poly_evaluations, 'gcd_calls':budget.gcd_calls, 'collision_replays':budget.collision_replays, 'ecm_curves':budget.ecm_curves, 'ecm_ladder_bits':budget.ecm_ladder_bits, 'ecm_rejected':budget.ecm_rejected,
        'elapsed_ms':round((monotonic()-start)*1000,3), 'phase_hits':phases,
        'profile':profile, 'kernel':kernel,
        'schedule':'A1-Gram-v1 (experimental)' if guided else 'PRNG',
        'method': ('Hybrid ECM₁ · ' if profile == 'hybrid' else '') + ('Brent–GMP' if kernel == 'brent' else 'Floyd · Python') + (' · A1-Gram' if guided else ' · PRNG'),
        'a1_speedup_proven':False, 'schedule_used':guided and (budget.poly_evaluations > 0 or budget.ecm_curves > 0),
    }


EXACT_COUNT_LIMIT = 10**14
EXACT_NTH_LIMIT = 10**12


def inverse_li(target):
    """Safeguarded Newton; the li inverse is a location estimate, NOT p_n."""
    target = mp.mpf(target)
    lo = mp.mpf('1.1')
    hi = max(mp.mpf(20),target*(mp.log(target+2)+mp.log(mp.log(target+3))+2))
    while mp.li(hi) < target:
        hi *= 2
    x = (lo+hi)/2 if target < 10 else target*(mp.log(target)+mp.log(mp.log(target))-1)
    x = max(lo,min(hi,x))
    for iteration in range(1,81):
        residual = mp.li(x)-target
        if abs(residual) <= mp.mpf('1e-55')*target:
            return x,iteration
        if residual < 0:
            lo = x
        else:
            hi = x
        proposal = x-residual*mp.log(x)
        x = proposal if lo < proposal < hi else (lo+hi)/2
    raise ArithmeticError('inverse li failed to converge')


def prime_query(value, mode='count', exact=True):
    n = integer(value,minimum=1)
    if mode not in ('count','nth'):
        raise ValueError('invalid_mode')
    start = monotonic()
    if exact:
        if n > (EXACT_COUNT_LIMIT if mode == 'count' else EXACT_NTH_LIMIT):
            raise ValueError('exact_limit')
        # primecount's native combinatorial algorithms and nth-prime search.
        result = prime_pi(n) if mode == 'count' else nth_prime(n)
        return {'value':str(result), 'exact':True, 'method':'primecount · native',
                'elapsed_ms':round((monotonic()-start)*1000,3)}
    with mp.workdps(70):
        iterations = None
        if mode == 'count':
            li = mp.li(n)
            result = mp.riemannr(n)
        else:
            result,iterations = inverse_li(n)
            li = None
        return {'value':mp.nstr(result,30), 'li':mp.nstr(li,30) if li is not None else None,
                'exact':False, 'method':'Riemann R' if mode == 'count' else 'li⁻¹ · safeguarded Newton (estimate)',
                'iterations':iterations, 'elapsed_ms':round((monotonic()-start)*1000,3)}


def matrix_audit():
    a = sp.Matrix(A1)
    g = sp.Matrix(gram_integer())
    leading = [g[:i,:i].det() for i in range(1,7)]
    p = a*g.inv()*a.T
    q = sp.eye(19)-p
    smith = smith_normal_form(a, domain=sp.ZZ)
    v = sp.Matrix([-1,0,-1,0,1,1,0,-1,2,1,-1,1,1,-5,4,1,1,-4,2])
    with mp.workdps(35):
        eigenvalues = list(reversed(list(mp.eigsy(mp.matrix(g.tolist()), eigvals_only=True))))
        eigenvalues = [float(x) for x in eigenvalues]
    return {
        'a1': A1, 'gram': g.tolist(), 'rank': 6 if leading[-1] else a.rank(), 'trace': int(sp.trace(g)),
        'determinant': str(leading[-1]), 'charpoly': [str(c) for c in g.charpoly().all_coeffs()],
        'leading_minors': list(map(str,leading)),
        'smith_invariants': [int(abs(smith[i,i])) for i in range(6)],
        'eigenvalues': eigenvalues, 'condition': eigenvalues[0]/eigenvalues[-1],
        'checks': {'gram_symmetric': g == g.T, 'positive_definite': all(v > 0 for v in leading),
                   'q_symmetric': q == q.T, 'q_idempotent': q*q == q,
                   'q_annihilates_a1': q*a == sp.zeros(19,6), 'q_trace_13': sp.trace(q) == 13,
                   'primitive': all(abs(smith[i,i]) == 1 for i in range(6)),
                   'short_vector_kernel': a.T*v == sp.zeros(6,1), 'short_vector_norm_76': (v.T*v)[0] == 76},
        'short_vector': list(v), 'successive_minima_proven': False,
        'orthogonal_unimodular_completion_possible': False,
    }


def spectral():
    # The xi expression is unconditional as an analytic function. Its identification
    # with the sum over ALL real zero ordinates is conditional on RH.
    with mp.workdps(40):
        a = mp.matrix(A1)
        values = mp.eigsy(a.T*a, eigvals_only=True)
        mus = []
        for lam in reversed(list(values)):
            s = mp.mpf('0.5') + mp.sqrt(lam)
            ld = 1/s + 1/(s-1) - mp.log(mp.pi)/2 + mp.digamma(s/2)/2 + mp.diff(mp.zeta,s)/mp.zeta(s)
            mus.append(ld/(2*mp.sqrt(lam)))
        zeros = [float(mp.im(mp.zetazero(k))) for k in range(1,11)]
        return {'mu': [mp.nstr(v,25) for v in mus], 'trace': mp.nstr(sum(mus),25),
                'determinant': mp.nstr(mp.fprod(mus),25), 'zeros': zeros,
                'rh_assumed_for_ordinate_identity': True, 'proof_of_rh': False}


def ecm_demo():
    n, x, y, a = 731, 7, 286, 200
    b = (y*y-x*x*x-a*x) % n
    denominator = 2*y % n
    inverse = pow(denominator,-1,n)
    slope = (3*x*x+a)*inverse % n
    x2 = (slope*slope-2*x) % n
    y2 = (slope*(x-x2)-y) % n
    return {'n': n, 'point': [x,y], 'a': a, 'b': b,
            'discriminant_gcd': gcd(4*a**3+27*b*b,n),
            'denominator': denominator, 'inverse': inverse, 'slope': slope,
            'double': [x2,y2], 'next_denominator': 2*y2 % n,
            'factor': gcd(2*y2,n), 'cofactor': 43}


def benchmark(bits=32, samples=6):
    if bits not in (24,32,40) or samples not in (4,6,8):
        raise ValueError('out_of_range')
    rng = Random(2026)
    rows = []
    for _ in range(samples):
        p = int(sp.nextprime(rng.randrange(2**(bits//2-1), 2**(bits//2))))
        q = int(sp.nextprime(rng.randrange(2**(bits//2-1), 2**(bits//2))))
        n = p*q
        guided = factor(str(n), True, steps=100_000, seconds=.7, profile='rho')
        baseline = factor(str(n), False, seed=2026, steps=100_000, seconds=.7, profile='rho')
        rows.append({'n': str(n), 'guided': guided, 'baseline': baseline})
    return {'rows': rows, 'seed': 2026, 'bits': bits, 'samples': samples,
            'claim_of_speedup': False, 'algorithm': 'Brent–GMP rho-only, equal polynomial-evaluation budgets; not SIQS or ECM', 'schedule':'A1-Gram-v1 (experimental)'}


def sat(clauses):
    """Exact bounded DPLL: unit propagation, pure literals, occurrence branching.

    A verified witness certifies SAT. UNSAT means both branches were fully closed;
    no probabilistic cutoff or AI answer is interpreted as UNSAT.
    """
    if not isinstance(clauses,list) or len(clauses) > 64:
        raise ValueError('invalid_cnf')
    if any(not isinstance(c,list) or len(c) > 32 for c in clauses):
        raise ValueError('invalid_cnf')
    literals = [v for c in clauses for v in c]
    if any(type(v) is not int or not 1 <= abs(v) <= 16 for v in literals):
        raise ValueError('invalid_cnf')
    variables = sorted({abs(v) for v in literals})
    # Tautologies and duplicate literals need no search, but keep the input for
    # an independent witness check at the end.
    normalized = [frozenset(c) for c in clauses if not any(-v in c for v in c)]
    visited = 0
    def assign(cnf,value):
        return [c-{ -value } for c in cnf if value not in c]
    def solve(cnf,assignment):
        nonlocal visited
        visited += 1
        while cnf:
            if any(not c for c in cnf):
                return None
            unit = next((next(iter(c)) for c in cnf if len(c) == 1),None)
            if unit is None:
                all_lits = set().union(*cnf)
                unit = next((v for v in sorted(all_lits) if -v not in all_lits),None)
            if unit is None:
                break
            assignment[abs(unit)] = unit > 0
            cnf = assign(cnf,unit)
        if not cnf:
            return assignment
        counts = {}
        for c in cnf:
            for v in c:
                counts[abs(v)] = counts.get(abs(v),0)+1
        variable = max(sorted(counts),key=counts.get)
        for value in (variable,-variable):
            candidate = dict(assignment)
            candidate[variable] = value > 0
            result = solve(assign(cnf,value),candidate)
            if result is not None:
                return result
        return None
    witness = solve(normalized,{})
    if witness is not None:
        witness = {v:witness.get(v,False) for v in variables}
        if not all(any(witness[abs(v)] == (v > 0) for v in c) for c in clauses):
            raise ArithmeticError('invalid SAT certificate')
    return {'satisfiable':witness is not None, 'assignment':witness, 'verified':True,
            'visited':visited, 'method':'DPLL · unit propagation + pure literals',
            'worst_case':'exponential; not a solution of P versus NP'}


@lru_cache(maxsize=2)
def li_coefficients(count=8):
    from server.certificates import certified_li
    return certified_li(count)


def verify_factor(n, candidate):
    n = integer(n)
    d = integer(candidate, minimum=1)
    divides = n % d == 0
    return {'n': str(n), 'candidate': str(d), 'divides': divides,
            'nontrivial': divides and 1 < d < n,
            'gcd': str(gcd(n,d)), 'quotient': str(n//d) if divides else None,
            'remainder': str(n % d), 'certified': True}


def ecm_search(value, guided=True, bound=1000, curves=4, seconds=2, steps=80_000):
    n = integer(value)
    if type(bound) is not int or bound not in (100,500,1000) or type(curves) is not int or curves not in (2,4,8,16):
        raise ValueError('out_of_range')
    started = monotonic()
    budget = Budget(seconds,steps)
    rng = Random(2026)
    divisor,reason = None,'curve_limit'
    input_primality = None
    if sp.isprime(n):
        input_primality = 'prime' if n < 2**64 else 'probable_prime'
        reason = 'prime_input'
    else:
        try:
            sigmas = lambda attempt: (6+gram_schedule(n,attempt+1_000_000,A1,gram_integer())[0] % (n-6)
                                       if guided else rng.randrange(6,n))
            divisor = stage_one(n,sigmas,smooth_prime_powers(bound),budget,curves)
            if divisor:
                if not 1 < divisor < n or n % divisor:
                    raise ArithmeticError('invalid ECM divisor')
                reason = 'factor_found'
        except TimeoutError:
            reason = 'budget'
    return {'n':str(n), 'factor':str(divisor) if divisor else None,
            'cofactor':str(n//divisor) if divisor else str(n),
            'found':divisor is not None, 'split_verified':divisor is not None and divisor*(n//divisor) == n,
            'input_primality':input_primality, 'stop_reason':reason,
            'curves_attempted':budget.ecm_curves, 'curves_limit':curves,
            'curves_rejected':budget.ecm_rejected, 'ladder_bits':budget.ecm_ladder_bits,
            'gcd_calls':budget.gcd_calls, 'steps':budget.steps, 'B1':bound,
            'elapsed_ms':round((monotonic()-started)*1000,3),
            'schedule':'A1-Gram → Suyama' if guided else 'PRNG → Suyama',
            'stage2_implemented':False, 'a1_speedup_proven':False}


def ecm_comparison(data):
    n = data.get('n','')
    bound,curves = data.get('bound',1000),data.get('curves',4)
    guided = ecm_search(n,True,bound,curves)
    baseline = ecm_search(n,False,bound,curves)
    return {'n':guided['n'], 'guided':guided, 'baseline':baseline, 'seed':2026,
            'claim_of_speedup':False, 'algorithm':'Stage-one Montgomery ECM, equal B1/curve/work/time limits; early exit on first split',
            'prime_factors_certified':False}


def dynamic_map(value):
    n = integer(value,minimum=3)
    features = centered_features(n,A1,gram_integer())
    return {'n':str(n), **features,
            'parameters':[{'attempt':i,'start':str(y),'constant':str(c)}
                          for i in range(3) for y,c in [gram_schedule(n,i,A1,gram_integer())]],
            'schedule':'A1-Gram-v1', 'a1_unchanged':True,
            'novelty_or_speedup_claim':False,
            'role':'rho seed generation only; no RH implication'}


def dispatch(kind, data):
    if kind == 'ecm-compare':
        return ecm_comparison(data)
    if kind == 'a1-map':
        return dynamic_map(data.get('n',''))
    if kind in ('rh-criterion','rh-defect'):
        from server.research import rh_criterion, quartet_defect
        return rh_criterion(gram_integer()) if kind == 'rh-criterion' else quartet_defect(data)
    if kind == 'rh-study':
        return li_coefficients()
    if kind == 'verify':
        return verify_factor(data.get('n',''),data.get('candidate',''))
    if kind == 'sat':
        return sat(data.get('clauses'))
    if kind == 'factor':
        return factor(data.get('n',''), guided=data.get('guided', True) is True)
    if kind == 'primes':
        return prime_query(data.get('n',''), data.get('mode','count'), data.get('exact', True) is True)
    if kind == 'matrix':
        return matrix_audit()
    if kind == 'spectral':
        return spectral()
    if kind == 'ecm':
        return ecm_demo()
    if kind == 'benchmark':
        return benchmark(data.get('bits',32), data.get('samples',6))
    raise ValueError('unknown_operation')
