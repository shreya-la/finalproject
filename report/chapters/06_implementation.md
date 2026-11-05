# CHAPTER 6: Implementation

## 6.1 Introduction

This chapter describes how the design of Chapter 5 was implemented. It introduces the technology used, the structure of the project, and then each module in turn, with the key parts of the code and the reasons for the main implementation choices. The complete source code is given in Appendix A. Code shown in this chapter is abridged for readability.

## 6.2 Technology Stack

TABLE: Table 6.1: Technologies used
| Technology | Version used | Purpose in the project |
|---|---|---|
| Python | 3.13 | Implementation language of every module |
| ast (standard library) | - | Parsing Python source into syntax trees |
| cryptography | 50.0 | RSA, ECC, AES, hashes, ML-KEM, ML-DSA, X.509 parsing |
| slh-dsa | 0.2 | SLH-DSA signatures for the benchmark |
| Qiskit | 2.5 | Construction and state-vector simulation of QAOA circuits |
| NumPy | 2.5 | QUBO matrix, energies, fast QAOA simulation |
| SciPy | 1.18 | COBYLA optimiser for the QAOA angles |
| NetworkX | 3.7 | Import graph, transitive closure and reduction |
| pandas | 3.0 | Tables in the dashboard and experiments |
| Streamlit | 1.65 | Web dashboard |
| Plotly | 7.1 | Interactive charts in the dashboard |
| Matplotlib | 3.11 | Figures for the report and the paper |
| pytest | 9.1 | Automated testing |

The numerical work relies on NumPy [40] and SciPy [41], the graph algorithms on NetworkX [42], and the quantum circuits on Qiskit [30].

**Why Python.** The system analyses Python code, and Python's own `ast` module is the most reliable parser for it. The post-quantum algorithms, the quantum SDK and the numerical libraries required are all available as Python packages with prebuilt binaries, so that installation needs no compiler.

**Why the `cryptography` library.** From version 48 it provides ML-KEM and ML-DSA through OpenSSL, in the same package and with the same style of interface as RSA and ECC. Using one library for both classical and post-quantum algorithms makes the before-and-after comparison fair, since both sides are implemented by the same underlying native code.

**Why Qiskit.** It is the most widely used open-source quantum SDK, it provides the parameterised circuits and the exact simulator that QAOA requires, and circuits written with it can later be sent to real hardware.

**Why Streamlit.** It allows an interactive web application to be written entirely in Python, which keeps the whole project in one language.

## 6.3 Project Structure

```
project/
  qsmf/                    the framework package
    knowledge.py           algorithm threat table and weights
    models.py              data records
    scanner.py             cryptographic inventory
    risk.py                components, risk, effort, dependencies
    recommender.py         replacement rules
    qubo.py                QUBO formulation
    solvers.py             exact, greedy, simulated annealing, QAOA
    pipeline.py            runs the stages in order
    benchmark.py           timing and size measurements
    fetch.py               GitHub download and safe extraction
  dashboard/
    app.py                 the guided web application
    ui.py                  stylesheet and HTML building blocks
    explain.py             glossary and plain-language explanations
  sample_app/
    legacy/                case study with RSA and ECC
    migrated/              case study with ML-KEM and ML-DSA
  experiments/
    run_experiments.py     regenerates every table and figure
    results/               CSV tables and PNG figures
  tests/                   automated tests
  paper/                   research paper (LaTeX)
  report/                  this report (sources and build script)
  requirements.txt         library versions
  setup.bat, run.bat       one-click installation and start on Windows
```

The framework package `qsmf` has no dependency on the dashboard, so it can be used from scripts, as the experiment script does.

## 6.4 Knowledge Base

The knowledge base is a dictionary that maps the name of an algorithm to its family, its threat category, a vulnerability value and a short explanation. All other modules look algorithms up here, so that the answer to "is this algorithm quantum-safe?" is given in exactly one place.

