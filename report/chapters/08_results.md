# CHAPTER 8: Results and Discussion

## 8.1 Introduction

This chapter presents the results obtained from the system. Five experiments were carried out: the case-study application (E1), QAOA on synthetic instances (E2), the classical solvers at larger sizes (E3), the performance of classical and post-quantum algorithms (E4) and the analysis of open-source projects (E5). Each section states what was done, gives the results, and discusses what they mean. The chapter ends with a discussion of the findings as a whole and of the limitations of the work.

## 8.2 Experimental Setup

TABLE: Table 8.1: Experimental environment
| Item | Value |
|---|---|
| Processor | AMD Ryzen 5 5500U (6 cores, 12 threads) |
| Memory available to the environment | 4.8 GB |
| Operating system | Linux (Windows Subsystem for Linux 2) |
| Python | 3.13 |
| cryptography library | 50.0 with OpenSSL 4.0 |
| Qiskit | 2.5 |
| Quantum execution | Noise-free state-vector simulation |
| QAOA measurements per run | 2,048 |
| Default plan settings | 3 phases, w_r = w_b = 1, penalty A = 2 |

All tables and figures in this chapter were produced by the script `experiments/run_experiments.py` and can be regenerated with it. Random instances are seeded, so the results are repeatable; timings vary slightly from run to run.

## 8.3 Experiment E1: Case-Study Application

### 8.3.1 Cryptographic Inventory

The legacy version of the secure file-transfer application consists of ten files. The scanner reported 14 quantum-vulnerable usages, 13 in five Python modules and one RSA-2048 certificate, together with three library dependencies to review. Figure 8.1 shows the scan step of the dashboard for this application. Of the 14 usages, ten are public-key algorithms broken by Shor's algorithm (RSA, RSA-OAEP, ECC key generation, ECDH and ECDSA), three are classically weak hashes (MD5 and SHA-1) and one is a symmetric key weakened by Grover's algorithm (AES-128).

![Figure 8.1: Scan step for the legacy case-study application](ui_scan.png){width=5.6}

### 8.3.2 Risk Assessment

Table 8.2 gives the risk and effort of each component, and Figure 8.2 shows the risk scores. The key-exchange module has the highest risk (86.6): it performs elliptic-curve key agreement, which is exposed to harvest-now-decrypt-later attacks, and it is the module that faces the network. The integrity module has the lowest (20.5): it uses only hash functions, which are weak but are not broken by a quantum computer. The readiness score of the application, 100 minus the mean of the five risks, is 42.5.

{{CSV:e1_components.csv|Table 8.2: Components of the legacy case-study application}}

![Figure 8.2: Risk score of each component of the case-study application](risk_bars.png){width=4.8}

### 8.3.3 Recommendations

The recommender produced 13 replacements for the code findings and one for the certificate. RSA-OAEP key transport and ECDH key agreement are both mapped to ML-KEM-768, ECDSA to ML-DSA-65, the hashes to SHA-256 or SHA3-256, and AES-128 to AES-256-GCM. Because every component in this application has sensitivity 2 or lower, the general-purpose parameter sets were chosen. Figure 8.3 shows the replacement summary as displayed.

![Figure 8.3: Replacement step for the case-study application](ui_replace.png){width=5.6}

### 8.3.4 Migration Plan

With five components and three phases the QUBO has 15 variables. Table 8.3 gives the optimal plan and Figure 8.4 shows it in the dashboard.

{{CSV:e1_plan.csv|Table 8.3: Optimal three-phase plan for the case-study application}}

![Figure 8.4: Plan step for the case-study application](ui_plan.png){width=5.6}

The plan can be read as follows. Phase 1 migrates the key store and the key-exchange module. The key store has to go first because three other modules depend on it, and the key-exchange module is the riskiest component and depends only on the key store. Together they account for 50% of the total risk. Phase 2 migrates the envelope module, which wraps file keys, together with the integrity module on which it depends. Phase 3 migrates the signing module. All four dependency rules are satisfied.

### 8.3.5 Solver Comparison on the Case Study

