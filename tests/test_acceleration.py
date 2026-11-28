from fractions import Fraction
from threading import Thread
import os
from time import sleep
import unittest

import mpmath as mp
import sympy as sp
from flint import ctx

from server.certificates import certified_li
from server.ecm import ladder
from server.engine import ecm_search, factor
from server.workers import WorkerPool


def protocol_test_worker(connection, max_jobs):
    """Test-only worker target, never an HTTP-accessible operation."""
    try:
        for _ in range(max_jobs):
            kind,data = connection.recv()
            if kind == 'sleep':
                sleep(data['seconds'])
            if kind == 'crash':
                os._exit(7)
            connection.send({'ok':True,'result':{'value':data.get('value')}})
    except (EOFError,BrokenPipeError):
        pass
    finally:
        connection.close()


class WorkerTests(unittest.TestCase):
    def test_reuse_and_retirement(self):
        pool = WorkerPool(size=1,max_jobs=2,target=protocol_test_worker)
        try:
            first,warm1 = pool.run('echo',{'value':1})
            second,warm2 = pool.run('echo',{'value':2})
            third,warm3 = pool.run('echo',{'value':3})
            self.assertEqual([first['result']['value'],second['result']['value'],third['result']['value']],[1,2,3])
            self.assertEqual([warm1,warm2,warm3],[False,True,False])
        finally:
            pool.close()

    def test_timeout_kills_worker_without_stale_response(self):
        pool = WorkerPool(size=1,target=protocol_test_worker)
        try:
            self.assertTrue(pool.run('echo',{'value':'warm'})[0]['ok'])
            timed,_ = pool.run('sleep',{'seconds':3,'value':'stale'},timeout=.05)
            self.assertEqual(timed['error'],'timeout')
            following,reused = pool.run('echo',{'value':'new'})
            self.assertEqual(following['result']['value'],'new')
            self.assertFalse(reused)
        finally:
            pool.close()

    def test_crash_recovers(self):
        pool = WorkerPool(size=1,target=protocol_test_worker)
        try:
            self.assertEqual(pool.run('crash',{})[0]['error'],'worker_error')
            self.assertTrue(pool.run('echo',{})[0]['ok'])
        finally:
            pool.close()

    def test_busy_is_immediate_and_bounded(self):
        pool = WorkerPool(size=1,target=protocol_test_worker)
        try:
            pool.run('echo',{})
            returned = []
            thread = Thread(target=lambda:returned.append(pool.run('sleep',{'seconds':.3})))
            thread.start()
            # Observe that the only slot is checked out, instead of assuming a
            # thread scheduling delay is sufficient.
            for _ in range(100):
                if pool.available.empty():
                    break
                sleep(.005)
            self.assertEqual(pool.run('echo',{})[0]['error'],'busy')
            thread.join(timeout=3)
            self.assertFalse(thread.is_alive())
            self.assertTrue(returned[0][0]['ok'])
        finally:
            pool.close()

    def test_shutdown_releases_processes_and_blocks_new_jobs(self):
        pool = WorkerPool(size=1,target=protocol_test_worker)
        pool.run('echo',{})
        process = pool.slots[0].process
        pool.close()
        self.assertFalse(process.is_alive())
        self.assertEqual(pool.run('echo',{})[0]['error'],'worker_error')

    def test_real_dispatch_reuses_after_validation_error_and_precision_changes(self):
        pool = WorkerPool(size=1)
        try:
            self.assertFalse(pool.run('factor',{'n':'not-a-number'})[0]['ok'])
            li,reused = pool.run('rh-study',{})
            self.assertTrue(reused)
            self.assertTrue(li['result']['rigorous_error_bound'])
            approx,_ = pool.run('primes',{'n':str(2**300),'mode':'count','exact':False})
            self.assertTrue(approx['ok'])
            self.assertFalse(approx['result']['exact'])
            self.assertEqual(pool.run('rh-study',{})[0],li)
            self.assertEqual(pool.run('primes',{'n':'1000'})[0]['result']['value'],'168')
        finally:
            pool.close()


class ECMTests(unittest.TestCase):
    def test_montgomery_ladder_against_affine_group_law(self):
        # Independent affine arithmetic on y^2=x^3+6x^2+x over F_101.
        prime,A = 101,6
        point = next((x,y) for x in range(2,100) for y in range(1,101) if (y*y-x**3-A*x*x-x)%prime == 0)
        def add(p,q):
            if p is None:return q
            if q is None:return p
            x,y = p
            u,v = q
            if x == u and (y+v)%prime == 0:return None
            slope = ((3*x*x+2*A*x+1)*pow(2*y,-1,prime) if p == q else (v-y)*pow(u-x,-1,prime))%prime
            nx = (slope*slope-A-x-u)%prime
            return nx,(slope*(x-nx)-y)%prime
        expected = None
        for scalar in range(0,25):
            x,z = ladder((sp.Integer(point[0]),sp.Integer(1)),scalar,2,prime)
            if expected is None:
                self.assertEqual(int(z)%prime,0)
            else:
                self.assertEqual(int(x)*pow(int(z),-1,prime)%prime,expected[0])
            expected = add(expected,point)

    def test_stage_one_finds_verified_splits_not_prime_claims(self):
        for n in (10403,1000036000099,1000003*(2**521-1)):
            r = ecm_search(str(n),curves=8)
            self.assertTrue(r['found'])
            self.assertTrue(r['split_verified'])
            self.assertEqual(int(r['factor'])*int(r['cofactor']),n)
            self.assertFalse(r['stage2_implemented'])
            self.assertFalse(r['a1_speedup_proven'])

    def test_hybrid_uses_ecm_for_large_residual(self):
        n = 1000003*int(sp.nextprime(2**127+12345))
        r = factor(str(n))
        self.assertTrue(r['complete'])
        self.assertTrue(r['verified'])
        self.assertGreater(r['ecm_curves'],0)
        self.assertTrue(r['schedule_used'])

    def test_budget_curve_limit_and_prime_are_not_silent_success(self):
        n = str(int(sp.nextprime(2**70))*int(sp.nextprime(2**75)))
        r = ecm_search(n,steps=0)
        self.assertFalse(r['found'])
        self.assertEqual(r['stop_reason'],'budget')
        r = ecm_search('101')
        self.assertEqual(r['stop_reason'],'prime_input')
        self.assertFalse(r['found'])
        for bad in (True,999999):
            with self.assertRaises(ValueError):
                ecm_search(n,bound=bad)
        for limit in (1,2,10,50):
            r = ecm_search(n,steps=limit)
            self.assertLessEqual(r['steps'],limit)
            self.assertLessEqual(r['curves_attempted'],4)
            if r['found']:
                self.assertEqual(int(r['factor'])*int(r['cofactor']),int(n))


