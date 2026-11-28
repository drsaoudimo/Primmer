"""Finite rigorous ball-arithmetic enclosures. This module does NOT prove RH."""
from math import comb, factorial


def certified_li(count=8, precision_bits=256):
    from flint import arb, acb, arb_series, ctx
    if type(count) is not int or not 1 <= count <= 8:
        raise ValueError('out_of_range')
    if type(precision_bits) is not int or not 128 <= precision_bits <= 512:
        raise ValueError('out_of_range')
    with ctx.workprec(precision_bits):
        # t*zeta(1+t) = 1 + sum (-1)^(k-1) gamma_(k-1) t^k/(k-1)!
        a = [arb(1)]+[(-1)**(k-1)*acb.stieltjes(k-1).real/factorial(k-1) for k in range(1,count+1)]
        precision = count+1
        # Nonconstant coefficients of log xi(1+t). Omitting -log(2) only
        # changes the constant term, which never contributes to a Li coefficient.
        log_xi = (arb_series([1,1],prec=precision).log()
                  + arb_series([arb('0.5'),arb('0.5')],prec=precision).lgamma()
                  + arb_series(a,prec=precision).log()
                  - arb_series([arb.pi().log()/2]*2,prec=precision))
        coefficients, intervals = [],[]
        for n in range(1,count+1):
            value = sum((k*comb(n,k)*log_xi[k] for k in range(1,n+1)),arb(0))
            if not value.is_finite():
                raise ArithmeticError('nonfinite enclosure')
            lo,hi = value.lower().fmpq(),value.upper().fmpq()
            coefficients.append(value.mid().str(28,radius=False))
            intervals.append({'index':n, 'ball':value.str(32),
                              'lower':{'numerator':str(lo.p),'denominator':str(lo.q)},
                              'upper':{'numerator':str(hi.p),'denominator':str(hi.q)},
                              'strictly_positive':bool(value > 0)})
    return {'coefficients':coefficients,'intervals':intervals,
            'tested':count,'all_tested_positive':all(v['strictly_positive'] for v in intervals),
            'method':'FLINT/Arb · Stieltjes + log-gamma Taylor ball arithmetic',
            'precision_bits':precision_bits,'rigorous_error_bound':True,
            'finite_evidence_only':True,'proof_of_rh':False,
            'certificate_scope':'Only the first eight coefficients, not all n. Relies on the analytic formula and FLINT/Arb correctness, not a formal proof assistant.',
            'criterion':'RH iff every Li coefficient lambda_n >= 0 for all n >= 1'}
