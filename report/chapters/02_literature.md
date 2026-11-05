# CHAPTER 2: Literature Survey

## 2.1 Introduction

This chapter reviews the published work on which the project is built and against which it should be judged. The survey is organised into six areas: the quantum threat to cryptography, the post-quantum standards, frameworks for migrating to post-quantum cryptography, techniques for detecting cryptography in source code, measurements of post-quantum performance, and quantum and classical optimisation. The chapter ends with a comparison of the most closely related work and a statement of the gap that this project addresses. Numbers in square brackets refer to the list of references at the end of the report.

## 2.2 The Quantum Threat to Cryptography

### 2.2.1 Shor's Algorithm

The security of RSA [31] rests on the difficulty of factoring the product of two large primes, and the security of Diffie-Hellman key exchange [32] and of elliptic-curve schemes rests on the difficulty of computing discrete logarithms. Shor [1] showed that both problems can be solved in polynomial time on a quantum computer. The algorithm reduces factoring to finding the period of a modular exponentiation function and finds that period with the quantum Fourier transform. The consequence is that RSA, DSA, Diffie-Hellman, ECDH, ECDSA and the Edwards-curve schemes are all broken by a sufficiently large quantum computer, and that increasing the key size offers no practical defence, because the cost of the attack grows only polynomially with the key size.

### 2.2.2 Grover's Algorithm

Grover [2] described a quantum algorithm that searches an unstructured space of N items in about the square root of N steps. Applied to a symmetric cipher with a k-bit key, it reduces the cost of exhaustive key search from 2^k to about 2^(k/2) operations. The effective security of AES-128 therefore falls to roughly 64 bits, while AES-256 retains about 128 bits. Hash functions are affected in a similar way for preimage search. Symmetric cryptography is thus weakened but not broken, and the remedy is to use longer keys and outputs. This distinction between algorithms that are broken and algorithms that are weakened is used directly in the knowledge base of the proposed system.

### 2.2.3 How Close Is the Threat?

Gidney and Ekerå [3] estimated that a 2048-bit RSA modulus could be factored in about eight hours by a quantum computer with twenty million noisy physical qubits. That figure was a reduction of roughly two orders of magnitude from earlier estimates, and it illustrates how algorithmic improvements, and not only hardware progress, bring the threat closer. Current devices are far from this scale. Preskill [37] characterised the present period as the noisy intermediate-scale quantum (NISQ) era, in which devices have tens to hundreds of imperfect qubits and cannot yet run error-corrected algorithms such as Shor's.

Mosca [4] gave a simple way to reason about urgency. Let x be the number of years for which data must remain secure, y the number of years needed to migrate to quantum-safe cryptography, and z the number of years until a cryptographically relevant quantum computer exists. If x + y is greater than z, data will be exposed. Because recorded ciphertext can be decrypted later, the inequality can already be violated today for long-lived data even though z is still uncertain. Mosca's inequality is the reason the risk model in this project gives a higher weight to encryption and key exchange than to signatures: encrypted data can be harvested now, whereas a signature can only be forged once the quantum computer exists.

## 2.3 Post-Quantum Cryptography and Its Standardisation

Bernstein and Lange [9] survey the families of post-quantum schemes: lattice-based, code-based, hash-based, multivariate and isogeny-based. Lattice-based cryptography has become dominant because it offers good performance and moderate key sizes. Its security is commonly based on the Learning With Errors problem introduced by Regev [33], and on structured variants over module lattices.

NIST began a public standardisation process in 2016. Of the algorithms selected, CRYSTALS-Kyber [34] became ML-KEM, standardised as FIPS 203 [5]; CRYSTALS-Dilithium [35] became ML-DSA, standardised as FIPS 204 [6]; and SPHINCS+ [36] became SLH-DSA, standardised as FIPS 205 [7]. ML-KEM is a key-encapsulation mechanism with three parameter sets (ML-KEM-512, 768 and 1024) corresponding to NIST security categories 1, 3 and 5. ML-DSA is a signature scheme with parameter sets 44, 65 and 87. SLH-DSA is a stateless hash-based signature scheme whose security depends only on the properties of a hash function, which makes it a conservative alternative, at the cost of large signatures and slow signing.

