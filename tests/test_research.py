from fractions import Fraction
from itertools import product
from math import prod
from random import Random
import unittest

import mpmath as mp
import sympy as sp

from server import app
from server.algorithms import Budget, brent, gram_schedule
from server.engine import (A1, gram_integer, factor, dynamic_map, prime_query,
                           inverse_li, sat, li_coefficients, dispatch)
from server.research import rh_criterion, quartet_defect


class DynamicMapTests(unittest.TestCase):
    def test_exact_coordinates_and_reproducibility(self):
        m = dynamic_map('10403')
        r = sp.Matrix(m['residues'])
        z = sp.Matrix(A1).T*r
        self.assertEqual(list(z),m['coordinates'])
        self.assertEqual(list(sp.Matrix(gram_integer())*z),m['gram_coordinates'])
        self.assertEqual(m,dynamic_map('10403'))
        self.assertNotEqual(m['parameters'],dynamic_map('10404')['parameters'])
        self.assertTrue(m['a1_unchanged'])
        self.assertFalse(m['novelty_or_speedup_claim'])

    def test_parameters_are_in_valid_ranges(self):
        for n in (3,15,10403,2**521-1):
            for attempt in range(4):
                y,c = gram_schedule(n,attempt,A1,gram_integer())
                self.assertTrue(2 <= y < n)
                self.assertTrue(1 <= c < n)
        with self.assertRaises(ValueError):
            dynamic_map('2')


class KernelTests(unittest.TestCase):
    def test_batch_collision_replay(self):
        budget = Budget(1,10000)
        divisor = brent(35,lambda attempt:(2,1+attempt),budget)
        self.assertEqual(35 % divisor,0)
        self.assertTrue(1 < divisor < 35)
        self.assertGreater(budget.collision_replays,0)

    def test_independent_floyd_and_brent_products(self):
        rng = Random(919)
        for _ in range(30):
            n = int(sp.nextprime(rng.randrange(50,30000)))*int(sp.nextprime(rng.randrange(50,30000)))
            for kernel in ('brent','floyd'):
                for guided in (True,False):
                    result = factor(str(n),guided=guided,profile='rho',kernel=kernel)
                    self.assertTrue(result['complete'])
                    self.assertEqual(prod(int(f['value']) for f in result['factors']),n)
                    self.assertTrue(result['verified'])

    def test_fermat_and_pminus1_prepasses(self):
        r = factor('10403')
        self.assertEqual(r['phase_hits']['fermat'],1)
        self.assertFalse(r['schedule_used'])
        r = factor(str(65537*1000000000000000003))
        self.assertEqual(r['phase_hits']['p_minus_1'],1)
        self.assertTrue(r['complete'])

    def test_budget_invariants_every_profile(self):
        n = 6*int(sp.nextprime(2**39))*int(sp.nextprime(2**43))
        for profile in ('rho','hybrid'):
            for limit in (0,1,2,50):
                r = factor(str(n),steps=limit,profile=profile)
                self.assertLessEqual(r['steps'],limit)
                self.assertEqual(prod(int(f['value']) for f in r['factors'])*int(r['cofactor']),n)
                self.assertTrue(r['verified'])
        self.assertFalse(factor(str(n),seconds=0)['complete'])


class ImprovedPrimeTests(unittest.TestCase):
    def test_native_known_large_values(self):
        self.assertEqual(prime_query(str(10**12))['value'],'37607912018')
        self.assertEqual(prime_query(str(10**14))['value'],'3204941750802')
        self.assertEqual(prime_query(str(10**9),'nth')['value'],'22801763489')
        self.assertEqual(prime_query(str(10**12),'nth')['value'],'29996224275833')

    def test_newton_residual_and_small_n(self):
        with mp.workdps(70):
            for n in (1,2,10,1000000,2**300,2**1023):
                x,iterations = inverse_li(n)
                self.assertLess(abs(mp.li(x)-n)/n,mp.mpf('1e-50'))
                self.assertLess(iterations,25)
        self.assertFalse(prime_query('1','nth',False)['exact'])

    def test_prime_query_cache_is_visible_and_keyed(self):
        with app.CACHE_LOCK:
            app.CACHE.clear()
        first = app.bounded('primes',{'n':'1000'})
        second = app.bounded('primes',{'n':'1000'})
        other = app.bounded('primes',{'n':'1001'})
        self.assertTrue(first['ok'])
        self.assertFalse(first['runtime']['cache_hit'])
        self.assertTrue(second['runtime']['cache_hit'])
        self.assertFalse(other['runtime']['cache_hit'])
        second['result']['value']='tampered'
        self.assertEqual(app.bounded('primes',{'n':'1000'})['result']['value'],'168')


