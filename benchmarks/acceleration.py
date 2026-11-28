"""Run: .venv/bin/python -m benchmarks.acceleration > docs/acceleration.json

IPC timings include spawn/import for cold workers; warm results use persistent
workers but NOT the HTTP cache. HTTP samples include localhost round trips,
server dispatch and response serialization, not browser rendering or WAN.
ECM order alternates; all generated inputs/limits/results are recorded. This
small corpus cannot establish A1 superiority or general factoring capability.
"""
from datetime import datetime, timezone
from importlib.metadata import version
import json
import platform
from random import Random
from statistics import median
from time import perf_counter
from urllib.request import Request, urlopen

import sympy as sp

from server.certificates import certified_li
from server.engine import ecm_search
from server.workers import WorkerPool


def samples(call, repetitions=5):
    times = []
    result = None
    for _ in range(repetitions):
        start = perf_counter()
        result = call()
        times.append(round((perf_counter()-start)*1000,6))
    return {'median_ms':median(times),'samples_ms':times},result


def http(kind,data):
    request = Request('http://127.0.0.1:8000/api/'+kind,
                      data=json.dumps(data).encode(),headers={'Content-Type':'application/json'})
    with urlopen(request,timeout=25) as response:
        result = json.load(response)
    assert result['ok'],result
    return result


def main():
    cold = WorkerPool(size=1,max_jobs=1)
    warm = WorkerPool(size=1,max_jobs=64)
    try:
        cold_t,cold_r = samples(lambda:cold.run('factor',{'n':'10403'}))
        warm.run('factor',{'n':'10403'})
        warm_t,warm_r = samples(lambda:warm.run('factor',{'n':'10403'}))
        assert cold_r[0]['result']['verified'] and warm_r[0]['result']['verified']
    finally:
        cold.close()
        warm.close()
    cert_t,cert = samples(certified_li)
    assert cert['all_tested_positive'] and not cert['proof_of_rh']
    rng = Random(2026)
    inputs = []
    for small_bits,large_bits in [(20,20),(24,40),(30,60),(20,127),(24,200),(30,300)]:
        p = int(sp.nextprime(rng.randrange(2**(small_bits-1),2**small_bits)))
        q = int(sp.nextprime(rng.randrange(2**(large_bits-1),2**large_bits)))
        inputs.append((p*q,p,q))
    rows = []
    for n,p,q in inputs:
        timings,results = {True:[],False:[]},{}
        for repeat in range(5):
            for guided in ([True,False] if repeat%2 == 0 else [False,True]):
                start = perf_counter()
                result = ecm_search(str(n),guided=guided)
                timings[guided].append(round((perf_counter()-start)*1000,6))
                if result['found']:
                    assert 1 < int(result['factor']) < n and int(result['factor'])*int(result['cofactor']) == n
                results[guided] = result
        rows.append({'n':str(n),'bits':n.bit_length(),'generating_factors':[str(p),str(q)],
                     **{label:{'median_ms':median(timings[g]),'samples_ms':timings[g],
                               'result':results[g]} for g,label in [(True,'a1'),(False,'prng')]}})
    http_factor_t,http_factor_r = samples(lambda:http('factor',{'n':'10403'}))
    http('rh-study',{})
    http_li_t,http_li_r = samples(lambda:http('rh-study',{}))
    print(json.dumps({'recorded_utc':datetime.now(timezone.utc).isoformat(),
                      'environment':{'python':platform.python_version(),'platform':platform.platform(),
                                     **{p:version(p) for p in ['sympy','gmpy2','python-flint']}},
                      'seed':2026,'repetitions':5,
                      'worker_ipc':{'input':'10403','cold_retire_every_job':cold_t,'warm_reuse':warm_t,
                                    'cold_over_warm_ratio':round(cold_t['median_ms']/warm_t['median_ms'],3),
                                    'scope':'Spawn/import + dispatch + IPC; no HTTP and no response cache.'},
                      'li_uncached_arb':cert_t,
                      'ecm':{'B1':1000,'curves':4,'max_work_units':80000,'max_seconds':2,
                             'rows':rows,'scope':'In-process, no HTTP/IPC; alternating schedule order; early exit on split.',
                             'a1_found':sum(row['a1']['result']['found'] for row in rows),
                             'prng_found':sum(row['prng']['result']['found'] for row in rows),
                             'a1_speedup_proven':False},
                      'http':{'factor_uncached':http_factor_t,'li_cached':http_li_t,
                              'last_factor_runtime':http_factor_r['runtime'],
                              'last_li_runtime':http_li_r['runtime'],
                              'scope':'Localhost HTTP, live server; not browser render or WAN latency.'},
                      'rh_proven':False},indent=2))


if __name__ == '__main__':
    main()