```
SHOR, GROVER, CLASSICAL, SAFE = "shor", "grover", "classical", "safe"

ALGORITHMS = {
    "RSA":        ("RSA", SHOR, 1.0, "Integer factorisation is solved efficiently by Shor's algorithm."),
    "ECDH":       ("ECC", SHOR, 1.0, "Elliptic-curve key exchange; broken by Shor's algorithm."),
    "MD5":        ("Hash", CLASSICAL, 0.7, "Collisions are practical today; must not be used."),
    "AES-128":    ("Symmetric", GROVER, 0.3, "Grover reduces 128-bit security to about 64 bits."),
    "AES-256":    ("Symmetric", SAFE, 0.0, "128-bit security even against Grover's algorithm."),
    "ML-KEM-768": ("PQC-KEM", SAFE, 0.0, "NIST FIPS 203 lattice-based key encapsulation."),
    ...
}
```

The module also holds the usage weights and effort weights of Table 5.3 and four small functions (`info`, `vulnerability`, `threat`, `is_vulnerable`) through which the table is read.

## 6.5 Data Models

The records exchanged between modules are Python dataclasses. A `Finding` holds the file, line, algorithm, usage, key size, the source line and the kind of source (code, certificate or dependency). Its `family`, `threat` and `vulnerable` properties are computed from the knowledge base and are not stored, so that a change to the knowledge base is reflected everywhere without rescanning. A `Component` holds a module name, its findings, the components it depends on, sensitivity, exposure, risk and effort. A `Recommendation` links a finding to its replacement, standard and reason. A `ScanResult` holds everything the scanner produces.

## 6.6 Scanner

### 6.6.1 Rule Table

The call rules are a dictionary keyed by fully qualified name. An excerpt:

```
ASYM = "cryptography.hazmat.primitives.asymmetric."

CALL_RULES = {
    ASYM + "rsa.generate_private_key":           ("RSA", "keygen"),
    ASYM + "ec.ECDH":                            ("ECDH", "key_exchange"),
    ASYM + "ec.ECDSA":                           ("ECDSA", "signature"),
    ASYM + "padding.OAEP":                       ("RSA-OAEP", "encryption"),
    ASYM + "mlkem.MLKEM768PrivateKey.generate":  ("ML-KEM-768", "key_exchange"),
    "hashlib.md5":                               ("MD5", "hash"),
    "Crypto.PublicKey.RSA.generate":             ("RSA", "keygen"),
    "Crypto.Cipher.DES3.new":                    ("3DES", "symmetric"),
    ...
}
```

The table contains 54 entries covering the `cryptography` library, PyCryptodome, `hashlib`, the `rsa` and `ecdsa` packages and Paramiko.

### 6.6.2 The Syntax-Tree Visitor

The scanner subclasses `ast.NodeVisitor`, which calls a method named after each kind of node as it walks the tree. Import statements populate an alias table:

```
def visit_Import(self, node):
    for a in node.names:
        if a.asname:
            self.aliases[a.asname] = a.name          # import hashlib as h
        else:
            top = a.name.split(".")[0]
            self.aliases[top] = top                  # import hashlib

def visit_ImportFrom(self, node):
    module = node.module or ""
    for a in node.names:                             # from hashlib import md5 as weak
        self.aliases[a.asname or a.name] = f"{module}.{a.name}" if module else a.name
```

A reference such as `h.md5` is turned into the list `["h", "md5"]`, its first element is replaced by the qualified name from the alias table, and the parts are joined:

```
def _qualified(self, node):
    parts = _dotted(node)                 # ['h', 'md5'] or None
    if not parts:
        return None
    head = self.aliases.get(parts[0])
    if head is None:
        return None
    return ".".join([head] + parts[1:])   # 'hashlib.md5'
```

Calls are then matched against the rule table:

```
def visit_Call(self, node):
    name = self._qualified(node.func)
    if name in CALL_RULES:
        algorithm, usage = CALL_RULES[name]
        key_size = self._key_size(node, name)
        if algorithm == "AES" and key_size in (128, 192, 256):
            algorithm = f"AES-{key_size}"
        self._add(node, algorithm, usage, key_size)
    elif name == "hashlib.new" and node.args:
        ...                               # hashlib.new("md5")
    elif name in ("jwt.encode", "jwt.decode"):
        self._jwt(node)                   # algorithm="RS256"
    self.generic_visit(node)
```

A name that was never imported resolves to nothing and is ignored. This is why a local variable that happens to be called `rsa` does not produce a finding.

### 6.6.3 Key Sizes

The key size is taken from the arguments of the call when it is written as a literal. For RSA it is the `key_size` keyword or the second positional argument. For elliptic curves the curve is passed as an object such as `ec.SECP256R1()`, and the size is taken from the digits in the class name. For `AESGCM.generate_key` it is the `bit_length` keyword, which lets the scanner distinguish AES-128 from AES-256.