{{CSV:e1_solvers.csv|Table 8.4: Solvers on the case-study application (plan given as the phase of each component in alphabetical order)}}

Exact enumeration, simulated annealing and QAOA return the same plan, with energy 0.297. The greedy heuristic returns a valid but worse plan with energy 0.466, which is 57% higher. The reason is instructive. The greedy rule places the key store in phase 1, as it must, and then finds that adding the key-exchange module would exceed an equal share of the effort, so it starts phase 2. The riskiest module is thereby delayed by one phase, and three modules are left for phase 3. The optimiser instead accepts a heavier first phase in exchange for removing the largest risk early. Figure 8.5 compares the workload per phase of the plans.

![Figure 8.5: Effort per phase in the plans of the classical solvers](plan_loads.png){width=5.2}

QAOA required about 15 to 25 seconds on the simulator for this 15-qubit instance, against 0.2 seconds for simulated annealing and a millisecond for exact enumeration.

## 8.4 Experiment E2: QAOA on Synthetic Instances

### 8.4.1 Method

Random instances were generated with 2 to 6 components and 3 phases, giving 6, 9, 12, 15 and 18 qubits, with ten instances per size. Risks were drawn uniformly between 20 and 100, efforts between 1 and 8 person-days, and each possible dependency was included with probability 0.3, in a way that guarantees no cycles. For each instance QAOA was run with one, two and three layers, 150 runs in all. At one layer the optimiser started from a linear ramp and two random points; at each further layer it started from the interpolated optimum of the previous layer and from a linear ramp. The exact optimum of every instance was computed for reference.

### 8.4.2 Results

{{CSV:e2_qaoa_summary.csv|Table 8.5: QAOA on random instances (mean of 10 instances per size)|cols=Qubits,Layers p,Approximation ratio,P(valid),P(optimal),Amplification,QAOA success (2048 shots),Uniform success (2048 shots),Found optimum,Time (s)|rename=Qubits,p,Approx. ratio,P(valid),P(optimal),Amplification,QAOA success,Uniform success,Found optimum,Time (s)|round=4|size=8.5}}

In Table 8.5, P(valid) and P(optimal) are the probabilities that a single measurement gives a valid plan and an optimal plan. Amplification is P(optimal) divided by the probability of an optimal string under uniform random sampling. "QAOA success" and "Uniform success" are the probabilities that at least one of 2,048 measurements is optimal, computed from the single-shot probabilities. "Found optimum" is the fraction of the ten runs in which the best of the 2,048 simulated measurements was in fact optimal.

![Figure 8.6: Probability of measuring the optimal plan in one shot](e2_p_optimal.png){width=4.6}

![Figure 8.7: Approximation ratio of QAOA by problem size and depth](e2_approximation_ratio.png){width=4.6}

![Figure 8.8: Probability that a single measurement is a valid plan](e2_p_valid.png){width=4.6}

![Figure 8.9: Simulation time of QAOA](e2_time.png){width=4.6}

### 8.4.3 Discussion

**QAOA concentrates probability on good plans.** At 18 qubits there are 262,144 bit strings, of which a single one is typically optimal. With three layers, a single measurement returns the optimum with probability 0.25%, which is 644 times the uniform rate. In the same setting 37% of measurements are valid plans, although valid plans make up less than 0.3% of all bit strings. The algorithm is therefore doing what it is designed to do.

**The single-shot probability still falls with size.** Figure 8.6 shows that P(optimal) decreases roughly exponentially as qubits are added, from about 12% at 6 qubits to 0.25% at 18 qubits with three layers. The amplification grows with size, but not fast enough to offset the growth of the search space.

**Post-selection is what yields correct plans.** Because many measurements are taken and the best is kept, the optimum was found in every one of the 50 runs with three layers, and in 141 of the 150 runs overall. The nine failures all occurred at 18 qubits, eight of them with a single layer. Uniform random sampling with the same number of measurements would be expected to find the optimum in only 0.8% of attempts at that size. The answer is thus obtained from the measurement statistics, and not from the expected energy.