The transition timetable is set out in the draft report NIST IR 8547 [8], which lists the quantum-vulnerable standards and proposes that they be deprecated after 2030 and disallowed after 2035. The United States National Security Agency's CNSA 2.0 suite [43] sets comparable dates for national security systems. The NIST National Cybersecurity Center of Excellence has published practice guidance on migration [44] that stresses cryptographic discovery as the first step. These documents establish the standards that the recommender in this project maps to, and the urgency that motivates the work.

## 2.4 Migration Frameworks

### 2.4.1 Migration as a Research Problem

Ott, Peikert and other participants of a Computing Community Consortium workshop [11] identified post-quantum migration and cryptographic agility as research problems in their own right. They observed that knowledge of how to migrate large systems is limited, that cryptography is often hard-wired into applications, and that tools for discovery and planning are lacking. Joseph and co-authors [10] described the transition from the point of view of organisations, emphasising that a full transition takes many years and that inventory and prioritisation must start before standards are finalised.

### 2.4.2 Dependency-Based Frameworks

Hasan and co-authors [12] proposed the framework closest in intent to this project. Their method builds on an organisation's inventories of data, IT assets and cryptographic assets, represents the dependencies between data assets and cryptosystems as a graph, and uses graph-theoretic analysis to determine which cryptosystems must be replaced and what depends on them. They demonstrated the method with case studies. The framework is a methodology applied by analysts; it does not include an automated scanner for source code, and the migration order is obtained from the dependency analysis and not from solving an optimisation model with explicit objectives for risk and workload.

Weinberg [13] proposed QUASAR, a strategic framework for organisational readiness that covers governance, risk assessment and continuous improvement. It operates at the level of management process and does not address source code or produce a computed schedule.

### 2.4.3 Inventory Tools

Näther and Hirsch [14] built a static, rule-based scanner that discovers cryptographic assets in software, classifies them, maps findings to known weaknesses and exports a Cryptography Bill of Materials (CBOM). They report an F1 score of 0.75 for asset discovery and identify post-quantum migration candidates among the findings. Their work shows that rule-based static discovery is effective, and it confirms the design choice made in this project. It stops at the inventory: prioritisation and ordering are left to the user.

The idea of a CBOM, an extension of the software bill of materials that lists the cryptographic algorithms, keys and certificates in a product, has been adopted in industry as the standard output of discovery tools. The inventory produced by the scanner in this project carries the same information (algorithm, usage, key size and location) and can be exported as CSV or JSON.

### 2.4.4 Observations

The literature agrees on the main steps of a migration: discover, assess, prioritise, replace and verify. It also agrees that dependencies between components constrain the order. What is absent is a mathematical formulation of the ordering step as an optimisation problem with stated objectives and constraints, which could then be solved by standard optimisation methods. In the searches carried out for this project, no prior work was found that formulates post-quantum migration planning as a QUBO problem or applies QAOA to it.

## 2.5 Detection of Cryptography in Source Code

Static analysis of how programs use cryptographic APIs is an established research area, driven originally by the observation that developers frequently misuse those APIs. Egele and co-authors [18] analysed Android applications and found that a large majority violated at least one basic rule of cryptographic practice, such as using ECB mode or a constant key. Rahaman and co-authors [15] built CryptoGuard, a static analyser for Java that detects cryptographic vulnerabilities in very large code bases with high precision by refining program slicing to remove false positives. Krüger and co-authors [16] designed CrySL, a specification language in which experts describe the correct use of a cryptographic API, from which a static analysis is generated automatically.

For Python, Wickert and co-authors [17] developed LICMA, a multi-language analysis framework, and used it to study cryptographic misuse in open-source Python projects. They found that 52.26% of the Python projects they analysed contained at least one misuse, and that Python's cryptographic libraries, with their simpler interfaces, led to fewer misuses than Java's.

Two points from this body of work shaped the scanner in this project. First, analysis must work on the structure of the program and not on its text, because the same API can be reached through different import forms and aliases. The scanner therefore parses each file into an abstract syntax tree and resolves names through the import statements. Second, the property of interest here is different. The cited tools look for misuse, that is, a secure algorithm used in an insecure way. For post-quantum migration, a perfectly correct use of RSA-2048 is still a finding, because the algorithm itself will be broken. The rules of the scanner are therefore organised by algorithm and purpose, not by misuse pattern.