### 6.6.4 Certificates, Keys and Dependencies

Files with the extensions `.pem`, `.crt`, `.cer`, `.key` and `.pub` are read. If the content is a certificate, it is parsed with the X.509 loader of the `cryptography` library and its public key is examined; if it is a private or public key, it is loaded directly. The type of the key object determines the algorithm (RSA, EC, DSA, Ed25519, ML-DSA and so on), and its size is read from the object. An encrypted or malformed key is recorded as skipped.

Each line of a `requirements.txt` file is matched against the dependency rules. A library with no post-quantum support is always reported. The `cryptography` library is reported only if a version older than 48 is pinned.

### 6.6.5 Import Resolution

For the dependency graph, each import statement is resolved to a file of the project. Relative imports (`from . import keystore`, `from .keystore import Identity`) are resolved against the package of the importing file; absolute imports are resolved against the project root. Imports of external libraries resolve to nothing and are dropped.

## 6.7 Risk Scorer

The risk formula of Section 5.7 is a few lines of code:

```
def finding_severity(finding):
    return knowledge.vulnerability(finding.algorithm) * knowledge.USAGE_WEIGHT.get(finding.usage, 0.5)

def component_risk(component):
    severities = [finding_severity(f) for f in component.findings]
    if not severities or max(severities) == 0:
        return 0.0
    base = 0.7 * max(severities) + 0.3 * (sum(severities) / len(severities))
    context = 0.5 + 0.25 * (component.sensitivity - 1) / 2 + 0.25 * (component.exposure - 1) / 2
    return round(100 * base * context, 1)
```

The function `build_components` groups the code findings by file, builds the import graph with NetworkX, and computes for each pair of components whether one is reachable from the other:

```
graph = nx.DiGraph()
graph.add_nodes_from(scan_result.imports)
for src, targets in scan_result.imports.items():
    graph.add_edges_from((src, t) for t in targets)

reach = nx.DiGraph()
reach.add_nodes_from(names)
for a in names:
    for b in nx.descendants(graph, a):       # everything a imports, directly or indirectly
        if b in by_file:
            reach.add_edge(a, b)
if nx.is_directed_acyclic_graph(reach):
    reach = nx.transitive_reduction(reach)   # keep only direct dependencies
```

Using `descendants` on the full import graph, and not only the edges between components, means that a dependency passing through a module without cryptography is not lost. Sensitivity and exposure are taken, in order of priority, from the values edited in the dashboard, from a `qsmf.json` file in the project, and from the name-based estimate.

## 6.8 Recommender

The recommender is a function that takes a finding and its component and returns a recommendation. Findings broken by Shor's algorithm are dispatched on their usage:

```
def _kem(component):
    if component.sensitivity >= 3:
        choice, why = "ML-KEM-1024", "high-sensitivity data, so the strongest parameter set (security category 5)"
    else:
        choice, why = "ML-KEM-768", "the general-purpose parameter set recommended by NIST (security category 3)"
    if component.exposure >= 3:
        why += "; on this internet-facing channel it can be combined with X25519 in hybrid mode during the transition"
    return choice, "FIPS 203", why
```

Hashes, symmetric ciphers and protocol versions are handled by fixed rules. Findings that are already quantum-safe return nothing. Certificates and key files, which do not belong to a Python module, are passed through the same rules with neutral context.

## 6.9 QUBO Builder

The function `build_qubo` constructs the upper-triangular matrix Q and the constant offset term by term, following the expansion of Section 5.9.5:

```
v = lambda i, p: i * P + p                  # index of variable x[i,p]

for i in range(n):                           # H_risk
    for p in range(P):
        add(v(i, p), v(i, p), w_risk / n * r[i] * p / max(P - 1, 1))

for i in range(n):                           # H_one = A (1 - sum_p x)^2
    offset += penalty
    for p in range(P):
        add(v(i, p), v(i, p), -penalty)
        for q in range(p + 1, P):
            add(v(i, p), v(i, q), 2 * penalty)

for i, j in deps:                            # H_dep: i depends on j
    for p in range(P):
        for q in range(p + 1, P):
            add(v(i, p), v(j, q), penalty)

for p in range(P):                           # H_bal = w_b (sum_i e_i x - 1/P)^2
    offset += w_balance / P**2
    for i in range(n):
        add(v(i, p), v(i, p), w_balance * (e[i] ** 2 - 2 * e[i] / P))
        for k in range(i + 1, n):
            add(v(i, p), v(k, p), 2 * w_balance * e[i] * e[k])
```