**Depth helps, and helps more as the problem grows.** With interpolated starting angles the approximation ratio rises from about 0.92 with one layer to about 0.97 with three layers at every size (Figure 8.7). At 6 qubits the third layer adds almost nothing, while at 18 qubits it roughly doubles the probability of the optimum compared with two layers and raises it twelve-fold compared with one.

**QAOA is not competitive with classical solvers here.** Simulation time grows exponentially (Figure 8.9), reaching about 104 seconds per run at 18 qubits and three layers, whereas simulated annealing solves the same instances in a fraction of a second. On real quantum hardware the circuits would run quickly, but noise would reduce the probabilities reported here. The honest conclusion is that at sizes that can be simulated QAOA reproduces the optimal plans but offers no advantage.

## 8.5 Experiment E3: Classical Solvers at Scale

### 8.5.1 Method

Random instances with 5, 10, 20, 30 and 40 components (15 to 120 variables) were generated, ten per size. Simulated annealing and the greedy heuristic were run on all of them, and exact enumeration on those with up to 10 components.

### 8.5.2 Results

{{CSV:e3_classical_summary.csv|Table 8.6: Classical solvers on random instances (mean of 10 instances per size)|cols=Components,Variables,Exact energy,SA energy,Greedy energy,SA optimal,SA time (s),Greedy excess over SA (%)|rename=Components,Variables,Exact energy,SA energy,Greedy energy,SA optimal (fraction),SA time (s),Greedy excess (%)|round=3}}

![Figure 8.10: Plan energy of the classical solvers against the number of components](e3_classical_energy.png){width=4.8}

### 8.5.3 Discussion

Simulated annealing found the exact optimum on all ten instances with 5 components. With 10 components it found the optimum on four of ten instances and was on average 2.2% above it on the others, which indicates that it is a good but not perfect heuristic at the settings used. All plans produced by simulated annealing and by the greedy heuristic were valid at every size.

The greedy plans were consistently worse: 94% higher energy at 5 components, 71% at 10, and between 17% and 24% for 20 to 40 components. The gap narrows as the number of components grows because with many small components an equal-share fill becomes naturally close to balanced, but it does not close. Simulated annealing took 1.55 seconds at 120 variables, so optimisation costs essentially nothing compared with the benefit.

This experiment answers the practical question of which solver the framework should use. Exact enumeration is used when it is feasible, and simulated annealing otherwise. The system selects the lowest-energy valid plan among the solvers that ran, which implements this policy automatically.

## 8.6 Experiment E4: Performance Before and After Migration

### 8.6.1 Algorithm-Level Measurements

Table 8.7 gives the median time of each operation over 30 repetitions and the sizes of the objects exchanged.

{{CSV:e4_algorithms.csv|Table 8.7: Classical and post-quantum algorithms (times in milliseconds, sizes in bytes)|cols=Algorithm,Quantum-safe,Keygen (ms),Encapsulate / Sign (ms),Decapsulate / Verify (ms),Public key (bytes),Ciphertext / Signature (bytes)|rename=Algorithm,Quantum-safe,Keygen,Encaps / Sign,Decaps / Verify,Public key,Ciphertext / Signature|round=3|size=9}}

![Figure 8.11: Key-establishment algorithms: time and size](e4_kem.png){width=5.7}

![Figure 8.12: Signature algorithms: time and size](e4_signature.png){width=5.7}

**Key establishment.** ML-KEM-768 generates a key pair in 0.20 ms, encapsulates in 0.04 ms and decapsulates in 0.09 ms. It is therefore faster than ECDH in every operation except key generation, and its key generation is about 345 times faster than that of RSA-2048, which took 68 ms. The price is size: an ML-KEM-768 public key and ciphertext together occupy 2,272 bytes, against 130 bytes for an ECDH P-256 exchange and 550 bytes for RSA-2048.