class RiemannResearchTests(unittest.TestCase):
    def test_conditional_criterion_does_not_claim_rh(self):
        r = rh_criterion(gram_integer())
        self.assertTrue(r['identity_verified'])
        self.assertTrue(r['gram_positive_definite'])
        self.assertTrue(r['uniform_sign_bound_verified'])
        self.assertEqual(r['bound_margin'],1602)
        self.assertFalse(r['low_zeros_certificate_supplied'])
        self.assertFalse(r['infinite_equality_proven'])
        self.assertFalse(r['proof_of_rh'])

    def test_defect_exact_signs_and_identity(self):
        for lam,gamma,delta,sign in [('625','500','.25',-1),('500','10','.25',1),('625','500','0',0),('300.0625','10','.25',0)]:
            # API grammar requires a leading zero.
            delta = '0'+delta if delta.startswith('.') else delta
            result = quartet_defect({'lambda':lam,'gamma':gamma,'delta':delta})
            self.assertEqual(result['sign'],sign)
            l,g,d = map(Fraction,(lam,gamma,delta))
            den = (l-d*d+g*g)**2+4*d*d*g*g
            independent = 2*(l-d*d+g*g)/den - 2/(l+g*g)
            self.assertEqual(Fraction(result['difference_exact']),independent)
            self.assertFalse(result['proof_of_rh'])
            self.assertTrue(result['synthetic_parameters_not_zeta_zeros'])

    def test_defect_validates_without_evaluating_expressions(self):
        for field,value in [('delta','1/4'),('gamma','1e9'),('lambda','__import__("os")'),('delta','0.5'),('lambda','0'),('gamma','0')]:
            with self.assertRaises(ValueError):
                quartet_defect({field:value})

    def test_li_coefficients_are_finite_numerical_evidence_only(self):
        result = li_coefficients()
        self.assertEqual(result['tested'],8)
        self.assertAlmostEqual(float(result['coefficients'][0]),0.0230957089661210338,places=16)
        self.assertAlmostEqual(float(result['coefficients'][-1]),1.46575567714706063,places=14)
        self.assertTrue(result['all_tested_positive'])
        self.assertTrue(result['rigorous_error_bound'])
        self.assertTrue(result['finite_evidence_only'])
        self.assertFalse(result['proof_of_rh'])
        self.assertEqual(dispatch('rh-study',{}),result)


class DPLLTests(unittest.TestCase):
    def test_random_formulas_against_exhaustive_reference(self):
        rng = Random(765)
        for _ in range(200):
            variables = rng.randrange(1,7)
            cnf = [[rng.choice((-1,1))*rng.randrange(1,variables+1) for _ in range(rng.randrange(0,5))] for _ in range(rng.randrange(0,15))]
            expected = any(all(any(bits[abs(v)-1] == (v>0) for v in c) for c in cnf) for bits in product((False,True),repeat=variables))
            result = sat(cnf)
            self.assertEqual(result['satisfiable'],expected)
            self.assertTrue(result['verified'])

    def test_unit_contradiction_needs_one_node(self):
        cnf = [[1],[-1]]+[[i,-i] for i in range(2,17)]
        result = sat(cnf)
        self.assertFalse(result['satisfiable'])
        self.assertEqual(result['visited'],1)