The penalty defaults to `max(2.0, w_risk + w_balance)`, which satisfies the bound of the proposition for any number of phases. The resulting `MigrationQubo` object provides `energy` (which accepts one bit vector or an array of many), `decode`, `encode`, `violations`, `is_feasible`, `objective` and `phase_loads`. Energies of many bit vectors are computed in one vectorised operation:

```
def energy(self, x):
    x = np.asarray(x, dtype=float)
    return np.einsum("...i,ij,...j->...", x, self.Q, x) + self.offset
```

A function `random_instance` generates synthetic problems for the scaling experiments. Dependencies are created only from higher-numbered to lower-numbered components, which guarantees that the dependency graph has no cycles.

## 6.10 Solvers

### 6.10.1 Exact Solver

The exact solver enumerates assignments with `itertools.product` in blocks of 20,000, converts each block into a matrix of bit vectors, and evaluates all their energies at once. It refuses problems with more than five million assignments by raising `TooLargeForSimulator`, which the pipeline turns into a notice for the user.

### 6.10.2 Greedy Solver

```
while len(done) < n:
    ready = [i for i in range(n) if i not in done and needs[i] <= done]
    i = max(ready, key=lambda k: model.risks[k])
    if load > 0 and load + model.efforts[i] > capacity and phase < P - 1:
        phase, load = phase + 1, 0.0
    assignment[i] = phase
    load += model.efforts[i]
    done.add(i)
```

### 6.10.3 Simulated Annealing

The annealer maintains a vector `field_` in which entry k is the sum of the couplings between bit k and all bits currently set. The change in energy from flipping bit k is then computed in constant time, and the vector is updated after each accepted flip:

```
S = model.Q + model.Q.T                 # symmetric couplings
temps = np.geomspace(t_start, t_end, sweeps)
for T in temps:
    for k in rng.permutation(N):
        delta = (1 - 2 * x[k]) * (diag[k] + field_[k])
        if delta <= 0 or rng.random() < np.exp(-delta / T):
            step = 1 - 2 * x[k]
            x[k] += step
            field_ += S[:, k] * step
            e += delta
            if e < best_e:
                best_e, best_x = e, x.copy()
```

The temperature falls geometrically from 2.0 to 0.02 over 400 sweeps, and the search is repeated from 8 random valid starting plans.

### 6.10.4 QAOA

**Conversion to Ising form.** The function `to_ising` applies the substitution x = (1 - z)/2 to every entry of Q, producing the linear coefficients h, the couplings J and a constant.

**Circuit construction.** The circuit is built with Qiskit using parameter vectors for the angles:

```
qc = QuantumCircuit(N)
qc.h(range(N))                               # equal superposition of all plans
for layer in range(p):
    for i in range(N):                       # cost layer
        for j in range(i + 1, N):
            if J[i, j]:
                qc.rzz(2 * gamma[layer] * J[i, j], i, j)
    for i in range(N):
        if h[i]:
            qc.rz(2 * gamma[layer] * h[i], i)
    qc.rx(2 * beta[layer], range(N))         # mixer layer
```

**Fast simulation.** Because the cost operator is diagonal, applying it to a state vector is a multiplication of each amplitude by a phase, and the mixer is an RX rotation on each qubit, which can be applied with array operations. The following function computes the same state as the circuit, up to an overall phase that does not affect probabilities:

```
def _fast_state(cost, N, gammas, betas):
    psi = np.full(2**N, 2 ** (-N / 2), dtype=complex)
    for g, b in zip(gammas, betas):
        psi *= np.exp(-1j * g * cost)            # cost layer
        c, s = np.cos(b), -1j * np.sin(b)
        psi = psi.reshape([2] * N)
        for axis in range(N):                    # RX(2b) on every qubit
            psi = c * psi + s * np.flip(psi, axis=axis)
        psi = psi.reshape(-1)
    return psi
```

A unit test confirms that the probabilities from this function and from Qiskit's `Statevector` agree to within 10^-10. The solver uses Qiskit's simulator for up to 12 qubits and the fast simulator above that.

