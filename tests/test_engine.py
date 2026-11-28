import json
import hashlib
from math import prod
import unittest
from unittest.mock import patch

from server.engine import (A1, DET, factor, prime_query, matrix_audit,
                           integer, spectral, sat, ecm_demo, benchmark, verify_factor)
from server import app


class IntegerTests(unittest.TestCase):
    def test_rejects_malformed_inputs(self):
        for value in ('', '-15', '1.5', '1e9', '1,000', '٣١', '0', '1', '2'*311):
            with self.subTest(value=value), self.assertRaises(ValueError):
                integer(value)

    def test_big_integer_preserved(self):
        n = 2**1023 + 19
        self.assertEqual(integer(str(n)), n)
        with self.assertRaises(ValueError):
            integer(str(2**1024))


class FactorTests(unittest.TestCase):
    def test_examples_and_multiplicities(self):
        for n in (2,17,64,731,10403,1000036000099,99991**2,2*3*3*103):
            for guided in (True,False):
                with self.subTest(n=n,guided=guided):
                    result = factor(str(n), guided=guided)
                    self.assertTrue(result['complete'])
                    self.assertTrue(result['verified'])
                    self.assertEqual(prod(int(f['value']) for f in result['factors']),n)
                    self.assertEqual(result['factors'],sorted(result['factors'],key=lambda f:int(f['value'])))

    def test_budget_returns_cofactor_not_prime_label(self):
        n = 1000000000100000000002379
        result = factor(str(n),steps=1)
        self.assertFalse(result['complete'])
        self.assertEqual(int(result['cofactor']),n)
        self.assertEqual(result['factors'],[])
        self.assertTrue(result['verified'])

    def test_partial_product_with_small_factors(self):
        n = 6*1000000000100000000002379
        result = factor(str(n),steps=1)
        self.assertFalse(result['complete'])
        self.assertEqual(prod(int(f['value']) for f in result['factors'])*int(result['cofactor']),n)

    def test_300_plus_bits_and_probable_prime_label(self):
        p = 2**521-1
        result = factor(str(p*3))
        self.assertTrue(result['complete'])
        self.assertEqual(result['factors'][-1],{'value':str(p),'status':'probable_prime'})
        self.assertTrue(result['verified'])

    def test_reproducible_steps(self):
        a,b = factor('1000036000099'),factor('1000036000099')
        self.assertEqual(a['steps'],b['steps'])
        self.assertEqual(a['factors'],b['factors'])


class CandidateTests(unittest.TestCase):
    def test_verification_is_exact(self):
        self.assertTrue(verify_factor('10403','101')['nontrivial'])
        self.assertEqual(verify_factor('10403','101')['quotient'],'103')
        self.assertFalse(verify_factor('10403','102')['divides'])
        self.assertFalse(verify_factor('10403','1')['nontrivial'])
        self.assertFalse(verify_factor('10403','10403')['nontrivial'])
        huge = 3*(2**521-1)
        self.assertEqual(verify_factor(str(huge),'3')['quotient'],str(2**521-1))


class PrimeTests(unittest.TestCase):
    def test_known_counts(self):
        for n,expected in ((1,0),(2,1),(10,4),(100,25),(1_000_000,78498),(10_000_000,664579)):
            self.assertEqual(prime_query(str(n))['value'],str(expected))

    def test_nth(self):
        for n,expected in ((1,2),(100,541),(10000,104729),(100000,1299709)):
            self.assertEqual(prime_query(str(n),'nth')['value'],str(expected))

    def test_limits(self):
        for n,mode in ((10**14+1,'count'),(10**12+1,'nth')):
            with self.assertRaisesRegex(ValueError,'exact_limit'):
                prime_query(str(n),mode)

    def test_approximation_is_explicit(self):
        for mode in ('count','nth'):
            result = prime_query(str(2**300),mode,False)
            self.assertFalse(result['exact'])
            self.assertIn('method',result)


class GeometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.audit = matrix_audit()

    def test_matrix_values_are_immutable_reference(self):
        digest = hashlib.sha256(json.dumps(A1,separators=(',',':')).encode()).hexdigest()
        self.assertEqual(digest,'db874f86c5c3931ef0dc588c68af2b1f36cfe7ccb58aa12b16186a375ff63f10')

    def test_reference(self):
        a = self.audit
        self.assertEqual((len(A1),len(A1[0])),(19,6))
        self.assertEqual(a['determinant'],str(DET))
        self.assertEqual(a['trace'],661098)
        self.assertEqual(a['rank'],6)
        self.assertEqual(a['charpoly'],['1','-661098','54256837231','-1199302766307317','5371625075593074358','-7367101492493774899610',str(DET)])
        self.assertTrue(all(a['checks'].values()))
        self.assertEqual(a['smith_invariants'],[1]*6)
        self.assertFalse(a['orthogonal_unimodular_completion_possible'])
        self.assertFalse(a['successive_minima_proven'])
        self.assertAlmostEqual(a['condition'],910.58465945,places=7)

    def test_spectral(self):
        result = spectral()
        self.assertAlmostEqual(float(result['trace']),0.0478310177626438276,places=16)
        self.assertAlmostEqual(float(result['determinant'])/5.560489574911302e-14,1,places=12)
        self.assertEqual(len(result['mu']),6)
        self.assertTrue(all(float(x)>0 for x in result['mu']))
        self.assertTrue(result['rh_assumed_for_ordinate_identity'])
        self.assertFalse(result['proof_of_rh'])

    def test_ecm_corrected_arithmetic(self):
        r = ecm_demo()
        self.assertEqual((r['inverse'],r['slope']),(354,30))
        self.assertEqual(r['double'],[155,391])
        self.assertEqual(r['factor']*r['cofactor'],731)
        self.assertEqual(r['discriminant_gcd'],1)


class SATTests(unittest.TestCase):
    def test_sat_certificate(self):
        clauses = [[1,2],[-1,3],[-2,-3]]
        r = sat(clauses)
        self.assertTrue(r['satisfiable'])
        self.assertTrue(all(any(r['assignment'][abs(v)]==(v>0) for v in c) for c in clauses))

    def test_unsat_and_empty(self):
        self.assertFalse(sat([[1],[-1]])['satisfiable'])
        self.assertFalse(sat([[]])['satisfiable'])
        self.assertTrue(sat([])['satisfiable'])

    def test_bounds(self):
        for cnf in ([[17]], [[0]], [[True]], [[1.1]], None, [1], [[1]]*65):
            with self.subTest(cnf=cnf), self.assertRaises(ValueError):
                sat(cnf)


class ProviderTests(unittest.TestCase):
    def test_only_zero_price_models(self):
        with patch.object(app,'router',return_value={'data':[
            {'id':'free','name':'Free','pricing':{'prompt':'0','completion':'0'}},
            {'id':'paid','pricing':{'prompt':'0.1','completion':'0'}},
            {'id':'missing','pricing':{}}]}):
            with patch.dict(app.MODEL_CACHE,{'time':0,'models':[]}):
                self.assertEqual(app.models(),[{'id':'free','name':'Free'}])

    def test_provider_error_redacted(self):
        from urllib.error import HTTPError
        with patch.object(app,'urlopen',side_effect=HTTPError('https://example.test',401,'sensitive',{},None)):
            with self.assertRaisesRegex(ValueError,'^provider_error$'):
                app.router('models')


if __name__ == '__main__':
    unittest.main()