**Signatures.** ML-DSA-65 signs in 1.56 ms and verifies in 0.43 ms. Signing is comparable to RSA-2048 (1.47 ms) and about 25 times slower than ECDSA P-256 (0.06 ms); verification is slower than RSA and of the same order as ECDSA. An ML-DSA-65 signature is 3,309 bytes, compared with 71 bytes for ECDSA and 256 bytes for RSA-2048. SLH-DSA at its fastest setting produces signatures of 17,088 bytes and took 258 ms to sign with the implementation used, which is why the recommender restricts it to long-lived certificates.

Two remarks on the measurements are necessary. RSA key generation time varies widely from run to run because it depends on a random search for primes, which explains the difference between the two RSA-2048 rows. The SLH-DSA figures come from a different library from the others and should be taken as indicative only.

### 8.6.2 Application-Level Measurements

{{CSV:e4_application.csv|Table 8.8: Case-study application before and after migration (256 KB file)|round=2}}

For the transfer of a 256 KB file in the case-study application:

- Creating an identity (three key pairs) fell from 81 ms to 1.2 ms, because RSA key generation is eliminated.
- Sending rose from 1.6 ms to 4.9 ms. The sender performs two encapsulations and one ML-DSA signature in place of one RSA encryption, one ECDH exchange and one ECDSA signature.
- Receiving rose from 2.8 ms to 3.4 ms.
- The cryptographic data carried with each transfer rose from 433 bytes to 5,573 bytes, an increase of 5.1 KB, made up mainly of the ML-DSA signature (3,309 bytes) and two ML-KEM ciphertexts (2,176 bytes).
- The public keys that a user must publish grew from 476 bytes to 4,320 bytes.

In absolute terms the time differences are a few milliseconds and would not be noticed by a user. The size increase is the real cost. For a file transfer of hundreds of kilobytes it is negligible, but for protocols that exchange many small messages, or that must fit a handshake into a single network packet, it is significant. This is consistent with the protocol-level studies surveyed in Chapter 2.

### 8.6.3 Security Before and After

Scanning the migrated version of the application gives a readiness score of 100, with no vulnerable usage, against 42.5 and 14 vulnerable usages before. Figure 8.13 shows the comparison as presented by the dashboard: the crypto spectrum changes from mostly red to entirely teal.

![Figure 8.13: Before-and-after step of the dashboard](ui_after.png){width=5.6}

## 8.7 Experiment E5: Open-Source Projects

### 8.7.1 Method

Five public Python projects that implement or use cryptography were downloaded through the GitHub option of the system at their default branch in October 2026 and analysed with the default settings.

### 8.7.2 Results

{{CSV:e5_repositories.csv|Table 8.9: Analysis of open-source projects (three phases)|cols=Repository,Files,Vulnerable,Modules,Readiness,QUBO variables,Exact energy,Simulated annealing energy,Greedy energy|rename=Repository,Files,Vulnerable usages,Modules,Readiness,Variables,Exact,SA,Greedy|round=3|size=9}}

### 8.7.3 Discussion

All five projects contain quantum-vulnerable cryptography in their non-test code, and their readiness scores lie between 28 and 41. This is expected, since these are libraries whose purpose is to provide RSA, elliptic-curve and JWT functionality; the result confirms that the scanner finds such usage in code it was not written for.

For PyCryptodome, with five affected modules, the optimised plan has an energy of 0.280 against 0.695 for the greedy plan, a reduction of 60%. For Paramiko the reduction is 42%. For the three projects with one or two affected modules there is essentially only one sensible plan and all solvers agree.

Paramiko is an instructive case. Seven of its eight affected modules are reachable from one another through the package's import structure, so the model treats them as mutually dependent and the optimal plan migrates all eight in a single phase. The greedy heuristic splits them and pays a larger imbalance penalty. This shows that the formulation handles circular dependencies correctly. It also exposes a limitation: reachability through imports is a coarse measure of dependency, and when a package's initialisation file imports every module, almost everything appears to depend on everything else. A finer analysis, based on which names are actually used, would give more useful plans for such projects.