**Optimisation and sampling.** The expected energy is the dot product of the probability vector with the vector of energies of all bit strings. It is minimised with SciPy's COBYLA from each starting point. The final probability distribution is sampled 2048 times with a seeded random generator, and the sample with the lowest energy is returned. The result records the approximation ratio, the probability of the optimum, the probability of a valid plan, the number of optimal bit strings and the number of circuit evaluations.

**Warm start.** The function `interpolate_angles` implements the interpolation strategy: given the best angles for p layers, it produces starting angles for p + 1 layers by linear interpolation between neighbouring layers.

## 6.11 Pipeline

The pipeline module offers three functions. `analyze(path, overrides)` runs the scanner, the risk scorer and the recommender and returns an `Analysis`. `plan(analysis, phases, use, w_risk, w_balance)` builds the QUBO and calls `run_solver` for each requested solver. `run_solver` runs one solver and stores its result; it catches the `TooLargeForSimulator` exception and records a notice, so that one solver exceeding its limit never prevents the others from running. `best_result` returns the lowest-energy valid plan.

## 6.12 Sample Application

The key difference between the two versions is visible in the envelope module. The legacy version generates a 128-bit file key and wraps it with RSA-OAEP:

```
_OAEP = padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA1()), algorithm=hashes.SHA1(), label=None)

def seal(recipient, data):
    file_key = AESGCM.generate_key(bit_length=128)
    nonce = os.urandom(12)
    return {
        "wrapped_key": recipient.encryption_key.encrypt(file_key, _OAEP),
        "nonce": nonce,
        "ciphertext": AESGCM(file_key).encrypt(nonce, data, None),
        "checksum": checksum(data),
    }
```

The migrated version generates a 256-bit file key, encapsulates a secret to the recipient's ML-KEM public key, derives a wrapping key from that secret with HKDF, and wraps the file key with AES-GCM:

```
def seal(recipient, data):
    file_key = AESGCM.generate_key(bit_length=256)
    shared, kem_ciphertext = recipient.encryption_key.encapsulate()
    wrapped = AESGCM(_wrapping_key(shared)).encrypt(_WRAP_NONCE, file_key, None)
    nonce = os.urandom(12)
    return {
        "wrapped_key": kem_ciphertext + wrapped,
        "nonce": nonce,
        "ciphertext": AESGCM(file_key).encrypt(nonce, data, None),
        "checksum": checksum(data),
    }
```

The dictionary returned has the same keys in both versions, which is why the `transfer` module that consumes it did not need to change. This illustrates a general point about migrating from RSA key transport to a KEM: RSA can encrypt a key of the sender's choosing, whereas a KEM produces a secret of its own, so one extra symmetric wrapping step is needed.

Key agreement changes in a similar way: the legacy version performs an ephemeral ECDH exchange and sends the ephemeral public key; the migrated version calls `encapsulate` on the recipient's key and sends the ciphertext. Signing changes only in the call: `sign(message, ec.ECDSA(hashes.SHA256()))` becomes `sign(message)`.

## 6.13 Benchmark Module

Each operation is executed a number of times and the median time is reported, which is robust against occasional delays caused by the operating system. Sizes are measured from the serialised objects. Three functions are provided: key-establishment benchmarks (RSA-OAEP at 2048 and 3072 bits, ECDH P-256, X25519, ML-KEM-768 and ML-KEM-1024), signature benchmarks (RSA-PSS, ECDSA, Ed25519, ML-DSA-44, 65 and 87, and SLH-DSA), and an application benchmark that imports both versions of the sample application and times identity creation, sending and receiving a file.

## 6.14 GitHub Fetch Module

The link entered by the user is validated with a regular expression that accepts only addresses of the form `github.com/owner/repository`, optionally with `/tree/branch` and a sub-folder, or the short form `owner/repository`. The source archive is requested from GitHub's archive address with a size limit. Before extraction every entry is checked:

```
def safe_extract(archive, destination):
    destination = Path(destination).resolve()
    members = archive.infolist()
    if len(members) > MAX_FILES:
        raise FetchError("The archive has more than 20000 files ...")
    for member in members:
        target = (destination / member.filename).resolve()
        if destination != target and destination not in target.parents:
            raise FetchError("The archive contains an unsafe file path and was not extracted.")
    archive.extractall(destination)
```