## 2.6 Performance of Post-Quantum Algorithms

Stebila and Mosca [39] started the Open Quantum Safe project to make post-quantum algorithms available for prototyping in protocols and applications. Paquin, Stebila and Tamvada [19] built a framework for benchmarking post-quantum cryptography in TLS under realistic network conditions and showed that for fast networks the computational cost dominates, while for slow or lossy networks the larger messages dominate. Sikeridis, Kampanakis and Devetsikiotis [20] studied post-quantum authentication in TLS 1.3 and found that the lattice-based signature schemes add acceptable overhead, while hash-based signatures are much more expensive.

These studies agree on a general picture: lattice-based schemes are computationally competitive with, and for key generation much faster than, RSA; their keys, ciphertexts and signatures are larger by one to two orders of magnitude than elliptic-curve equivalents; and hash-based signatures are large and slow. The benchmark module of this project measures the same quantities on the user's own machine, using the implementations that are now part of the standard Python `cryptography` library, and the results in Chapter 8 are consistent with this picture.

## 2.7 Optimisation: QUBO, Simulated Annealing and QAOA

### 2.7.1 QUBO Models

A Quadratic Unconstrained Binary Optimisation problem asks for a vector of binary variables that minimises a quadratic function. Kochenberger and co-authors [23] survey the problem and its many applications. Lucas [21] showed how a wide range of NP-hard problems, including partitioning, covering, colouring and scheduling problems, can be written as Ising models, which are equivalent to QUBO models. Glover, Kochenberger and Du [22] give a tutorial on the modelling techniques, in particular the conversion of constraints into quadratic penalty terms. A recurring practical issue is the choice of penalty weights: they must be large enough to make constraint violations unattractive, but unnecessarily large weights make the problem harder for heuristic and quantum solvers. Inequality constraints are usually handled by introducing slack variables, which increases the size of the problem. Both issues are addressed in the formulation of Chapter 5: a bound on the penalty weight is proved, and the workload requirement is written in a way that needs no slack variables.

### 2.7.2 Simulated Annealing

Kirkpatrick, Gelatt and Vecchi [28] introduced simulated annealing, a general optimisation heuristic inspired by the slow cooling of a physical system. Starting from a random solution, it repeatedly proposes a small change, always accepts a change that improves the objective, and accepts a worsening change with a probability that decreases as a temperature parameter is lowered. It is a standard classical baseline for QUBO problems and is the classical optimiser used in this project.

### 2.7.3 The Quantum Approximate Optimization Algorithm

Farhi, Goldstone and Gutmann [24] proposed QAOA, a hybrid quantum-classical algorithm for combinatorial optimisation. A quantum circuit alternates between an operator derived from the cost function and a mixing operator, for p rounds, and a classical optimiser tunes the 2p rotation angles to minimise the expected cost. Measuring the final state yields candidate solutions. QAOA is attractive for near-term devices because its circuits are shallow.

Hadfield and co-authors [25] generalised the algorithm to the Quantum Alternating Operator Ansatz, in which the mixing operator is designed to preserve the constraints of the problem, so that the search is confined to feasible solutions. Zhou and co-authors [26] studied the performance and mechanism of QAOA in detail and proposed heuristics for choosing the angles, including an interpolation strategy in which the optimal angles found for depth p are used to construct the starting point for depth p + 1. This strategy is used in the experiments of this project. Blekos and co-authors [27] review QAOA and its variants and conclude that, although the algorithm is promising, a practical advantage over classical methods has not been demonstrated on current hardware, and that performance degrades with noise and with problem size.

The numerical optimiser used for the angles in this project is COBYLA, a derivative-free method by Powell [29]. Circuits are constructed with Qiskit [30], the open-source quantum software development kit, and simulated without noise.

### 2.7.4 Observations

QAOA has been applied to many scheduling and assignment problems, generally with the finding that it reproduces good solutions on small instances in simulation but does not outperform classical heuristics. This project applies it to a problem that, to our knowledge, has not been studied in this form, and the expectation set by the literature, that classical methods will remain superior at simulable sizes, is confirmed by the results.

