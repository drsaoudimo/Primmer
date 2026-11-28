# Primmer · HGS–A1

**مختبر نظرية الأعداد — Laboratoire de théorie des nombres**
© 2026 الدكتور محمد سعودي · Dr Mohamed Saoudi · **+213657348908**

A bilingual Arabic/French research application with a responsive scientific interface,
locally bundled Arabic and mathematical fonts, exact integer arithmetic and explicit
scientific limits. No API key is embedded in the project.

## Run the web laboratory

Installation targets: **CPython 3.11–3.14**, **Node.js 22.12+**, npm.
The full application was tested on Linux x86_64 with Python 3.11; Python 3.14
has dependency-resolution checks, not a full runtime test here. Native
GMP/primecount/FLINT wheels must match your OS, architecture and Python ABI.
Python 3.15, PyPy and other configurations are not validated.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
npm ci
npm run build
npm start
```

Open **http://localhost:8000**. The server binds to `0.0.0.0`, serves only `dist/`,
and exposes a same-origin `/api/`. All core mathematical tools work without AI
or an external network connection after installation.

### Installation troubleshooting

`No matching distribution found for cysignals==1.12.5` can occur with Python 3.14:
that release declares `Python >=3.9,<3.14`. The requirements now select **1.12.5
on Python 3.11–3.13** and **1.13.1 on Python 3.14**; `primecountpy` needs cysignals,
so do not simply remove it or install with `--no-deps`.

After updating this branch, retry using the **same interpreter as your virtual
environment**:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Here `python` means the activated virtual environment's interpreter. On Windows,
activate with `.venv\Scripts\Activate.ps1` in PowerShell, or run
`.venv\Scripts\python.exe` explicitly (the Unix examples above use `.venv/bin/`).
The package.json start/test scripts use Unix paths; in Windows run the backend as
`python -m server.app`, and Python tests as `python -m unittest discover -s tests -v`.

If it still fails, collect `python --version`,
`python -c "import platform; print(platform.platform(), platform.machine())"`,
`python -m pip --version`, and the preceding pip error lines. An unsupported
architecture/ABI, outdated pip or a package mirror missing the release can produce
similar errors. Inspect your configured package index locally; redact credentials
from any diagnostics you share. As a known-tested alternative, create a **new**
Python 3.11 environment (do not reuse an environment made with another version).

For frontend development, run `npm start` and `npm run dev` in separate terminals.
Vite proxies `/api/` to the Python server; the browser never calls a separate
localhost backend. Production requires the build, not the Vite dev server.

### OpenRouter — optional, server only

**Revoke the key previously shared in chat.** It is exposed. Encrypting a key while
shipping its decryption key in an application would not protect it.

Inject a **new** `OPENROUTER_API_KEY` using your deployment secret manager, then
restart the server. For a private local session you can use an ignored `.env` file:

```bash
cp .env.example .env
# Edit .env locally. Do not commit or share it.
set -a
. ./.env
set +a
npm start
```

The app does not auto-load `.env`; the shell commands above export it. Never prefix
the key with `VITE_`, which would expose it to the browser. The frontend never
receives the key, and the server never returns upstream error bodies or logs request
bodies. The only localStorage entry is the language preference.

In the **research assistant** tab, use **Refresh models**. The server discovers
current models from `https://openrouter.ai/api/v1/models`, filters for **both input
and output token prices equal to zero**, and caches that list for five minutes.
Only a listed free model may be selected for `/chat/completions`; requests also
set zero maximum token prices. Free availability, capacity and quotas can change.
No specific model is hard-coded or claimed to be available.

**This development environment cannot reach openrouter.ai.** Discovery and real
model completions were not run here; provider behavior is covered with mocks.
Deployment must permit outbound HTTPS to OpenRouter. Core calculations do not
send data there. Only the question, selected model and a fixed system instruction
are sent when the user submits an AI request. AI results are displayed as untrusted,
non-certified plain text. Generated code is never executed. A separate exact
factor verifier can check candidate factors suggested by a model.

This is a **private research server**, not an authenticated multi-tenant service.
Before exposing it publicly, add TLS, authentication, rate limiting, request timeouts
and concurrency limits for AI requests at a production reverse proxy. A shared
server key would otherwise be usable by anyone able to access the application.

## What's implemented

