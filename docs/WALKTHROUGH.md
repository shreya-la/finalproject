# Walkthrough: how every part works

Read this with the code open. Each section names the file, what it does, and the questions an
examiner is likely to ask about it.

## 1. The problem

RSA and elliptic-curve cryptography are secure only because factoring and discrete logarithms are
hard for ordinary computers. Shor's algorithm solves both efficiently on a large quantum computer.
Data encrypted today can be recorded and decrypted later ("harvest now, decrypt later"), so systems
have to move to post-quantum cryptography (PQC) before such a computer exists. NIST standardised
the replacements in 2024: ML-KEM (FIPS 203) for key establishment, ML-DSA (FIPS 204) and SLH-DSA
(FIPS 205) for signatures.

A real system cannot switch everything at once. This project answers three questions:
what is vulnerable, what should replace it, and in what order should it be migrated.

## 2. Knowledge base: `qsmf/knowledge.py`

A table mapping each algorithm to a threat category and a vulnerability value from 0 to 1.

- **Shor** (1.0): RSA, ECDSA, ECDH, X25519, Ed25519, DH, DSA. Completely broken.
- **Grover** (0.1 to 0.3): AES-128/192. Grover's algorithm halves the effective key length, so
  AES-128 gives about 64-bit security. AES-256 stays safe.
- **Classical** (0.5 to 0.8): MD5, SHA-1, DES, 3DES, RC4. Already weak without a quantum computer.
- **Safe** (0): AES-256, SHA-256, SHA-3, ML-KEM, ML-DSA, SLH-DSA.

It also holds a weight per usage. Encryption and key exchange are weighted 1.0, signatures 0.8,
because recorded ciphertext can be decrypted later but a signature can only be forged once the
quantum computer exists.

## 3. Scanner: `qsmf/scanner.py`

Input: a folder. Output: a list of `Finding` records (file, line, algorithm, usage, key size).

1. **Python source.** Each file is parsed into an abstract syntax tree with Python's `ast` module.
   The visitor records imports (so it knows `h` means `hashlib` after `import hashlib as h`), then
   resolves every call to its full name and looks it up in `CALL_RULES`. Key sizes are read from
   the arguments, for example `key_size=2048` or the digits in `ec.SECP256R1()`.
2. **Certificates and key files.** PEM files are loaded and the public-key type and size are read.
3. **requirements.txt.** Crypto libraries with no PQC support, or too old to have it, are listed.

*Why AST and not text search?* Text search matches comments and strings and misses aliased
imports. The AST contains only real code. There is a test for exactly this
(`test_ignores_comments_and_strings`).

*What can it miss?* Crypto reached through libraries that are not in the rule table, and
algorithm names decided at run time.

The scanner also records which project files import which, used next. Test code (`tests/` folders,
`test_*.py`) is skipped because it is not part of the shipped system.

`qsmf/fetch.py` lets the dashboard take a GitHub link: it checks the link really is a github.com
repository, downloads the source archive over HTTPS, and extracts it to a temporary folder after
checking that no file in the archive would be written outside that folder. Nothing downloaded is run.

## 4. Risk scoring: `qsmf/risk.py`

Findings are grouped by file. Each file with crypto is a **component**, the unit of migration.

```
severity of a finding = vulnerability(algorithm) x usage weight
base    = 0.7 x worst severity + 0.3 x average severity
context = 0.5 + 0.25 x sensitivity + 0.25 x exposure     (each scaled to 0..1)
risk    = 100 x base x context
```

Sensitivity (how secret the data is) and exposure (how reachable the module is) are 1 to 3. They
are guessed from file names, read from an optional `qsmf.json`, and editable in the dashboard.

Dependencies come from the import graph: if `envelope.py` imports `keystore.py`, the keystore must
be migrated first or at the same time. Dependencies passing through a module with no crypto are
followed too (transitive closure), and redundant edges are removed (transitive reduction).

Effort is 1 day plus a fixed amount per vulnerable usage plus half a day per dependent module.
The readiness score of a project is 100 minus the average component risk.

*These are models, not measurements.* Say so if asked; the formulas are simple on purpose so they
can be defended and changed.

## 5. Recommender: `qsmf/recommender.py`

A rule engine.

| Found | Replace with | Standard |
|---|---|---|
| RSA encryption, ECDH, DH, X25519 | ML-KEM-768 (ML-KEM-1024 if sensitivity is high) | FIPS 203 |
| RSA/ECDSA/EdDSA/DSA signatures | ML-DSA-65 (ML-DSA-87 if sensitivity is high) | FIPS 204 |
| Certificates | ML-DSA-65, SLH-DSA for long-lived root CAs | FIPS 204/205 |
| MD5, SHA-1 | SHA-256 or SHA3-256 | FIPS 180-4/202 |
| AES-128, DES, 3DES, RC4 | AES-256-GCM | FIPS 197 |
| SSLv3, TLS 1.0/1.1 | TLS 1.3 with hybrid key exchange | RFC 8446 |

This is the "adaptive" part: the recommendation depends on each component's context, not only on
the algorithm found.

## 6. QUBO formulation: `qsmf/qubo.py`

A QUBO (quadratic unconstrained binary optimisation) problem asks for the 0/1 vector x that
minimises x^T Q x. It is the standard input form for quantum optimisers.