## 2.8 Comparison of Related Work

Table 2.1 compares the most closely related work with the proposed system along the capabilities that a complete migration tool requires.

TABLE: Table 2.1: Comparison of related work with the proposed system
| Work | Automated code scan | Risk scoring | PQC recommendation | Dependency analysis | Optimised ordering | Quantum solver | Before/after measurement |
|---|---|---|---|---|---|---|---|
| Hasan et al. [12] | No | Qualitative | Yes | Yes (graph) | No | No | No |
| Weinberg [13] | No | Process level | General | No | No | No | No |
| Näther and Hirsch [14] | Yes | Weakness mapping | Candidates flagged | No | No | No | No |
| Wickert et al. [17] | Yes (misuse) | No | No | No | No | No | No |
| CryptoGuard [15] | Yes (Java, misuse) | No | No | No | No | No | No |
| Paquin et al. [19] | No | No | No | No | No | No | Yes (TLS) |
| Proposed system | Yes (Python) | Quantitative, 0 to 100 | Yes, context-adapted | Yes (import graph) | Yes (QUBO) | Yes (QAOA, simulated) | Yes |

TABLE: Table 2.2: Summary of the literature surveyed
| Ref. | Authors and year | Contribution | Relevance to this project |
|---|---|---|---|
| [1] | Shor, 1997 | Polynomial-time quantum factoring and discrete logarithms | Defines which algorithms are broken |
| [2] | Grover, 1996 | Quadratic speed-up for search | Defines which algorithms are weakened |
| [3] | Gidney and Ekerå, 2021 | Resource estimate for RSA-2048 | Shows the threat is approaching |
| [4] | Mosca, 2018 | Inequality x + y > z | Basis of usage weights in the risk model |
| [5]-[7] | NIST, 2024 | FIPS 203, 204, 205 | Targets of the recommender |
| [8] | Moody et al., 2024 | Transition timetable | Motivation and deadlines |
| [11] | Ott et al., 2019 | Migration research challenges | Problem definition |
| [12] | Hasan et al., 2024 | Dependency-analysis framework | Closest framework; no optimisation |
| [14] | Näther and Hirsch, 2026 | Static discovery with CBOM export | Confirms rule-based scanning |
| [17] | Wickert et al., 2021 | Python crypto misuse study | Python libraries and analysis approach |
| [19], [20] | Paquin et al.; Sikeridis et al., 2020 | PQC performance in TLS | Expected performance picture |
| [21], [22] | Lucas, 2014; Glover et al., 2019 | QUBO and Ising modelling | Formulation techniques |
| [24] | Farhi et al., 2014 | QAOA | Quantum solver used |
| [25] | Hadfield et al., 2019 | Constraint-preserving mixers | Future work |
| [26] | Zhou et al., 2020 | Angle interpolation strategy | Used in the QAOA experiments |
| [28] | Kirkpatrick et al., 1983 | Simulated annealing | Classical solver used |

## 2.9 Research Gap

The survey leads to the following conclusions.

1. The quantum threat to RSA and ECC is established, standards for the replacements exist, and deadlines have been proposed. The remaining difficulty is the migration itself.
2. Existing migration frameworks are either methodologies applied by people [12], [13] or inventory tools that stop once vulnerable cryptography has been listed [14]. None connects automated discovery to a computed, optimised migration order.
3. Static analysis of cryptographic code is mature, but it is directed at misuse and largely at Java; quantum vulnerability of correctly used algorithms in Python code is a different target.
4. QUBO modelling and QAOA are well-developed techniques that have been applied to many scheduling problems, but not, as far as could be found, to the scheduling of a post-quantum migration.

The gap addressed by this project is therefore an integrated framework that goes from source code to an optimised migration plan, with the planning step formulated as a QUBO problem and evaluated with both classical solvers and QAOA.

## 2.10 Summary

This chapter reviewed the literature on the quantum threat, the post-quantum standards, migration frameworks, detection of cryptography in code, post-quantum performance and optimisation. The comparison in Table 2.1 shows that no existing work combines automated discovery, quantitative risk scoring, context-adapted recommendation, dependency analysis, optimised ordering and measurement in one system. The next chapter analyses the requirements of such a system.