Errors that the user can act on (an invalid link, a repository that does not exist or is private, no network connection) are raised as `FetchError` with a message that says what to do, and the dashboard displays that message.

## 6.15 Dashboard

### 6.15.1 Navigation and State

Streamlit reruns the whole script on every interaction, so the position in the guided sequence and the user's choices are kept in session state. The step bar is a segmented control bound to a state key; the Back and Next buttons change that key in a callback, which runs before the script is rerun. The selected project, the edited sensitivity and exposure values and the plan settings are stored under their own keys so that they persist when the user moves between steps.

### 6.15.2 Caching

Scanning is cached with `st.cache_resource`, keyed by the project path and the edited context values, so that moving between steps does not rescan the project. The plan is rebuilt only when the project, the context values or the plan settings change.

### 6.15.3 Explanations

The module `explain.py` contains one function per step that reads the results and returns a list of sentences. For example, the risk explanation identifies the highest-risk component, finds its most severe finding, and states the algorithm, the usage and the context:

```
top = todo[0]
worst = max(top.findings, key=finding_severity)
why = f"it uses {worst.algorithm} for {USAGE_WORDS.get(worst.usage, worst.usage)}"
if top.exposure >= 3:
    why += " and is reachable from outside the system"
lines = [f"The most urgent module is `{top.name}` with a risk of {top.risk:.0f} out of 100: {why}."]
```

Because the text is computed from the data, it is correct for whichever project is analysed. The same functions are used to build the downloadable HTML report.

### 6.15.4 Visual Components

The module `ui.py` holds the stylesheet and functions that return HTML for the summary band with the crypto spectrum, the replacement summary, the phase lanes and the glossary. Every string that originates from an analysed project passes through an escaping function before it is inserted into HTML.

## 6.16 Experiment Script

The script `experiments/run_experiments.py` runs five experiments and writes their results as CSV tables and PNG figures: the case-study application (E1), QAOA on random instances (E2), the classical solvers at larger sizes (E3), the algorithm and application benchmarks (E4) and the open-source projects (E5). A command-line option selects a single experiment. All random choices are seeded by the instance number, so the experiments can be repeated exactly.

## 6.17 Deployment

For Windows two batch files are provided. `setup.bat` creates a private Python environment in the project folder and installs the libraries listed in `requirements.txt`; `run.bat` starts the dashboard and opens it in the browser. On Linux and macOS the same is done with two commands. The system can also be hosted on a free Streamlit hosting service directly from a source repository; setting the environment variable `QSMF_HOSTED` hides the local-folder option in that case.

## 6.18 Implementation Challenges

Several problems encountered during implementation, and their solutions, are worth recording.

- **Post-quantum libraries on Windows.** The commonly used `liboqs` library must be compiled from source, which frequently fails on Windows. The problem was avoided by using the post-quantum algorithms that are now part of the standard `cryptography` package.
- **Bit ordering.** Qiskit numbers qubits from the least significant bit. The vector of energies used by the fast simulator had to be indexed in the same way, so that bit k of a state index corresponds to variable k. A test that compares the two simulators guards against regressions.
- **QAOA not improving with depth.** With independent random starting angles, three layers were sometimes no better than two, because the optimiser stopped in a poor local optimum. Starting each depth from the interpolated optimum of the previous depth solved this.
- **Circular imports in real projects.** In some open-source projects the modules import each other in a cycle, for which no strict ordering exists. The dependency term was defined to allow co-migration in the same phase, and the greedy solver was given a repair pass.
- **Test code in the plan.** When real repositories were scanned, test files that exercise cryptography appeared as components. Test code is now excluded from scanning.
- **State lost between dashboard steps.** Streamlit discards the state of widgets that are not drawn. Choices made on one step are therefore copied into separate session-state entries.
- **Penalty weight.** The penalty was initially a fixed constant, which was safe only for the default objective weights. It is now computed from the weights according to the proposition.

## 6.19 Summary

This chapter described the implementation of each module: the table-driven scanner built on Python's syntax-tree parser, the risk scorer and its use of graph algorithms, the rule-based recommender, the QUBO builder, the four solvers including two equivalent QAOA simulators, the sample application in two versions, the benchmark and fetch modules, and the guided dashboard. The next chapter describes how the implementation was tested.