**Variables.** x[i,p] = 1 if component i is migrated in phase p. With n components and P phases
there are n x P variables, one qubit each.

**Energy.** Four terms are added together:

| Term | Formula | Meaning |
|---|---|---|
| Risk | (w/n) sum r_i (p/(P-1)) x[i,p] | Risky components cost more the later they are scheduled |
| One-hot | A sum_i (1 - sum_p x[i,p])^2 | Each component gets exactly one phase |
| Dependency | B sum over (i depends on j), p<q of x[i,p] x[j,q] | i must not come before j |
| Balance | C sum_p (sum_i e_i x[i,p] - 1/P)^2 | Equal effort in every phase |

The first and last are the objective. The middle two are constraints turned into penalties,
because a QUBO has no separate constraints. A = B = 2 is larger than anything the objective can
gain by breaking a rule; the tests confirm on their instances that the minimum-energy solution is valid.

*Why is the balance term allowed?* Squaring a sum of binary variables gives products of two
variables at most, so it is still quadratic. No extra "slack" qubits are needed.

## 7. Solvers: `qsmf/solvers.py`

- **Exact.** Tries all P^n assignments. Guaranteed optimal; used as the reference. Only feasible
  for small n.
- **Greedy.** Takes components in risk order, dependencies first, and fills phases to an equal
  share of effort. This is what a person would do by hand; it is the baseline to beat.
- **Simulated annealing.** Starts from a random plan, flips one bit at a time, always accepts
  improvements and accepts worse moves with probability exp(-delta/T) while the temperature T is
  lowered. Handles hundreds of variables.
- **QAOA** (Quantum Approximate Optimization Algorithm).
  1. The QUBO is rewritten with spins z = 1 - 2x (`to_ising`), giving a cost Hamiltonian.
  2. The circuit starts with a Hadamard on every qubit: an equal superposition of all plans.
  3. Each of p layers applies the cost operator (RZ and RZZ gates, angle gamma), which marks
     states by their energy, and the mixer (RX gates, angle beta), which moves probability
     between states.
  4. A classical optimiser (COBYLA) tunes the 2p angles to minimise the expected energy.
  5. The final state is measured 2048 times and the best measured plan is returned.

Two simulators give the same state: `qiskit` builds the gate circuit and runs it with Qiskit's
`Statevector`; `fast` does the same linear algebra directly in NumPy. A test checks they agree.

*Does QAOA beat the classical solvers?* No, not at these sizes and not on a simulator. The honest
finding is a comparison: how the approximation ratio and the probability of measuring the optimal
plan change with the number of qubits and layers. Simulating n qubits needs 2^n numbers, which is
why the limit is 20 qubits.

## 8. Sample application: `sample_app/`

A secure file transfer between two users, in two versions with the same structure.

| Module | Legacy | Migrated |
|---|---|---|
| keystore | RSA-2048, EC P-256 keys | ML-KEM-768, ML-DSA-65 keys |
| key_exchange | ECDH P-256 | ML-KEM-768 encapsulation |
| envelope | AES-128-GCM, key wrapped with RSA-OAEP | AES-256-GCM, key wrapped with ML-KEM-768 |
| signing | ECDSA P-256 | ML-DSA-65 |
| integrity | MD5, SHA-1 | SHA-256, SHA3-256 |
| transfer | no crypto, calls the above | identical file |

`transfer.py` is byte-for-byte the same in both versions. That is crypto-agility: the application
logic does not change when the algorithms underneath do.

*Why does ML-KEM replace both RSA encryption and ECDH?* ML-KEM is a key encapsulation mechanism:
the sender uses the receiver's public key to produce a random shared secret and a ciphertext, and
the receiver recovers the secret from the ciphertext. That one operation covers both jobs.

## 9. Benchmark: `qsmf/benchmark.py`

Measures key generation, encapsulate/sign, decapsulate/verify (median of several runs) and the
sizes of public keys, ciphertexts and signatures, then runs the sample app end to end in both
versions. Findings on the development machine: ML-KEM is faster than RSA key transport and key
generation is far faster than RSA; ML-DSA signing is comparable to RSA and slower than ECDSA; PQC keys,
ciphertexts and signatures are roughly 5 to 40 times larger; SLH-DSA signatures are the largest and slowest.

## 10. Dashboard and experiments

`dashboard/app.py` only displays; all logic is in `qsmf/`. `dashboard/ui.py` holds the colours, the
stylesheet and the HTML blocks (summary band, replacement list, phase lanes); every file name or code
line from a scanned project is escaped before it is shown. `dashboard/explain.py` holds the glossary and
the functions that turn each step's results into the "What this means" sentences; they read the real
numbers, so the text changes with the project. `experiments/run_experiments.py` calls
the same functions and writes the CSV tables and PNG figures used in the report and the paper, so
every number can be regenerated.

## 11. Tests: `tests/`

Run with `python -m pytest -q`. They check, among other things, that the scanner ignores comments,
that the exact solver matches a brute-force check of all bit strings, that the Ising form equals
the QUBO, that the Qiskit circuit equals the fast simulator, that all solvers agree on small cases,
that both sample apps deliver a file and reject a tampered one, and that the dashboard loads.