| Workspace | Real implementation | Limits / status |
|---|---|---|
| Factorization | Trial factors + perfect powers + bounded Fermat + Pollard p−1 + stage-one ECM + Brent–GMP | 1024-bit inputs, 5 seconds or 350,000 work units; unresolved cofactor retained |
| Verification | Exact multiplication and proposed-factor division/GCD | No float conversion; decimal strings across JSON |
| Primality labels | SymPy `isprime` | Deterministic below 2⁶⁴, probable-prime BPSW above it; no large prime certificate |
| Prime counting π(x) | Native primecount combinatorial algorithms | Exact for x ≤ 10¹⁴, inclusive definition |
| n-th prime | Native primecount n-th prime search | n ≤ 10¹² |
| Large prime estimates | mpmath Riemann R, li, safeguarded Newton for inverse li | Up to 1024-bit inputs; 30 significant digits displayed, **not an exact count or n-th prime** |
| A₁ audit | SymPy integer/rational algebra, Smith normal form | Original 19×6 values preserved; Gram, characteristic polynomial, Sylvester minors and exact projection tests |
| Riemann–Gram | Numerical logarithmic derivative of ξ, mpmath `eigsy` | 40-decimal internal precision, 25 significant digits displayed; ordinate-sum identity conditional on RH |
| Zero exploration | First 10 critical-line zeros via mpmath | Numerical exploration, not an RH proof |
| Parameter benchmark | Same Brent–GMP kernel with A1-Gram or PRNG parameters, no hybrid prepasses | 6 deterministic samples, seed 2026, 24/32/40-bit generation range; equal polynomial-evaluation/time limits; not ECM/SIQS |
| Dynamic A₁ map | Centered residues, A₁ᵀr, Gz, SHAKE seed expansion | Inspectable, N-dependent, deterministic; no speedup or global novelty claim |
| Conditional RH criterion | Exact quartet identity + Sylvester positivity + trace bound | Independent low-zero certificate and exact infinite equality are both **not supplied** |
| Quartet simulation | Exact rational arithmetic for synthetic λ,γ,δ | Exact finite sign, not a discovered zeta zero or an RH proof |
| Li criterion | First 8 coefficients enclosed with FLINT/Arb, 256 bits | Positive outward intervals + exact rational endpoints; finite positivity is not RH |
| ECM comparison | Suyama curves, Montgomery X:Z ladder; A1-Gram vs seeded PRNG | Stage 1 only; equal B₁=1000, 4 curves, 80,000 work units and 2 seconds per schedule; may fail |
| ECM demonstration | Actual affine doubling on N = 731 | Educational worked example only, corrected inverse 354 and slope 30 |
| SAT experiment | DPLL, unit propagation, pure literals, verified witness | ≤16 variable indices, ≤64 clauses, ≤32 literals per clause; exponential, not P=NP |

Heavy computations run in reusable spawned worker processes, at most **two concurrently**, with
a **20-second per-request wall-clock cutoff** including startup. Idle workers are
reused (LIFO); each retires after 64 jobs. Timeout/crash workers are terminated
before reuse. The OpenRouter key is removed from the child environment before
loading the calculation engine. This is process isolation, not an OS sandbox. Factorization has a tighter
internal budget. Cancelling the browser wait does not stop a server worker; its
budget still applies. Small, bounded factor-verification, dynamic-map, defect and
fixed ECM requests avoid worker startup. Successful prime queries and fixed
matrix/spectral/research results use a thread-safe **256-entry LRU**. Factorization, ECM-comparison and benchmark requests are never cached. API `runtime.cache_hit` and `wall_ms`
distinguish delivery from the original computation time (shown for prime queries).

Rho work units count polynomial evaluations; Fermat trials, p−1 exponent bits,
ECM curve setups and ECM scalar bit lengths also consume the hybrid budget.
The hybrid tries four ECM stage-one curves only on residuals of at least 96 bits,
after Fermat/p−1 and before rho. These are **not equal-cost CPU operations**.
Reports separately expose polynomial evaluations, GCD calls, batch collision
replays, successful phases, and whether A1-Gram was actually used. Finding a factor
in Fermat or p−1 does not count as an A₁ success.
Reports can be exported as JSON; the factorization strategy and verification are
included. Timing is observed wall time, not a complexity estimate.

There is **no SIQS, GNFS, ECM stage two, LLL/BKZ, zeta-based factorization engine or
proof-producing AI** here. Balanced 300+ bit semiprimes may remain unresolved.
A large integer with a small factor may still be easy. An input-size limit is
not a claim of factorization capability.

