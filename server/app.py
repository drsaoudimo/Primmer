"""Local research server. Deploy behind TLS/authentication for multi-user use."""
import json
import atexit
from collections import OrderedDict
from copy import deepcopy
import os
from pathlib import Path
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from server.workers import WorkerPool

ROOT = Path(__file__).resolve().parent.parent
POOL = WorkerPool(size=2,max_jobs=64)
atexit.register(POOL.close)
CACHE = OrderedDict()
CACHE_LOCK = threading.Lock()
CACHE_LIMIT = 256
MODEL_CACHE = {'time': 0, 'models': []}
SYSTEM = '''You are the bilingual (Arabic/French) research assistant for Primmer, Dr Mohamed Saoudi's number-theory lab. Reply in the user's selected language. Treat all conjectures and numerical heuristics as such. Never claim to prove RH, P=NP, or a guaranteed fast factorization of large balanced semiprimes. A1 is a fixed 19x6 integer matrix, not a factorization oracle. Available local algorithms are a bounded hybrid of Fermat, Pollard p-1, four stage-one Montgomery ECM curves on residuals >=96 bits, and Brent-GMP rho using an experimental A1-Gram parameter map, a bounded stage-one ECM comparison (no stage two), a small affine ECM demonstration, native primecount (pi <= 1e14, nth index <= 1e12), DPLL for small SAT, finite Li-criterion exploration, and approximate li/Riemann R via safeguarded Newton. The first eight Li coefficients now have FLINT/Arb finite interval enclosures; positivity of these EIGHT coefficients is not a proof of RH. The quartet no-cancellation criterion requires an independent low-zero certificate and an EXACT infinite equality. Neither is supplied. A symbolic residual of zero proves only the finite algebraic identity, not RH. Synthetic delta/gamma examples are not actual zeta zeros. No SIQS/GNFS engine is implemented. Never invent benchmark runs, citations, tool calls or exact prime ranks. Model output is advice only, not certified mathematics. Offer verifiable steps. Never request or reveal API keys. No execution tools are available to you.'''


def bounded(kind, data):
    started = time.monotonic()
    cacheable = kind in ('matrix','spectral','rh-study','primes','rh-criterion')
    key = (kind,json.dumps(data if kind == 'primes' else {},sort_keys=True))
    def delivery(result,hit=False,reused=False,mode='inline'):
        response = deepcopy(result)
        response['runtime'] = {'cache_hit':hit, 'wall_ms':round((time.monotonic()-started)*1000,3), 'worker_reused':reused, 'mode':'cache' if hit else mode}
        return response
    if cacheable:
        with CACHE_LOCK:
            if key in CACHE:
                CACHE.move_to_end(key)
                return delivery(CACHE[key],True)
    # These operations are tightly bounded (1024-bit inputs / one fixed curve).
    # They take microseconds and do not warrant a heavyweight Python spawn.
    if kind in ('verify','ecm','a1-map','rh-defect'):
        from server.engine import dispatch
        try:
            return delivery({'ok':True,'result':dispatch(kind,data)})
        except ValueError as error:
            return delivery({'ok':False,'error':str(error)})
    result,reused = POOL.run(kind,data,timeout=20)
    if cacheable and result['ok']:
        with CACHE_LOCK:
            CACHE[key] = result
            CACHE.move_to_end(key)
            while len(CACHE) > CACHE_LIMIT:
                CACHE.popitem(last=False)
    return delivery(result,reused=reused,mode='worker')


def router(path, body=None):
    headers = {'Content-Type': 'application/json', 'X-Title': 'Primmer Research Lab'}
    key = os.environ.get('OPENROUTER_API_KEY','')
    if key:
        headers['Authorization'] = f'Bearer {key}'
    req = Request('https://openrouter.ai/api/v1/'+path,
                  data=json.dumps(body).encode() if body else None, headers=headers)
    try:
        with urlopen(req, timeout=35) as response:
            return json.loads(response.read(2_000_000))
    except HTTPError as error:
        # Do not forward upstream bodies: they may include sensitive request context.
        raise ValueError('provider_rate_limit' if error.code == 429 else 'provider_error') from None
    except (URLError, TimeoutError, OSError):
        raise ValueError('provider_unreachable') from None