Paramiko's plan requires 24 variables with three phases, more than the 20 qubits the simulator handles. The system reported this and used the classical solvers, as designed. Figure 8.14 shows the plan computed for PyCryptodome, which was supplied to the system as a GitHub link.

![Figure 8.14: Optimal three-phase plan computed for the PyCryptodome project](plan_pycryptodome.png){width=5.6}

## 8.8 Overall Discussion

### 8.8.1 Achievement of Objectives

TABLE: Table 8.10: Objectives and their outcome
| Objective | Outcome |
|---|---|
| 1. Static scanner producing a cryptographic inventory | Achieved. Syntax-tree scanner with 54 call rules, certificate and dependency scanning; 10 automated tests; verified on five open-source projects |
| 2. Risk model and dependency derivation | Achieved. Documented formula; dependencies from the import graph with transitive closure and reduction |
| 3. Rule-based recommender mapped to FIPS 203/204/205 | Achieved. Context-adapted parameter sets with stated reasons |
| 4. QUBO formulation with a validity condition | Achieved. Slack-free formulation; penalty bound proved and verified exhaustively |
| 5. Comparison of four solvers | Achieved. 150 QAOA runs up to 18 qubits; classical solvers up to 120 variables |
| 6. Sample application and before/after measurement | Achieved. Two versions with identical application logic; security and performance measured |
| 7. Easy-to-use dashboard with explanations and report | Achieved. Guided sequence, generated explanations, glossary, HTML report |

### 8.8.2 What the Results Show

Three conclusions can be drawn from the experiments taken together.

First, **optimising the migration order is worthwhile.** In every experiment in which there was a real choice to be made, the optimised plan was substantially better than the plan obtained by sorting components by risk and filling phases in order: 57% better on the case study, 60% and 42% on the two larger open-source projects, and between 17% and 94% on random instances. The improvement comes from considering dependencies and workload jointly.

Second, **the quantum algorithm works but is not yet useful.** QAOA finds the optimal plans on instances of up to 18 qubits when the best of 2,048 measurements is kept, and it amplifies the probability of the optimum by a factor that grows with the problem size. It is, however, slower than simulated annealing by two orders of magnitude on a simulator, and the instances it can handle are small enough to be solved exactly in milliseconds. The formulation is ready for quantum hardware, in that it uses the minimum number of qubits and small coefficients, but the hardware and the algorithm are not yet ready to offer an advantage.

Third, **migration to post-quantum cryptography is practical for applications of this kind.** The case-study application was migrated by changing five modules and leaving its application logic untouched. Speed was not an obstacle; the cost was about 5 KB of additional data per transfer and larger public keys.

### 8.8.3 Limitations

The results must be read with the following limitations in mind.

- **Risk and effort are models.** The coefficients of the risk formula and the effort estimates were chosen by reasoning and not calibrated against data from real migrations. They determine the objective, so different coefficients would give different plans, though the method would be unchanged.
- **Scanner coverage.** The scanner recognises a fixed set of Python libraries and literal arguments. Cryptography reached through other libraries, or selected at run time, is not detected. Its precision and recall were not measured against a labelled benchmark.
- **Dependencies from imports.** Import reachability over-approximates real dependency in some projects, as the Paramiko case shows.
- **Granularity.** Components are modules. Organisations usually schedule migration at the level of applications or services.
- **Simulation.** QAOA was simulated without noise at up to 18 qubits. Results on real hardware would be worse.
- **Benchmark scope.** Timings come from one machine and one library version, and the SLH-DSA implementation differs from the others.
- **Case study.** The sample application was written for this project and is small. It demonstrates the approach but does not represent the difficulty of migrating a large legacy system.
- **Language.** Only Python is supported.

## 8.9 Summary

The framework was evaluated on a case-study application, synthetic instances and five open-source projects. The scanner found the vulnerable cryptography in all of them, optimised plans were consistently and substantially better than greedy plans, QAOA reproduced the optimal plans at simulable sizes without outperforming classical solvers, and the migrated case-study application reached a readiness score of 100 at a modest and measured cost. The final chapter draws conclusions and outlines future work.