## New worker, ECM and finite-certificate measurements

`docs/acceleration.json` records five repetitions (seed 2026):

```bash
# Requires the local server running on port 8000 for the HTTP section.
.venv/bin/python -m benchmarks.acceleration > docs/acceleration.json
```

- Disposable-style cold worker (retire every job): **332.808 ms** median;
  persistent warm worker: **0.257 ms**, on the *tiny* factorization 10403.
  This isolates spawn/import/IPC overhead, not a universal algorithm speedup.
- Uncached finite Arb Li enclosures: **2.659 ms** median.
- Local HTTP: uncached factorization 10403 **0.976 ms**, cached Li **0.813 ms**.
  These include localhost HTTP/serialization, not browser rendering or WAN latency.
- Stage-one ECM split **4/6** generated inputs with A1 and **3/6** with PRNG.
  PRNG was faster on several cases; both failed the 90- and 330-bit cases.
  This tiny sample establishes **neither A1 superiority nor novelty**. Generating
  factors, limits, counters, alternating measurement order and all timings are
  recorded. An ECM split does not itself certify the primality of either factor.

The earlier in-process measurements below are retained as a separate experiment;
no evidence supports claiming that *every* service is maximally optimized.

## Measured performance

`docs/performance.json` records a seeded, reproducible **in-process** experiment:

```bash
.venv/bin/python -m benchmarks.measure > docs/performance.json
```

In the recorded environment, the median paired Floyd/Python to Brent/GMP ratio
across eight completed 36–64-bit generated cases was **1.789×** (five repetitions
per method). Both use the same A1-Gram map; this measures the implementation/kernel
change, **not a demonstrated benefit of A₁**. This is not a guarantee of a win on other inputs.
The separate PRNG timings are also preserved without a superiority claim.

For π(10⁷), a Python sieve reference took 92.488 ms median versus 0.017303 ms for
the native query. For inverse li at rank 2³⁰⁰, 220 bisections took 10.364 ms versus
0.437344 ms for five safeguarded Newton iterations. Those are kernel timings,
**excluding HTTP, process startup and cache**, and are not end-to-end UI promises.
The SAT example is deliberately propagation-friendly; it does not characterize
arbitrary CNF performance. Raw repetitions, environment and limits are in the JSON.

## Mathematical integrity

Read [the mathematical audit](docs/MATHEMATICS.md) for the corrections to the
provided source text, including the incompatible orthogonal/unimodular completion,
the unproved successive minima, RH assumptions and probabilistic claims.

The application does **not** prove or disprove RH, solve P versus NP, or claim an
A₁ speedup. Small experiments are not statistical evidence of equivalence or
superiority. A fixed transform is not an oracle for arbitrary factors.

## Tests

```bash
npm test                # Python arithmetic, limits, matrix audit, provider mocks
npm run test:e2e        # Playwright UI, Arabic/French, mobile, all workspaces
npm audit              # Dependency advisories
```

Linux browser tests use the Chromium binary distributed through the npm package
`@sparticuz/chromium`, unpacking its runtime libraries into ignored `.cache/`.
On other operating systems, install a normal Playwright Chromium browser first.
The test runner starts a server if port 8000 is not already serving the lab.

## Repository layout

```text
web/                    Arabic/French interface, KaTeX, local fonts, SVG diagrams
server/app.py           Static server, isolated calculation workers, OpenRouter proxy
server/engine.py         Original A1 and bounded arithmetic engines
server/algorithms.py     Brent/GMP, reference Floyd, prepasses, A1-Gram map
server/research.py       Conditional identities and exact synthetic defects
benchmarks/measure.py    Reproducible in-process performance experiment
tests/                  Unit and browser integration tests
docs/MATHEMATICS.md      Scientific audit and explicit non-claims
app/                    Existing native Android project (see below)
```

### Existing Android project

The native Compose app remains in `app/`; it is **not** the full bilingual web
laboratory and does not contain the OpenRouter integration. Its old, unjustified
"spectral factor estimate" has been removed, and its Pollard rho now has a
5-second/350,000-step budget, exact product verification and conservative probable
primality labels. Open the repository in Android Studio to build it.

The sandbox has no Android SDK/Gradle wrapper, so **no new APK was built or tested**.
The pre-existing `.build-outputs/app-debug.apk` is an old artifact, not this release.
