"""Exact conditional identities, not numerical or formal proofs of RH."""
from fractions import Fraction
import re

import sympy as sp


def rh_criterion(gram):
    """Check the quartet identity and an exact trace bound for this fixed G.

    The conditional infinite-series argument is documented in MATHEMATICS.md.
    We have neither a supplied low-zero certificate nor an exact infinite sum.
    """
    lam, gamma, delta = sp.symbols('lambda gamma delta', positive=True)
    denominator = (lam-delta**2+gamma**2)**2 + 4*delta**2*gamma**2
    direct = 2*(lam-delta**2+gamma**2)/denominator - 2/(lam+gamma**2)
    factored = 2*delta**2*(lam-3*gamma**2-delta**2)/((lam+gamma**2)*denominator)
    residual = sp.factor(direct-factored)
    trace = sum(gram[i][i] for i in range(6))
    matrix = sp.Matrix(gram)
    sylvester = [matrix[:i,:i].det() for i in range(1,7)]
    return {
        'identity_residual':str(residual), 'identity_verified':residual == 0,
        'gram_positive_definite':all(v > 0 for v in sylvester),
        'trace_bound':trace, 'cutoff':470, 'three_cutoff_squared':3*470**2,
        'bound_margin':3*470**2-trace,
        'uniform_sign_bound_verified':3*470**2 > trace,
        'low_zeros_certificate_supplied':False,
        'infinite_equality_proven':False, 'proof_of_rh':False,
        'conditional_theorem':'If all zeros with 0 < Im(rho) <= 470 are on the critical line, then F(lambda)=S(lambda) at any one Gram eigenvalue implies RH. S counts ALL upper half-plane zeros with multiplicity.',
        'not_certified_by_this_check':'This symbolic identity is not a formal proof assistant certificate of the infinite-series theorem.',
    }


def _decimal(value):
    text = str(value)
    # Strict finite decimal grammar; never evaluate arbitrary expressions.
    if len(text) > 24 or not re.fullmatch(r'-?[0-9]{1,13}(?:\.[0-9]{1,10})?',text):
        raise ValueError('invalid_decimal')
    return Fraction(text)


def quartet_defect(data):
    lam = _decimal(data.get('lambda','625'))
    gamma = _decimal(data.get('gamma','500'))
    delta = _decimal(data.get('delta','0.25'))
    if not (0 < lam <= 10**6 and 1 <= gamma <= 10**12 and abs(delta) < Fraction(1,2)):
        raise ValueError('out_of_range')
    denominator = (lam-delta**2+gamma**2)**2+4*delta**2*gamma**2
    direct = 2*(lam-delta**2+gamma**2)/denominator - 2/(lam+gamma**2)
    value = 2*delta**2*(lam-3*gamma**2-delta**2)/((lam+gamma**2)*denominator)
    if direct != value:
        raise ArithmeticError('quartet identity failure')
    # The rational sign is exact; the decimal display is only a convenience.
    decimal = str(sp.Rational(value.numerator,value.denominator).evalf(24))
    return {'difference_exact':str(value), 'difference_decimal':decimal,
            'sign':(value > 0)-(value < 0), 'identity_verified':True,
            'sign_is_exact':True, 'synthetic_parameters_not_zeta_zeros':True,
            'proof_of_rh':False}