class CertifiedLiTests(unittest.TestCase):
    def test_rational_bounds_are_positive_and_contain_high_precision_reference(self):
        r = certified_li()
        self.assertTrue(r['rigorous_error_bound'])
        self.assertTrue(r['finite_evidence_only'])
        self.assertFalse(r['proof_of_rh'])
        self.assertEqual(len(r['intervals']),8)
        # A separate high-precision numerical formula is a regression check,
        # not the source of rigor. The rigor comes from outward Arb bounds.
        with mp.workdps(110):
            reference = 1+mp.euler/2-mp.log(4*mp.pi)/2
            interval = r['intervals'][0]
            lo = Fraction(int(interval['lower']['numerator']),int(interval['lower']['denominator']))
            hi = Fraction(int(interval['upper']['numerator']),int(interval['upper']['denominator']))
            self.assertLess(mp.mpf(lo.numerator)/lo.denominator,reference)
            self.assertGreater(mp.mpf(hi.numerator)/hi.denominator,reference)
        with mp.workdps(110):
            # Independent mpmath coefficient construction using polygamma.
            from math import comb, factorial
            a = [mp.mpf(1)]+[(-1)**(k-1)*mp.stieltjes(k-1)/factorial(k-1) for k in range(1,9)]
            logarithm = mp.taylor(lambda t:mp.log(mp.polyval(list(reversed(a)),t)),0,8)
            b = [mp.mpf(0)]+[(-1)**(k+1)/mp.mpf(k)+mp.polygamma(k-1,mp.mpf('.5'))/(2**k*factorial(k))+logarithm[k]-(mp.log(mp.pi)/2 if k == 1 else 0) for k in range(1,9)]
            for entry in r['intervals']:
                lo = Fraction(int(entry['lower']['numerator']),int(entry['lower']['denominator']))
                hi = Fraction(int(entry['upper']['numerator']),int(entry['upper']['denominator']))
                self.assertTrue(0 < lo < hi)
                self.assertTrue(entry['strictly_positive'])
                n = entry['index']
                reference = mp.fsum(k*comb(n,k)*b[k] for k in range(1,n+1))
                self.assertLess(mp.mpf(lo.numerator)/lo.denominator,reference)
                self.assertGreater(mp.mpf(hi.numerator)/hi.denominator,reference)

    def test_context_is_restored_for_persistent_workers(self):
        original = ctx.prec
        certified_li(4)
        self.assertEqual(ctx.prec,original)
        with self.assertRaises(ValueError):certified_li(9)
        with self.assertRaises(ValueError):certified_li(4,precision_bits=10)


class ServerBootTests(unittest.TestCase):
    def test_fresh_server_initializes_native_modules_before_inline_threads(self):
        # Importing cysignals for the first time in a handler thread raises
        # ValueError. Test a genuinely fresh interpreter, not this test runner's
        # already-imported engine, so that initialization-order regression stays
        # covered. No production server or credentials are required.
        import json
        import socket
        import subprocess
        import sys
        from time import monotonic
        from urllib.request import Request, urlopen
        with socket.socket() as sock:
            sock.bind(('127.0.0.1',0))
            port = sock.getsockname()[1]
        env = {**os.environ,'PORT':str(port)}
        env.pop('OPENROUTER_API_KEY',None)
        process = subprocess.Popen([sys.executable,'-m','server.app'],env=env,
                                   stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            deadline = monotonic()+10
            while True:
                try:
                    with urlopen(f'http://127.0.0.1:{port}/api/health',timeout=.5) as response:
                        self.assertTrue(json.load(response)['ok'])
                    break
                except OSError:
                    if process.poll() is not None or monotonic() >= deadline:
                        self.fail('fresh server did not start')
                    sleep(.025)
            for kind,data in [('ecm',{}),('a1-map',{'n':'10403'}),('rh-defect',{})]:
                req = Request(f'http://127.0.0.1:{port}/api/{kind}',data=json.dumps(data).encode(),
                              headers={'Content-Type':'application/json'})
                with urlopen(req,timeout=3) as response:
                    self.assertTrue(json.load(response)['ok'])
        finally:
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=3)