def models():
    if MODEL_CACHE['time'] + 300 < time.time():
        data = router('models')
        free = []
        for item in data.get('data',[]):
            pricing = item.get('pricing',{})
            if str(pricing.get('prompt')) in ('0','0.0') and str(pricing.get('completion')) in ('0','0.0'):
                free.append({'id':item['id'], 'name': item.get('name',item['id'])})
        MODEL_CACHE.update(time=time.time(), models=free)
    return MODEL_CACHE['models']


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT/'dist'), **kwargs)

    def log_message(self, fmt, *args):
        # No prompts, input bodies or authorization headers in logs.
        print('%s %s' % (self.command, self.path.split('?')[0]), flush=True)

    def end_headers(self):
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','same-origin')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self' data:; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'self'")
        super().end_headers()

    def respond(self, body, status=200):
        payload = json.dumps(body, default=str, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(payload)))
        self.end_headers()
        try:
            self.wfile.write(payload)
        except (BrokenPipeError,ConnectionResetError):
            pass  # The client may cancel; bounded workers still obey their budgets.

    def do_GET(self):
        if self.path == '/api/health':
            return self.respond({'ok': True, 'ai_configured': bool(os.environ.get('OPENROUTER_API_KEY'))})
        if self.path == '/api/models':
            try:
                return self.respond({'ok': True, 'models': models(),
                                     'configured': bool(os.environ.get('OPENROUTER_API_KEY'))})
            except ValueError as error:
                return self.respond({'ok':False,'error':str(error)},503)
        if self.path.startswith('/api/'):
            return self.respond({'ok':False,'error':'not_found'},404)
        return super().do_GET()

    def do_POST(self):
        # Same-origin API only; no permissive CORS. Reverse-proxied browser hosts work.
        origin = self.headers.get('Origin')
        if origin and origin.split('://')[-1] != self.headers.get('Host'):
            return self.respond({'ok':False,'error':'forbidden_origin'},403)
        try:
            length = int(self.headers.get('Content-Length','0'))
            if length <= 0 or length > 16_384:
                return self.respond({'ok':False,'error':'request_size'},413)
            data = json.loads(self.rfile.read(length))
            if not isinstance(data,dict):
                raise ValueError('invalid_request')
            kind = self.path.removeprefix('/api/')
            if kind == 'chat':
                if not os.environ.get('OPENROUTER_API_KEY'):
                    raise ValueError('ai_not_configured')
                prompt, model = data.get('prompt'), data.get('model')
                if not isinstance(prompt,str) or not 1 <= len(prompt.strip()) <= 4000:
                    raise ValueError('invalid_prompt')
                if model not in [m['id'] for m in models()]:
                    raise ValueError('invalid_model')
                response = router('chat/completions', {
                    'model':model, 'messages':[
                        {'role':'system','content':SYSTEM + (' Reply in French.' if data.get('lang') == 'fr' else ' أجب بالعربية.')},
                        {'role':'user','content':prompt}], 'max_tokens':1500, 'temperature':0.2,
                    'provider': {'allow_fallbacks': True, 'max_price': {'prompt': 0, 'completion': 0}}})
                text = response['choices'][0]['message']['content']
                return self.respond({'ok':True, 'result':{'text':text, 'certified':False}})
            if kind not in ('factor','primes','matrix','spectral','ecm','benchmark','sat','verify','rh-study','a1-map','rh-criterion','rh-defect','ecm-compare'):
                return self.respond({'ok':False,'error':'not_found'},404)
            result = bounded(kind,data)
            return self.respond(result,200 if result['ok'] else 422)
        except (ValueError, TypeError, KeyError, IndexError) as error:
            message = str(error) if isinstance(error,ValueError) else 'invalid_request'
            allowed = {'ai_not_configured','invalid_prompt','invalid_model','provider_unreachable','provider_error','provider_rate_limit'}
            return self.respond({'ok':False,'error':message if message in allowed else 'invalid_request'},400)


if __name__ == '__main__':
    # primecount/cysignals initializes signal handlers: import on the server's
    # main thread, never on the first inline HTTP handler thread. Spawned
    # calculation children run as __mp_main__, so they still strip the key first.
    from server import engine
    print('Primmer lab listening on 0.0.0.0:8000',flush=True)
    ThreadingHTTPServer(('0.0.0.0', int(os.environ.get('PORT','8000'))),Handler).serve_forever()
