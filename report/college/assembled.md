# 1. INTRODUCTION

## 1.1 Introduction


Modern software depends on cryptography at almost every point where data is stored or moved. When a user opens a banking application, a secure connection is negotiated with a key-exchange algorithm, the server proves its identity with a digital signature, and the data that follows is protected with a symmetric cipher. The same building blocks protect software updates, electronic payments, messaging, medical records and government systems. For three decades the public-key part of this machinery has been provided by two families of algorithms: RSA, whose security rests on the difficulty of factoring large integers, and elliptic-curve cryptography (ECC), whose security rests on the difficulty of the elliptic-curve discrete logarithm problem.

Both problems are hard for ordinary computers. Neither is hard for a quantum computer. In 1994 Peter Shor described a quantum algorithm that factors integers and computes discrete logarithms in polynomial time. A quantum computer large and reliable enough to run Shor's algorithm against the key sizes in use today does not yet exist, but progress in quantum hardware and in the efficiency of the algorithm has been steady, and published resource estimates for breaking RSA-2048 have fallen by orders of magnitude over the past decade. Such a machine is usually called a cryptographically relevant quantum computer (CRQC).

The threat is not confined to the future. An adversary can record encrypted traffic today and store it until a CRQC becomes available, an attack known as "harvest now, decrypt later" (HNDL). Any information that must remain confidential for many years, such as health records, state secrets, intellectual property or long-lived credentials, is therefore already at risk if it is protected only by RSA or ECC key exchange.

The response of the cryptographic community has been to design post-quantum cryptography (PQC): algorithms that run on ordinary computers but rest on mathematical problems for which no efficient quantum algorithm is known. After an eight-year public evaluation, the National Institute of Standards and Technology (NIST) published the first three PQC standards in August 2024: ML-KEM (FIPS 203) for key establishment, and ML-DSA (FIPS 204) and SLH-DSA (FIPS 205) for digital signatures. In its draft transition report, NIST IR 8547, NIST proposes that quantum-vulnerable public-key algorithms be deprecated after 2030 and disallowed after 2035.

The standards exist; the remaining problem is migration. This project builds a framework that helps an organisation carry out that migration for software written in Python, and studies whether a quantum optimisation algorithm can help to plan it.


### 1.1.1 Motivation


Replacing a cryptographic algorithm sounds like a small change, but in practice it is one of the slowest kinds of change in software engineering. Earlier transitions, from DES to AES, from MD5 and SHA-1 to SHA-2, and from SSL to modern TLS, each took more than a decade, and remnants of the old algorithms are still found in production systems. The post-quantum transition is larger than any of these, for four reasons.

- **Scale.** Every use of public-key cryptography is affected: key exchange, encryption, digital signatures, certificates and the protocols built on them.
- **Invisibility.** Most organisations do not know where cryptography is used in their systems. It is buried in application code, in libraries, in configuration files and in certificates. A migration cannot begin without an inventory.
- **Interdependence.** Components that use cryptography depend on each other. A module that wraps keys cannot be migrated before the module that generates those keys, and a client cannot switch to a new algorithm before the server understands it.
- **Cost.** Post-quantum algorithms have different performance characteristics. Keys, ciphertexts and signatures are larger, sometimes by a factor of fifty, and the effect on a particular application must be measured before it is deployed.

Because of these factors, an organisation must decide the order in which to migrate. The most exposed and most sensitive components should be migrated first, but the order must respect the dependencies between components, and the work in each phase must fit the capacity of the team. Today this decision is usually made by hand with a spreadsheet or a priority matrix. It is, however, a combinatorial optimisation problem: with five components and three phases there are 243 possible plans, with ten components there are 59,049, and with twenty there are more than three billion.

Combinatorial optimisation is also one of the application areas most often proposed for quantum computers. Algorithms such as the Quantum Approximate Optimization Algorithm (QAOA) take problems written in a standard binary form called QUBO. This suggests an interesting question, which is the research motivation of this project: can the task of planning the migration away from quantum-vulnerable cryptography itself be written as a QUBO problem and solved with a quantum algorithm, and how does such a solution compare with classical methods?


## 1.2 Problem Statement


Organisations that must migrate their software from quantum-vulnerable cryptography to post-quantum cryptography lack an integrated tool that:

1. discovers where cryptographic algorithms are used in the source code, certificates and dependencies of a project, with file and line precision;
2. assesses how urgent each usage is, taking into account the weakness of the algorithm, the purpose it serves, and the sensitivity and exposure of the component;
3. recommends the appropriate standardised post-quantum replacement for each usage;
4. computes an optimised, phased migration order that respects the dependencies between components and balances effort; and
5. demonstrates, with measurements, the effect of migration on security and performance.

The problem addressed by this project is to design, implement and evaluate such a framework for Python software, to formulate the migration-ordering task as a QUBO problem, and to compare classical solvers and QAOA on that problem.


## 1.3 Existing System


At present an organisation that wishes to prepare its software for the post-quantum transition typically proceeds as follows.

1. **Manual or semi-automatic inventory.** Developers search the code base for the names of cryptographic algorithms using text search, or run a general-purpose security scanner that reports cryptographic misuse among many other issues. Certificates are listed separately, often from a certificate-management system.
2. **Spreadsheet assessment.** The findings are entered into a spreadsheet. Each system is given a qualitative rating, such as high, medium or low, by the people who know it.
3. **Reference to standards.** An engineer consults the NIST publications to decide which post-quantum algorithm should replace each classical one.
4. **Manual scheduling.** A project manager decides the order of work, usually by sorting the spreadsheet by priority and adjusting by hand for known dependencies.
5. **Separate performance study.** If performance is considered at all, it is studied in a separate exercise, often relying on published figures measured on other hardware.

### 1.3.1 Limitations of the Existing System

- **Text search is inaccurate.** A search for "RSA" or "md5" matches comments, documentation strings and variable names, and misses code in which the library is imported under another name. The result contains both false alarms and omissions.
- **General security scanners answer a different question.** They report insecure use of cryptography. A correct use of RSA-2048 with OAEP padding raises no warning, although it is exactly what must be migrated.
- **Assessment is subjective.** Qualitative ratings depend on who assigns them and cannot be compared across teams or recomputed when circumstances change.
- **Ordering ignores interactions.** Sorting by priority treats components as independent. It cannot guarantee that a component is not scheduled before something it depends on, and it does not balance the workload across phases.
- **The steps are disconnected.** Inventory, assessment, recommendation, scheduling and measurement are done with different tools by different people. When the code changes, the whole exercise must be repeated by hand.
- **No evidence of effect.** There is no direct way to show how the security posture and the performance of an application change as a result of migration.


## 1.4 Objectives


The objectives of the project are:

1. To build a static scanner that identifies the use of quantum-vulnerable and classically weak cryptographic algorithms in Python source code, in certificate and key files, and in dependency lists, and produces a cryptographic inventory.
2. To define a risk model that assigns each component a risk score reflecting algorithm weakness, usage, sensitivity and exposure, and to derive the dependencies between components from the project's import structure.
3. To implement a rule-based recommender that maps each vulnerable usage to a replacement from NIST FIPS 203, FIPS 204 and FIPS 205, adapting the parameter set to the component's context.
4. To formulate phased migration planning as a QUBO problem, to prove a condition under which its optimal solutions are valid plans, and to implement the formulation.
5. To solve the QUBO with exact enumeration, a greedy heuristic, simulated annealing and QAOA on a quantum simulator, and to compare the solvers on solution quality and time.
6. To build a sample application in a legacy version and a migrated version, and to measure security and performance before and after migration.
7. To deliver the system as an easy-to-use web dashboard that explains each result in plain language and exports a report.


## 1.5 Proposed System


The proposed system, the Adaptive Quantum-Safe Cryptographic Migration Framework, replaces the disconnected manual steps with a single automated pipeline.

1. **Automated inventory.** The scanner parses Python source into syntax trees, resolves imports, and reports every use of a cryptographic algorithm with its file, line, purpose and key size. Certificates, key files and dependency lists are included.
2. **Quantitative risk assessment.** Each module receives a score from 0 to 100 computed from a documented formula. The two context inputs, sensitivity and exposure, can be adjusted by the user, and every later result is recomputed.
3. **Standards-based recommendation.** A rule engine selects the replacement from FIPS 203, 204 and 205 and gives the reason for each choice.
4. **Optimised planning.** The assignment of modules to phases is formulated as a QUBO problem and solved. The plan respects dependencies by construction and balances effort.
5. **Solver comparison.** Exact, greedy, simulated-annealing and QAOA solutions are shown side by side.
6. **Measured evaluation.** A sample application in legacy and migrated form is scanned and timed on the user's machine.
7. **Guided presentation.** A web dashboard leads the user through the stages, explains each result in plain language and exports a report.

### 1.5.1 Advantages of the Proposed System

- **Accuracy.** Syntax-tree analysis ignores comments and strings and follows import aliases.
- **Relevance.** The scanner is designed for quantum vulnerability and therefore reports correct uses of algorithms that will be broken.
- **Repeatability.** The same input always produces the same inventory, scores and plan. The analysis can be rerun whenever the code changes.
- **Transparency.** Every score and recommendation is produced by a short formula or rule that can be inspected and explained.
- **Better plans.** In the experiments of Chapter 8, optimised plans were up to 60% better than plans produced by a greedy ordering under the same objective.
- **Integration.** One tool covers the whole path from source code to plan and evidence.
- **Accessibility.** The dashboard requires no knowledge of cryptography or optimisation to operate, and a glossary explains every technical term.

TABLE: Table 1.1: Comparison of the existing and proposed systems
| Aspect | Existing approach | Proposed system |
|---|---|---|
| Discovery | Text search or general scanner | Syntax-tree analysis with import resolution |
| Target | Misuse of cryptography | Quantum vulnerability of algorithms |
| Assessment | Qualitative, manual | Quantitative score, 0 to 100 |
| Recommendation | Manual reference to standards | Rule engine mapped to FIPS 203/204/205 |
| Ordering | Sorted list, adjusted by hand | QUBO optimisation with dependency constraints |
| Workload | Not considered | Balanced across phases |
| Evidence | Published figures from other hardware | Measured on the user's machine |
| Repeatability | Low | Fully repeatable |
| Presentation | Spreadsheets | Guided dashboard with explanations and report |


## 1.6 Scope of the Project


The scope of the project is defined as follows.

**Included in the scope**

- Analysis of software written in Python. The scanner recognises the `cryptography` library, PyCryptodome, the standard-library `hashlib` and `ssl` modules, PyJWT, the `rsa` and `ecdsa` packages and Paramiko.
- Analysis of PEM-encoded certificates and key files and of `requirements.txt` dependency lists, which are independent of the programming language.
- Projects supplied as a local folder, a zip archive or a public GitHub repository.
- Risk scoring, replacement recommendation and migration planning for the components found.
- Planning with between two and four migration phases.
- Execution of QAOA on a classical simulator of a quantum computer for problems of up to 20 qubits.
- Measurement of RSA, ECDH, X25519, ECDSA, Ed25519, ML-KEM, ML-DSA and SLH-DSA on the machine on which the system runs.

**Outside the scope**

- Source code in languages other than Python.
- Automatic rewriting of arbitrary application code. The framework plans the migration; the code change itself is demonstrated on the sample application.
- Execution on real quantum hardware.
- Dynamic analysis, that is, observing cryptography while a program runs.
- Network-level discovery of cryptography, for example by scanning TLS endpoints.

These limits were chosen so that every part of the system could be implemented completely, tested and explained. The design keeps the scanner separate from the rest of the pipeline, so that support for another language requires only an additional scanner module.


## 1.7 Contributions


The main contributions of this project are the following.

- A formulation of phased post-quantum migration planning as a QUBO problem containing risk, dependency and workload-balance terms. The workload term is written so that it needs no additional slack variables, which keeps the number of qubits equal to the number of components multiplied by the number of phases.
- A proof of a bound on the penalty weight under which every minimum-energy solution of the QUBO is a valid migration plan, together with tests that confirm the bound exhaustively on small instances.
- A complete, working framework for Python projects that covers discovery, risk assessment, recommendation, planning and evaluation, with 55 automated tests.
- An experimental comparison of four solvers, including QAOA with up to 18 qubits, on synthetic instances, on five open-source projects and on a case-study application, reported together with the limitations of the quantum approach.
- A case-study application implemented in both classical and post-quantum cryptography, with measurements of the difference.


## 1.8 Organisation of the Report


The remainder of this report is organised as follows.

- **Chapter 2, System Analysis**, examines the feasibility of the project, surveys the literature, presents the theory on which the system is based and specifies the requirements.
- **Chapter 3, System Specification**, lists the hardware and software needed to run the system.
- **Chapter 4, Software Description**, describes the language, the development environment and the libraries used.
- **Chapter 5, System Design**, presents the UML diagrams, the architecture, the design of each module and the QUBO formulation with its proof.
- **Chapter 6, System Implementation**, describes how each module was implemented and lists the core source code.
- **Chapter 7, System Testing**, describes the testing carried out and its results.
- **Chapter 8, Results and Screenshots**, shows the system in operation and presents the experimental results.
- **Chapters 9 and 10** give the conclusion and the future enhancements.
- **Chapter 11** lists the references, and **Chapter 12** maps the project work to the programme outcomes.


# 2. SYSTEM ANALYSIS

## 2.1 Feasibility Study


A feasibility study determines whether the proposed system can be built and used with the resources available. Four aspects were examined.

### 2.1.1 Technical Feasibility

The technical question is whether each part of the system can be implemented with available technology.

- **Scanning.** Python's standard library includes the `ast` module, which parses source code into a syntax tree. No external parser is needed.
- **Post-quantum algorithms.** Since version 48 (May 2026), the standard Python `cryptography` library provides ML-KEM and ML-DSA through OpenSSL 3.5 and later, and ships prebuilt packages for Windows, Linux and macOS. This was verified before implementation began. SLH-DSA is available from the `slh-dsa` package, which also provides prebuilt packages.
- **Quantum simulation.** Qiskit installs with a single command and includes a state-vector simulator. Simulating n qubits requires storing 2^n complex numbers; 20 qubits need about 16 megabytes, which is well within the memory of a laptop. No quantum hardware or cloud account is needed.
- **Optimisation.** NumPy and SciPy provide the numerical routines for the QUBO matrix, simulated annealing and the COBYLA optimiser.
- **User interface.** Streamlit builds interactive web applications in pure Python.

All components are therefore technically feasible on an ordinary laptop. The one technical limit, the number of qubits that can be simulated, is handled by design: larger problems are solved by the classical solvers and the user is informed.

### 2.1.2 Economic Feasibility

Every software component used is open source and free of charge: Python, `cryptography`, Qiskit, NumPy, SciPy, NetworkX, pandas, Plotly, Streamlit and pytest. No licences, cloud services or special hardware are required. The system runs on the laptops already available to the project team. The only cost is development time. The project is therefore economically feasible.

### 2.1.3 Operational Feasibility

Operational feasibility concerns whether the intended users can operate the system. Installation on Windows consists of installing Python and double-clicking one script; starting the system is a second double-click. The dashboard presents the analysis as a sequence of numbered steps with Back and Next buttons, each step states what it does and what the result means, and a default sample project allows the system to be explored without any preparation. Analysing a real project requires only pasting a GitHub link or selecting a folder. The system is therefore operationally feasible for users who are not specialists in cryptography.

### 2.1.4 Schedule Feasibility

The work divides into modules with clear interfaces that could be developed and tested independently: scanner, risk scorer, recommender, QUBO builder, solvers, benchmark, sample application and dashboard. This allowed the modules to be completed in sequence within the project period, with testing carried out alongside implementation.


## 2.2 Literature Survey


This section reviews the published work on which the project is built and against which it should be judged. It covers the quantum threat to cryptography, the post-quantum standards, frameworks for migrating to post-quantum cryptography, techniques for detecting cryptography in source code, measurements of post-quantum performance, and quantum and classical optimisation. Numbers in square brackets refer to the list of references in Chapter 11.


### 2.2.1 The Quantum Threat to Cryptography


#### Shor's Algorithm

The security of RSA [31] rests on the difficulty of factoring the product of two large primes, and the security of Diffie-Hellman key exchange [32] and of elliptic-curve schemes rests on the difficulty of computing discrete logarithms. Shor [1] showed that both problems can be solved in polynomial time on a quantum computer. The algorithm reduces factoring to finding the period of a modular exponentiation function and finds that period with the quantum Fourier transform. The consequence is that RSA, DSA, Diffie-Hellman, ECDH, ECDSA and the Edwards-curve schemes are all broken by a sufficiently large quantum computer, and that increasing the key size offers no practical defence, because the cost of the attack grows only polynomially with the key size.

#### Grover's Algorithm

Grover [2] described a quantum algorithm that searches an unstructured space of N items in about the square root of N steps. Applied to a symmetric cipher with a k-bit key, it reduces the cost of exhaustive key search from 2^k to about 2^(k/2) operations. The effective security of AES-128 therefore falls to roughly 64 bits, while AES-256 retains about 128 bits. Hash functions are affected in a similar way for preimage search. Symmetric cryptography is thus weakened but not broken, and the remedy is to use longer keys and outputs. This distinction between algorithms that are broken and algorithms that are weakened is used directly in the knowledge base of the proposed system.

#### How Close Is the Threat?

Gidney and Ekerå [3] estimated that a 2048-bit RSA modulus could be factored in about eight hours by a quantum computer with twenty million noisy physical qubits. That figure was a reduction of roughly two orders of magnitude from earlier estimates, and it illustrates how algorithmic improvements, and not only hardware progress, bring the threat closer. Current devices are far from this scale. Preskill [37] characterised the present period as the noisy intermediate-scale quantum (NISQ) era, in which devices have tens to hundreds of imperfect qubits and cannot yet run error-corrected algorithms such as Shor's.

Mosca [4] gave a simple way to reason about urgency. Let x be the number of years for which data must remain secure, y the number of years needed to migrate to quantum-safe cryptography, and z the number of years until a cryptographically relevant quantum computer exists. If x + y is greater than z, data will be exposed. Because recorded ciphertext can be decrypted later, the inequality can already be violated today for long-lived data even though z is still uncertain. Mosca's inequality is the reason the risk model in this project gives a higher weight to encryption and key exchange than to signatures: encrypted data can be harvested now, whereas a signature can only be forged once the quantum computer exists.


### 2.2.2 Post-Quantum Cryptography and Its Standardisation


Bernstein and Lange [9] survey the families of post-quantum schemes: lattice-based, code-based, hash-based, multivariate and isogeny-based. Lattice-based cryptography has become dominant because it offers good performance and moderate key sizes. Its security is commonly based on the Learning With Errors problem introduced by Regev [33], and on structured variants over module lattices.

NIST began a public standardisation process in 2016. Of the algorithms selected, CRYSTALS-Kyber [34] became ML-KEM, standardised as FIPS 203 [5]; CRYSTALS-Dilithium [35] became ML-DSA, standardised as FIPS 204 [6]; and SPHINCS+ [36] became SLH-DSA, standardised as FIPS 205 [7]. ML-KEM is a key-encapsulation mechanism with three parameter sets (ML-KEM-512, 768 and 1024) corresponding to NIST security categories 1, 3 and 5. ML-DSA is a signature scheme with parameter sets 44, 65 and 87. SLH-DSA is a stateless hash-based signature scheme whose security depends only on the properties of a hash function, which makes it a conservative alternative, at the cost of large signatures and slow signing.

The transition timetable is set out in the draft report NIST IR 8547 [8], which lists the quantum-vulnerable standards and proposes that they be deprecated after 2030 and disallowed after 2035. The United States National Security Agency's CNSA 2.0 suite [43] sets comparable dates for national security systems. The NIST National Cybersecurity Center of Excellence has published practice guidance on migration [44] that stresses cryptographic discovery as the first step. These documents establish the standards that the recommender in this project maps to, and the urgency that motivates the work.


### 2.2.3 Migration Frameworks


#### Migration as a Research Problem

Ott, Peikert and other participants of a Computing Community Consortium workshop [11] identified post-quantum migration and cryptographic agility as research problems in their own right. They observed that knowledge of how to migrate large systems is limited, that cryptography is often hard-wired into applications, and that tools for discovery and planning are lacking. Joseph and co-authors [10] described the transition from the point of view of organisations, emphasising that a full transition takes many years and that inventory and prioritisation must start before standards are finalised.

#### Dependency-Based Frameworks

Hasan and co-authors [12] proposed the framework closest in intent to this project. Their method builds on an organisation's inventories of data, IT assets and cryptographic assets, represents the dependencies between data assets and cryptosystems as a graph, and uses graph-theoretic analysis to determine which cryptosystems must be replaced and what depends on them. They demonstrated the method with case studies. The framework is a methodology applied by analysts; it does not include an automated scanner for source code, and the migration order is obtained from the dependency analysis and not from solving an optimisation model with explicit objectives for risk and workload.

Weinberg [13] proposed QUASAR, a strategic framework for organisational readiness that covers governance, risk assessment and continuous improvement. It operates at the level of management process and does not address source code or produce a computed schedule.

#### Inventory Tools

Näther and Hirsch [14] built a static, rule-based scanner that discovers cryptographic assets in software, classifies them, maps findings to known weaknesses and exports a Cryptography Bill of Materials (CBOM). They report an F1 score of 0.75 for asset discovery and identify post-quantum migration candidates among the findings. Their work shows that rule-based static discovery is effective, and it confirms the design choice made in this project. It stops at the inventory: prioritisation and ordering are left to the user.

The idea of a CBOM, an extension of the software bill of materials that lists the cryptographic algorithms, keys and certificates in a product, has been adopted in industry as the standard output of discovery tools. The inventory produced by the scanner in this project carries the same information (algorithm, usage, key size and location) and can be exported as CSV or JSON.

#### Observations

The literature agrees on the main steps of a migration: discover, assess, prioritise, replace and verify. It also agrees that dependencies between components constrain the order. What is absent is a mathematical formulation of the ordering step as an optimisation problem with stated objectives and constraints, which could then be solved by standard optimisation methods. In the searches carried out for this project, no prior work was found that formulates post-quantum migration planning as a QUBO problem or applies QAOA to it.


### 2.2.4 Detection of Cryptography in Source Code


Static analysis of how programs use cryptographic APIs is an established research area, driven originally by the observation that developers frequently misuse those APIs. Egele and co-authors [18] analysed Android applications and found that a large majority violated at least one basic rule of cryptographic practice, such as using ECB mode or a constant key. Rahaman and co-authors [15] built CryptoGuard, a static analyser for Java that detects cryptographic vulnerabilities in very large code bases with high precision by refining program slicing to remove false positives. Krüger and co-authors [16] designed CrySL, a specification language in which experts describe the correct use of a cryptographic API, from which a static analysis is generated automatically.

For Python, Wickert and co-authors [17] developed LICMA, a multi-language analysis framework, and used it to study cryptographic misuse in open-source Python projects. They found that 52.26% of the Python projects they analysed contained at least one misuse, and that Python's cryptographic libraries, with their simpler interfaces, led to fewer misuses than Java's.

Two points from this body of work shaped the scanner in this project. First, analysis must work on the structure of the program and not on its text, because the same API can be reached through different import forms and aliases. The scanner therefore parses each file into an abstract syntax tree and resolves names through the import statements. Second, the property of interest here is different. The cited tools look for misuse, that is, a secure algorithm used in an insecure way. For post-quantum migration, a perfectly correct use of RSA-2048 is still a finding, because the algorithm itself will be broken. The rules of the scanner are therefore organised by algorithm and purpose, not by misuse pattern.


### 2.2.5 Performance of Post-Quantum Algorithms


Stebila and Mosca [39] started the Open Quantum Safe project to make post-quantum algorithms available for prototyping in protocols and applications. Paquin, Stebila and Tamvada [19] built a framework for benchmarking post-quantum cryptography in TLS under realistic network conditions and showed that for fast networks the computational cost dominates, while for slow or lossy networks the larger messages dominate. Sikeridis, Kampanakis and Devetsikiotis [20] studied post-quantum authentication in TLS 1.3 and found that the lattice-based signature schemes add acceptable overhead, while hash-based signatures are much more expensive.

These studies agree on a general picture: lattice-based schemes are computationally competitive with, and for key generation much faster than, RSA; their keys, ciphertexts and signatures are larger by one to two orders of magnitude than elliptic-curve equivalents; and hash-based signatures are large and slow. The benchmark module of this project measures the same quantities on the user's own machine, using the implementations that are now part of the standard Python `cryptography` library, and the results in Chapter 8 are consistent with this picture.


### 2.2.6 Optimisation: QUBO, Simulated Annealing and QAOA


#### QUBO Models

A Quadratic Unconstrained Binary Optimisation problem asks for a vector of binary variables that minimises a quadratic function. Kochenberger and co-authors [23] survey the problem and its many applications. Lucas [21] showed how a wide range of NP-hard problems, including partitioning, covering, colouring and scheduling problems, can be written as Ising models, which are equivalent to QUBO models. Glover, Kochenberger and Du [22] give a tutorial on the modelling techniques, in particular the conversion of constraints into quadratic penalty terms. A recurring practical issue is the choice of penalty weights: they must be large enough to make constraint violations unattractive, but unnecessarily large weights make the problem harder for heuristic and quantum solvers. Inequality constraints are usually handled by introducing slack variables, which increases the size of the problem. Both issues are addressed in the formulation of Chapter 5: a bound on the penalty weight is proved, and the workload requirement is written in a way that needs no slack variables.

#### Simulated Annealing

Kirkpatrick, Gelatt and Vecchi [28] introduced simulated annealing, a general optimisation heuristic inspired by the slow cooling of a physical system. Starting from a random solution, it repeatedly proposes a small change, always accepts a change that improves the objective, and accepts a worsening change with a probability that decreases as a temperature parameter is lowered. It is a standard classical baseline for QUBO problems and is the classical optimiser used in this project.

#### The Quantum Approximate Optimization Algorithm

Farhi, Goldstone and Gutmann [24] proposed QAOA, a hybrid quantum-classical algorithm for combinatorial optimisation. A quantum circuit alternates between an operator derived from the cost function and a mixing operator, for p rounds, and a classical optimiser tunes the 2p rotation angles to minimise the expected cost. Measuring the final state yields candidate solutions. QAOA is attractive for near-term devices because its circuits are shallow.

Hadfield and co-authors [25] generalised the algorithm to the Quantum Alternating Operator Ansatz, in which the mixing operator is designed to preserve the constraints of the problem, so that the search is confined to feasible solutions. Zhou and co-authors [26] studied the performance and mechanism of QAOA in detail and proposed heuristics for choosing the angles, including an interpolation strategy in which the optimal angles found for depth p are used to construct the starting point for depth p + 1. This strategy is used in the experiments of this project. Blekos and co-authors [27] review QAOA and its variants and conclude that, although the algorithm is promising, a practical advantage over classical methods has not been demonstrated on current hardware, and that performance degrades with noise and with problem size.

The numerical optimiser used for the angles in this project is COBYLA, a derivative-free method by Powell [29]. Circuits are constructed with Qiskit [30], the open-source quantum software development kit, and simulated without noise.

#### Observations

QAOA has been applied to many scheduling and assignment problems, generally with the finding that it reproduces good solutions on small instances in simulation but does not outperform classical heuristics. This project applies it to a problem that, to our knowledge, has not been studied in this form, and the expectation set by the literature, that classical methods will remain superior at simulable sizes, is confirmed by the results.


### 2.2.7 Comparison of Related Work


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


### 2.2.8 Research Gap


The survey leads to the following conclusions.

1. The quantum threat to RSA and ECC is established, standards for the replacements exist, and deadlines have been proposed. The remaining difficulty is the migration itself.
2. Existing migration frameworks are either methodologies applied by people [12], [13] or inventory tools that stop once vulnerable cryptography has been listed [14]. None connects automated discovery to a computed, optimised migration order.
3. Static analysis of cryptographic code is mature, but it is directed at misuse and largely at Java; quantum vulnerability of correctly used algorithms in Python code is a different target.
4. QUBO modelling and QAOA are well-developed techniques that have been applied to many scheduling problems, but not, as far as could be found, to the scheduling of a post-quantum migration.

The gap addressed by this project is therefore an integrated framework that goes from source code to an optimised migration plan, with the planning step formulated as a QUBO problem and evaluated with both classical solvers and QAOA.


## 2.3 Theoretical Background


The system draws on three bodies of theory: cryptography, quantum computing and combinatorial optimisation. This section presents the concepts from each that are needed to understand the design in Chapter 5 and the results in Chapter 8. A fuller treatment of quantum computation is given in the standard text [38].


### 2.3.1 Cryptographic Primitives


Cryptographic systems are assembled from a small number of primitive operations. The system classifies every finding by the primitive it implements, so the primitives are defined here.

#### Symmetric Encryption

In symmetric encryption the same secret key is used to encrypt and to decrypt. The Advanced Encryption Standard (AES) is the dominant symmetric cipher and is used with keys of 128, 192 or 256 bits. Modern applications use AES in an authenticated mode such as Galois/Counter Mode (GCM), which protects both the confidentiality and the integrity of the data. Older ciphers such as DES, Triple DES and RC4 have known weaknesses and should no longer be used. Symmetric encryption is fast, but both parties must already share the key, which leads to the key-establishment problem.

#### Hash Functions

A cryptographic hash function maps data of any length to a short fixed-length digest in such a way that it is infeasible to find two inputs with the same digest (collision resistance) or an input with a given digest (preimage resistance). SHA-256 and SHA-3 are current standards. MD5 and SHA-1 are broken in the sense that collisions can be computed in practice, and they must not be used where collision resistance matters.

#### Public-Key Encryption and Key Establishment

Public-key cryptography solves the key-establishment problem. Each party has a key pair: a public key that may be published and a private key that is kept secret. Two forms are common.

- **Key transport.** The sender generates a random symmetric key and encrypts it with the receiver's public key. RSA with OAEP padding is used in this way.
- **Key agreement.** Each party combines its own private key with the other party's public key, and both arrive at the same shared secret. Diffie-Hellman and its elliptic-curve form ECDH work in this way.

In both cases the secret that results is passed through a key-derivation function such as HKDF and then used as a symmetric key.

#### Digital Signatures

A digital signature is computed from a message with the signer's private key and can be verified by anyone with the public key. It proves that the message came from the holder of the private key and has not been altered. RSA (with PSS or PKCS#1 v1.5 padding), DSA, ECDSA and Ed25519 are the classical signature algorithms. Signatures are the basis of certificates, software updates and authentication tokens.

#### Certificates

An X.509 certificate binds a public key to an identity and is signed by a certificate authority. Certificates are how a web server proves its identity. Because a certificate contains a public key and a signature, it is affected by the quantum threat in the same way as the algorithms it uses.


### 2.3.2 RSA and Elliptic-Curve Cryptography


#### RSA

An RSA key is generated by choosing two large primes p and q and computing the modulus n = p x q. The public key is the pair (n, e), where e is a small exponent, usually 65537. The private key is the exponent d that satisfies e x d = 1 modulo (p - 1)(q - 1). Encryption of a message m and decryption of a ciphertext c are

EQ: c = m^e mod n,        m = c^d mod n.

Anyone who can factor n into p and q can compute d. The best classical factoring algorithm, the general number field sieve, takes time that grows faster than any polynomial in the number of bits of n, so a 2048-bit modulus is considered secure against classical computers. Key generation is the slow operation in RSA because it requires searching for large primes; this is visible in the measurements of Chapter 8.

#### Elliptic-Curve Cryptography

An elliptic curve over a finite field is a set of points that forms a group under a geometric addition rule. Given a point G and an integer k, the point Q = kG is easy to compute, but recovering k from G and Q, the elliptic-curve discrete logarithm problem, is believed to be hard for classical computers. In ECDH two parties with private keys a and b exchange the points aG and bG and both compute the shared point abG. ECC gives the same classical security as RSA with much smaller keys: a 256-bit curve such as P-256 is comparable to RSA-3072. For this reason ECC is used in most modern protocols.


### 2.3.3 Quantum Computing Fundamentals


#### Qubits and Superposition

A classical bit is either 0 or 1. A quantum bit, or qubit, has a state that is a combination of both:

EQ: |ψ⟩ = α|0⟩ + β|1⟩,     with |α|² + |β|² = 1.

The complex numbers α and β are called amplitudes. When the qubit is measured the result is 0 with probability |α|² and 1 with probability |β|², and the state collapses to the measured value. A register of n qubits has 2^n amplitudes, one for each n-bit string. This exponential number of amplitudes is the source of both the power of quantum computing and the difficulty of simulating it on a classical computer: each additional qubit doubles the memory required.

#### Quantum Gates

Quantum computation proceeds by applying gates, which are reversible operations on the amplitudes. The gates used in this project are:

- **Hadamard (H).** Turns |0⟩ into an equal superposition of |0⟩ and |1⟩. Applying H to every qubit of a register in the all-zero state produces an equal superposition of all 2^n bit strings.
- **RX(θ).** A rotation about the X axis. It mixes the amplitudes of |0⟩ and |1⟩ and is used in the QAOA mixer.
- **RZ(θ).** A rotation about the Z axis. It changes the relative phase between |0⟩ and |1⟩.
- **RZZ(θ).** A two-qubit gate that applies a phase depending on whether the two qubits are equal or different. It implements the pairwise terms of the cost function.

#### Measurement

At the end of a circuit every qubit is measured, giving one bit string. Repeating the circuit many times (each repetition is called a shot) gives a sample of bit strings distributed according to the squared amplitudes. A quantum optimisation algorithm succeeds if good solutions have high probability in this distribution.

#### Simulation

A state-vector simulator stores all 2^n amplitudes in memory and applies each gate as a matrix operation. It is exact and free of the noise of real devices, but limited to roughly 20 to 30 qubits on ordinary hardware. All quantum results in this report come from such a simulator.


### 2.3.4 Quantum Algorithms That Threaten Cryptography


#### Shor's Algorithm

Shor's algorithm factors an integer n by reducing the problem to period finding. For a randomly chosen integer a, the function f(x) = a^x mod n is periodic. If its period r is even, then a^(r/2) - 1 and a^(r/2) + 1 share non-trivial factors with n, which are found with the Euclidean algorithm. Finding the period is hard classically, but a quantum computer can evaluate f on a superposition of all inputs and apply the quantum Fourier transform, which concentrates the amplitude on values from which r can be read. The same method computes discrete logarithms, including on elliptic curves.

The running time is polynomial in the number of bits of n. The practical consequences are:

- RSA, DSA, Diffie-Hellman, ECDH, ECDSA, Ed25519 and X25519 are all broken.
- Larger keys do not help, because the attack cost grows only polynomially while the cost to legitimate users also grows.
- Elliptic-curve keys, being shorter, require fewer qubits to attack than RSA keys of the same classical strength.

#### Grover's Algorithm

Grover's algorithm finds a marked item among N unsorted items using about √N queries, where a classical search needs about N/2. For a symmetric key of k bits, N = 2^k and the search takes about 2^(k/2) steps. The effect on common primitives is shown in Table 2.3. The defence is to double the key length.

TABLE: Table 2.3: Effect of quantum algorithms on common cryptographic algorithms
| Algorithm | Type | Classical security (bits) | Quantum attack | Status |
|---|---|---|---|---|
| RSA-2048 | Public key | 112 | Shor | Broken |
| RSA-3072 | Public key | 128 | Shor | Broken |
| ECDH / ECDSA P-256 | Public key | 128 | Shor | Broken |
| X25519 / Ed25519 | Public key | 128 | Shor | Broken |
| Diffie-Hellman, DSA | Public key | 112 to 128 | Shor | Broken |
| AES-128 | Symmetric | 128 | Grover | Weakened to about 64 |
| AES-256 | Symmetric | 256 | Grover | Safe (about 128) |
| SHA-256 | Hash | 256 (preimage) | Grover | Safe |
| MD5, SHA-1 | Hash | Broken classically | - | Must be replaced regardless |
| ML-KEM, ML-DSA | Lattice-based | 128 to 256 | None known | Safe |
| SLH-DSA | Hash-based | 128 to 256 | None known | Safe |

#### Harvest Now, Decrypt Later and Mosca's Inequality

Because key exchange protects data in transit, an adversary who records a session today can decrypt it later by attacking the recorded key exchange with a future quantum computer. Mosca's inequality, illustrated in Figure 2.1, states that data is at risk if the time x for which it must stay secret plus the time y needed to migrate exceeds the time z until a quantum computer is available. The inequality shows why confidentiality (encryption and key exchange) is more urgent than authenticity (signatures): a signature only needs to resist forgery at the moment it is verified.

![Figure 2.1: Mosca's inequality: data is exposed if x + y is greater than z](mosca.png){width=5.2}


### 2.3.5 Post-Quantum Cryptography


#### Lattice Problems

A lattice is a regular grid of points in a high-dimensional space. Several problems on lattices, such as finding the shortest non-zero vector, are believed to be hard even for quantum computers. The Learning With Errors (LWE) problem turns this hardness into a form convenient for cryptography: given many linear equations in a secret vector s, each perturbed by a small random error, recover s. Without the errors the system could be solved by Gaussian elimination; with them, the problem is as hard as worst-case lattice problems. ML-KEM and ML-DSA use Module-LWE, a structured variant in which the entries are polynomials, which makes keys smaller and arithmetic faster.

#### ML-KEM (FIPS 203)

ML-KEM is a key-encapsulation mechanism (KEM). A KEM has three operations:

- **KeyGen()** produces a public encapsulation key and a private decapsulation key.
- **Encaps(public key)** produces a shared secret and a ciphertext.
- **Decaps(private key, ciphertext)** recovers the same shared secret.

The sender calls Encaps with the receiver's public key, sends the ciphertext, and both sides now hold the same 32-byte secret. This single interface replaces both RSA key transport and Diffie-Hellman key agreement, which is why the recommender maps both to ML-KEM. The parameter sets are shown in Table 2.4.

TABLE: Table 2.4: ML-KEM parameter sets
| Parameter set | NIST category | Public key (bytes) | Ciphertext (bytes) | Shared secret (bytes) |
|---|---|---|---|---|
| ML-KEM-512 | 1 | 800 | 768 | 32 |
| ML-KEM-768 | 3 | 1184 | 1088 | 32 |
| ML-KEM-1024 | 5 | 1568 | 1568 | 32 |

#### ML-DSA (FIPS 204)

ML-DSA is a lattice-based digital signature algorithm built with the Fiat-Shamir with aborts technique. It has the same interface as classical signature schemes: key generation, signing and verification. Signing may internally retry several times before producing a signature that leaks no information about the key, which is why signing time varies. Parameter sets are shown in Table 2.5.

TABLE: Table 2.5: ML-DSA parameter sets
| Parameter set | NIST category | Public key (bytes) | Signature (bytes) |
|---|---|---|---|
| ML-DSA-44 | 2 | 1312 | 2420 |
| ML-DSA-65 | 3 | 1952 | 3309 |
| ML-DSA-87 | 5 | 2592 | 4627 |

#### SLH-DSA (FIPS 205)

SLH-DSA is a stateless hash-based signature scheme. Its security rests only on the properties of a hash function, with no reliance on lattice assumptions, so it serves as a conservative fallback in case a weakness is found in lattice schemes. Public keys are very small (32 bytes at the lowest category), but signatures are large (from about 7,900 to nearly 50,000 bytes depending on the parameter set) and signing is slow. It is best suited to signatures that are created rarely and must be trusted for a long time, such as root certificates and firmware signing keys.

#### Hybrid Schemes and Crypto-Agility

During the transition many deployments combine a classical and a post-quantum algorithm, for example X25519 together with ML-KEM-768, so that the connection remains secure as long as either algorithm holds. This is called hybrid mode. Crypto-agility is the property of a system that allows its cryptographic algorithms to be replaced without redesigning the system. The sample application in this project illustrates the idea: its transfer logic calls a small set of functions (generate identity, establish key, seal, sign) and is unchanged when the algorithms behind those functions are replaced.


### 2.3.6 Combinatorial Optimisation and QUBO


#### Combinatorial Optimisation

A combinatorial optimisation problem asks for the best element of a finite but very large set of candidates. Assigning n components to P phases is such a problem: there are P^n assignments. For most problems of this kind no algorithm is known that finds the optimum in time polynomial in n, so in practice they are solved by enumeration when small and by heuristics when large.

#### The QUBO Model

A Quadratic Unconstrained Binary Optimisation problem is defined by a square matrix Q and asks for the binary vector x that minimises

EQ: E(x) = Σᵢ Qᵢᵢ xᵢ + Σᵢ<ⱼ Qᵢⱼ xᵢ xⱼ + c.

The diagonal entries are the cost of setting each variable to 1, the off-diagonal entries are the cost incurred when two variables are both 1, and c is a constant. The value E(x) is called the energy, by analogy with physics. Because each variable is 0 or 1, x² = x, which allows squared sums to be expanded into this form.

#### Constraints as Penalties

A QUBO has no constraints. A constraint is imposed by adding a penalty term that is zero when the constraint holds and positive otherwise, multiplied by a weight A. For example, the requirement that exactly one of the variables x₁, …, x_P equals 1 (a one-hot constraint) is expressed by

EQ: A (1 - x₁ - x₂ - … - x_P)².

The term is zero when exactly one variable is 1 and at least A otherwise. If A is larger than any saving that the objective could offer for breaking the constraint, the minimum of the whole expression satisfies the constraint. Choosing A is a practical difficulty: too small and the minimum may be invalid, too large and the valid solutions become hard to tell apart numerically. Chapter 5 derives a bound for the migration problem.

#### The Ising Model

Quantum algorithms work with spin variables z that take the values +1 and -1 instead of binary variables. Substituting x = (1 - z)/2 converts a QUBO into an Ising model:

EQ: E(z) = Σᵢ hᵢ zᵢ + Σᵢ<ⱼ Jᵢⱼ zᵢ zⱼ + const.

Replacing each zᵢ by the Pauli-Z operator acting on qubit i gives the cost Hamiltonian H_C, a diagonal operator whose value on each computational basis state is the energy of the corresponding bit string. Minimising the QUBO is the same as finding the lowest-energy state of H_C.


### 2.3.7 Classical Solvers


#### Exact Enumeration

The simplest method evaluates every candidate and keeps the best. It is guaranteed to find the optimum and is used in this project as the reference against which the other solvers are judged. Its cost, P^n evaluations, limits it to about ten components for three phases.

#### Greedy Heuristics

A greedy algorithm builds a solution one decision at a time, each time making the choice that looks best at that moment and never revising it. Greedy methods are fast and simple and represent how a person would plan by hand, but they can produce poor solutions when early choices constrain later ones.

#### Simulated Annealing

Simulated annealing explores the space of solutions by a random walk that is biased towards lower energy. At each step one bit is flipped. If the energy decreases, the move is accepted. If it increases by ΔE, the move is accepted with probability

EQ: P(accept) = exp(-ΔE / T),

where T is the temperature. At high temperature almost every move is accepted and the search roams freely; as T is lowered according to a cooling schedule the search settles into a low-energy region. Accepting some uphill moves is what allows the method to escape local minima in which a pure descent would be trapped. The search is repeated from several random starting points and the best result is kept.


### 2.3.8 The Quantum Approximate Optimization Algorithm


#### Structure

QAOA is a hybrid algorithm: a quantum computer prepares and measures a parameterised state, and a classical computer adjusts the parameters. For a problem on N qubits with cost Hamiltonian H_C, the algorithm with p layers prepares the state

EQ: |γ, β⟩ = U_M(β_p) U_C(γ_p) … U_M(β₁) U_C(γ₁) H^⊗N |0…0⟩,

where

EQ: U_C(γ) = exp(-i γ H_C)     and     U_M(β) = exp(-i β Σⱼ Xⱼ).

The steps are as follows.

1. **Initial state.** A Hadamard gate on every qubit creates an equal superposition of all 2^N bit strings. Every candidate solution, valid or not, has the same probability.
2. **Cost layer.** U_C(γ) multiplies the amplitude of each bit string by a phase proportional to its energy. It is implemented with RZ gates for the linear terms and RZZ gates for the pairwise terms. On its own it changes no probabilities.
3. **Mixer layer.** U_M(β) applies an RX rotation to every qubit. It causes amplitudes to interfere, and because of the phases set by the cost layer, the interference increases the probability of low-energy strings and decreases that of high-energy ones.
4. **Repeat.** Steps 2 and 3 are applied p times with different angles.
5. **Measure and optimise.** The expected energy of the final state is evaluated and passed to a classical optimiser, which proposes new angles. The loop continues until the expected energy stops improving.
6. **Sample.** The circuit with the best angles is measured many times and the lowest-energy bit string observed is returned.

Figure 2.2 shows the circuit for a very small instance of the migration problem with four qubits and one layer.

![Figure 2.2: QAOA circuit for a four-qubit migration instance with one layer](qaoa_circuit.png){width=5.7}

#### Performance Measures

Three quantities are used in this report to describe how well QAOA performs.

- **Approximation ratio.** With E_min and E_max the lowest and highest energies over all bit strings and ⟨E⟩ the expected energy of the QAOA state, the ratio is (E_max - ⟨E⟩) / (E_max - E_min). It is 1 if every measurement returns an optimal string.
- **Probability of the optimum.** The total probability, in a single measurement, of obtaining a bit string of minimum energy.
- **Amplification.** The probability of the optimum divided by its probability under uniform random sampling, which is the number of optimal strings divided by 2^N. It measures how much the algorithm has concentrated probability on the answer.

#### Parameter Optimisation

The angles are optimised with COBYLA, a method that needs only function values and no derivatives. The energy landscape of QAOA contains many local optima, so the result depends on the starting point. Two strategies are used in this project. A linear ramp, in which γ increases and β decreases across the layers, is a good general starting point because it resembles a discretised adiabatic evolution. The interpolation strategy of Zhou and co-authors builds the starting point for p + 1 layers from the optimal angles of p layers, so that adding a layer starts from a state at least as good as the previous one.

#### Limitations

QAOA has known limitations that are relevant to interpreting the results of this project.

- With penalty-based constraints most of the 2^N bit strings are invalid, and the algorithm must concentrate probability on a very small valid subspace.
- The probability of measuring the exact optimum generally falls as the problem grows, so many shots are needed.
- On real hardware, noise reduces the quality of the state further, and circuits with many two-qubit gates may exceed the coherence time of the device.
- On a simulator, time and memory grow exponentially with the number of qubits.

No demonstration exists of QAOA outperforming the best classical methods on a problem of practical size. The purpose of including it here is to establish how it behaves on a new problem class and to provide a formulation that is ready for hardware as it improves.


### 2.3.9 Static Program Analysis


#### Abstract Syntax Trees

A parser converts source text into an abstract syntax tree (AST), a tree whose nodes are the constructs of the language: modules, function definitions, assignments, calls, attribute accesses, names and constants. Comments do not appear in the tree, and a string literal is a single constant node whose contents are not interpreted as code. Analysing the tree instead of the text therefore removes two major sources of false matches.

For example, the statement

```
key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
```

is represented as an assignment whose value is a Call node. The function of the call is an Attribute node (`generate_private_key`) whose value is a Name node (`rsa`), and the call has two keyword arguments whose values are Constant nodes. The scanner reads the key size directly from the constant.

#### Name Resolution

In Python the same function can be reached under different names depending on how it was imported:

```
import hashlib                    ->  hashlib.md5(data)
import hashlib as h               ->  h.md5(data)
from hashlib import md5           ->  md5(data)
from hashlib import md5 as weak   ->  weak(data)
```

To recognise all four as the same function, an analyser records, for every import statement, the mapping from the local name to the fully qualified name, and replaces the first part of each dotted reference with its qualified form before matching against rules. This is the technique used by the scanner.

#### Dependency Graphs

The import statements of a project also define a graph in which each module is a node and an edge from A to B means that A imports B. If B is reachable from A through a chain of imports, A depends on B. The transitive closure of the graph gives all such dependencies, and its transitive reduction removes edges that are implied by longer chains, leaving only the direct dependencies. These graph operations are used to derive the ordering constraints of the migration plan.


## 2.4 Requirements Specification


### 2.4.1 Functional Requirements

TABLE: Table 2.6: Functional requirements
| ID | Requirement |
|---|---|
| FR-1 | The system shall accept a project as a built-in sample, a public GitHub repository URL, a zip archive, or a folder on the local computer. |
| FR-2 | The system shall parse every Python source file in the project and identify calls to cryptographic functions of the supported libraries. |
| FR-3 | The system shall record for each finding the file, line number, algorithm, purpose, key size where it is written literally, and the source line. |
| FR-4 | The system shall read PEM certificates and key files and report the public-key algorithm and key size. |
| FR-5 | The system shall read `requirements.txt` files and report cryptographic libraries that lack post-quantum support. |
| FR-6 | The system shall classify every algorithm as broken by Shor's algorithm, weakened by Grover's algorithm, weak against classical attack, or quantum-safe. |
| FR-7 | The system shall group findings into components, one per module, and compute a risk score from 0 to 100 for each. |
| FR-8 | The system shall derive dependencies between components from the import statements of the project. |
| FR-9 | The system shall allow the user to change the sensitivity and exposure of each component and shall recompute all results. |
| FR-10 | The system shall recommend a replacement and its standard for every vulnerable finding and state the reason. |
| FR-11 | The system shall formulate the assignment of components to migration phases as a QUBO problem. |
| FR-12 | The system shall solve the QUBO by exact enumeration, a greedy heuristic and simulated annealing, and select the lowest-energy valid plan. |
| FR-13 | The system shall solve the QUBO by QAOA on a simulator when requested and when the problem needs at most 20 qubits. |
| FR-14 | The system shall inform the user when a problem is too large for the simulator and continue with the classical solvers. |
| FR-15 | The system shall display the plan by phase with the risk and effort of each component. |
| FR-16 | The system shall compare the solvers on energy, validity and time. |
| FR-17 | The system shall measure the speed and sizes of classical and post-quantum algorithms and of the sample application before and after migration. |
| FR-18 | The system shall explain each result in plain language generated from the actual data. |
| FR-19 | The system shall provide a glossary of technical terms. |
| FR-20 | The system shall export the inventory, replacements and plan as CSV files and the full analysis as an HTML report. |

### 2.4.2 Non-Functional Requirements

TABLE: Table 2.7: Non-functional requirements
| ID | Category | Requirement |
|---|---|---|
| NFR-1 | Usability | A first-time user shall be able to complete an analysis of the sample project without documentation. |
| NFR-2 | Performance | Scanning a project of up to 200 Python files shall take less than five seconds. |
| NFR-3 | Performance | The classical plan for up to 40 components shall be produced in less than five seconds. |
| NFR-4 | Performance | A QAOA run of up to 15 qubits shall complete in less than one minute. |
| NFR-5 | Reliability | A file that cannot be parsed shall be reported and skipped without stopping the analysis. |
| NFR-6 | Security | Nothing from an analysed project shall be executed. Downloads shall be restricted to github.com. Archives shall be extracted only inside a temporary folder. Text from a project shall be escaped before display. |
| NFR-7 | Portability | The system shall run on Windows, Linux and macOS with Python 3.11 or later, without a compiler. |
| NFR-8 | Offline use | After installation the system shall work without internet access, except for the GitHub option. |
| NFR-9 | Maintainability | Each module shall have a single responsibility and its own automated tests. |
| NFR-10 | Reproducibility | All experimental tables and figures shall be regenerated by a single script. |
| NFR-11 | Transparency | Risk and effort formulas and recommendation rules shall be documented and simple enough to verify by hand. |

### 2.4.3 User Characteristics

Three kinds of user are anticipated.

- **Security analysts and developers**, who want to know where vulnerable cryptography is in a code base and what to do about it. They use the inventory, the replacement list and the plan.
- **Project managers**, who want a phased schedule and an estimate of effort. They use the plan and the summary report.
- **Students and examiners**, who want to understand the approach. They use the explanations, the glossary and the solver comparison.

### 2.4.4 Assumptions and Dependencies

- The project to be analysed is written in Python and uses one or more of the supported cryptographic libraries.
- Algorithms are selected in the source code through direct calls; algorithms chosen at run time from configuration are not visible to static analysis.
- Dependencies between components are adequately represented by import relationships.
- The risk and effort models are heuristic estimates intended for relative comparison, not absolute measurements.


## 2.5 Process Model


The project followed an incremental process. The system was divided into increments, each of which delivered a working, tested part of the pipeline.

1. **Increment 1: core analysis.** Knowledge base, scanner, risk scorer and recommender, verified on hand-written test files.
2. **Increment 2: optimisation.** QUBO builder and the four solvers, verified by comparing the solvers with each other and with brute-force enumeration.
3. **Increment 3: evidence.** The sample application in two versions and the benchmark module.
4. **Increment 4: presentation.** The pipeline module, the dashboard, the GitHub download module, and later the redesign of the dashboard as a guided sequence with explanations.
5. **Increment 5: evaluation.** The experiment script, the extended experiments and the documentation.

An incremental model was chosen because the later parts depend on the outputs of the earlier ones, and because it allowed each part to be demonstrated at project reviews as it was completed. Feedback from the reviews was incorporated in later increments; the guided dashboard, the GitHub input and the plain-language explanations were all added in response to such feedback.


# 3. SYSTEM SPECIFICATION

## 3.1 Hardware Requirements

The system is implemented entirely in software and runs on an ordinary laptop or desktop computer. No quantum hardware is required, because the quantum algorithm is executed on a simulator. The amount of memory determines the largest problem the quantum simulator can handle: simulating n qubits requires storing 2^n complex numbers, so 20 qubits need about 16 MB and are well within the capacity of any modern machine.

TABLE: Table 3.1: Hardware requirements
| Item | Minimum | Recommended |
|---|---|---|
| Processor | Dual-core, 2 GHz | Quad-core or better |
| Memory (RAM) | 4 GB | 8 GB |
| Disk space | 1 GB free | 2 GB free |
| Display | 1280 x 720 | 1920 x 1080 |
| Network | Needed only for installation and for the GitHub option | Broadband |

The experiments reported in Chapter 8 were run on a laptop with an AMD Ryzen 5 5500U processor.

## 3.2 Software Requirements

All the software used is open source and free of charge. The libraries are installed automatically from the file `requirements.txt` by the setup script.

TABLE: Table 3.2: Software requirements
| Item | Requirement |
|---|---|
| Operating system | Windows 10 or 11, Linux, or macOS |
| Programming language | Python 3.11 or later |
| Cryptography | `cryptography` 48 or later (provides ML-KEM and ML-DSA), `slh-dsa` |
| Quantum computing | Qiskit 2.0 or later |
| Numerical libraries | NumPy 2.0, SciPy 1.13, pandas 2.2, NetworkX 3.3 or later |
| User interface | Streamlit 1.50 or later, Plotly 5.24 or later |
| Plotting | Matplotlib 3.9 or later |
| Testing | pytest 8 or later |
| Editor | Visual Studio Code (any recent version) |
| Web browser | A current version of Chrome, Edge or Firefox |


# 4. SOFTWARE DESCRIPTION

## 4.1 Python

Python is the programming language in which the entire project is written. It was chosen for four reasons.

- **It is the language being analysed.** The system scans Python source code, and Python's own standard library contains the `ast` module, which is the most reliable parser for Python programs.
- **The required libraries exist for it.** The post-quantum algorithms, the quantum computing toolkit, the numerical routines and the web framework used in this project are all available as Python packages.
- **No compiler is needed.** Every library used is distributed as a prebuilt package, so the system installs on Windows with a single command.
- **Readability.** Python code is compact and close to pseudocode, which matters in a project whose logic has to be explained and verified.

Python is an interpreted, dynamically typed, general-purpose language with automatic memory management. The project uses several of its standard-library modules directly: `ast` for parsing, `dataclasses` for the data records, `itertools` for enumeration in the exact solver, `zipfile` and `urllib` for downloading and unpacking repositories, `pathlib` for file handling and `statistics` for the benchmark medians.

## 4.2 Visual Studio Code (VS Code)

Visual Studio Code is a free source-code editor from Microsoft and is the editor recommended for working with this project. Its features relevant to the project are the following.

- **Python extension.** Provides syntax highlighting, code completion, error checking and navigation between the modules of the project.
- **Integrated terminal.** The setup script, the dashboard, the tests and the experiment script can all be started from the terminal inside the editor.
- **Test explorer.** The pytest test cases are discovered automatically and can be run and inspected individually.
- **Debugger.** Breakpoints can be set in any module, which is useful for following the scanner as it walks a syntax tree or a solver as it searches.
- **Source control.** The built-in Git support shows changes and history.

## 4.3 Tools and Python Libraries Used

### Cryptography library

The `cryptography` package is the standard cryptographic library for Python. It is used for every cryptographic operation in the project: RSA, elliptic-curve key exchange and signatures, AES in Galois/Counter Mode, the hash functions, the HKDF key-derivation function and the parsing of X.509 certificates. From version 48 it also provides the post-quantum algorithms ML-KEM and ML-DSA through OpenSSL. Using one library for both classical and post-quantum algorithms makes the before-and-after comparison fair, because both are implemented by the same underlying native code. The `slh-dsa` package supplies the third standard, SLH-DSA, for the benchmark.

### Qiskit

Qiskit is an open-source software development kit for quantum computing [30]. It is used to construct the QAOA circuit from Hadamard, RX, RZ and RZZ gates with symbolic parameters, and to simulate the circuit exactly with its state-vector class. A circuit written with Qiskit can also be sent to real quantum hardware, which leaves that path open for future work.

### NumPy

NumPy [40] provides the array type and the linear-algebra routines used throughout the optimisation part of the project: the QUBO matrix, the evaluation of the energy of many candidate plans in one operation, and the fast simulation of the QAOA state.

### SciPy

SciPy [41] provides the COBYLA optimiser, a derivative-free method that tunes the rotation angles of the QAOA circuit to minimise the expected energy.

### NetworkX

NetworkX [42] is a library for graphs. It is used to build the import graph of a project and to compute which modules are reachable from which (the transitive closure) and which dependencies are direct (the transitive reduction).

### pandas

pandas provides the table type used to prepare the inventory, the plan and the experimental results for display and for export as CSV files.

### Streamlit

Streamlit is a framework that turns a Python script into an interactive web application. The whole dashboard, including the guided sequence of steps, the forms, the tables and the downloads, is written with it, so that the project remains in a single language.

### Plotly and Matplotlib

Plotly draws the interactive charts in the dashboard. Matplotlib draws the static figures used in this report and in the research paper.

### pytest

pytest is the testing framework. The 55 automated test cases of the project are written for it and run with a single command.

TABLE: Table 4.1: Versions of the software used during development
| Software | Version | Purpose |
|---|---|---|
| Python | 3.13 | Implementation language |
| cryptography | 50.0 | Classical and post-quantum cryptography, certificate parsing |
| slh-dsa | 0.2 | SLH-DSA signatures |
| Qiskit | 2.5 | Quantum circuits and simulation |
| NumPy | 2.5 | Arrays and linear algebra |
| SciPy | 1.18 | COBYLA optimiser |
| NetworkX | 3.7 | Graph algorithms |
| pandas | 3.0 | Tables |
| Streamlit | 1.65 | Web dashboard |
| Plotly | 7.1 | Interactive charts |
| Matplotlib | 3.11 | Figures |
| pytest | 9.1 | Automated testing |


# 5. SYSTEM DESIGN

System design defines the architecture, the modules, the data they exchange and the way they interact, so that the requirements of Chapter 2 are met. This chapter first presents the UML diagrams of the system, and then the architecture, the design of each module, the mathematical formulation of the planning problem with its proof of correctness, and the design of the user interface.


## 5.1 Use Case Diagram


Figure 5.1 shows the use cases. There is one primary actor, the analyst, and one secondary actor, GitHub, which takes part only in the "choose project" use case.

![Figure 5.1: Use case diagram](usecase.png){width=5.4}

TABLE: Table 5.1: Use case descriptions
| Use case | Description | Precondition | Result |
|---|---|---|---|
| Choose project | The analyst selects the sample, pastes a GitHub link, uploads a zip or enters a folder | Dashboard is running | A project is ready for analysis |
| Scan cryptography | The system builds the inventory and shows the readiness score | A project is chosen | Inventory displayed |
| Review risk scores | The analyst views risk per module and the dependency map | Scan completed | Risk understood |
| Edit sensitivity / exposure | The analyst corrects the context of a module | Scan completed | All later results recomputed |
| View replacements | The system lists the replacement for each finding | Scan completed | Replacement list displayed |
| Generate migration plan | The system builds and solves the QUBO with the classical solvers | Vulnerable modules exist | Phased plan displayed |
| Run QAOA on simulator | The analyst starts the quantum solver | Plan exists and at most 20 qubits needed | QAOA result added to the comparison |
| Compare before and after | The system scans and times the two versions of the sample application | None | Security and performance comparison |
| Download report | The analyst exports the full analysis | Scan completed | HTML report saved |


## 5.2 ER Diagram


The system does not use a database; all data is held in memory while a project is analysed. The Entity Relationship diagram in Figure 5.2 therefore shows the logical data model: the entities the system works with and how they are related.

![Figure 5.2: ER diagram of the data handled by the system](er.png){width=5.6}

- A **Project** is the code base being analysed. It contains many **Source Files**.
- A source file contains zero or more **Findings**. A finding is one use of a cryptographic algorithm and records the line, the algorithm, the purpose and the key size.
- Each finding refers to one **Algorithm** in the knowledge base, which gives its threat category and vulnerability.
- A source file with at least one finding becomes a **Component**, which carries the sensitivity, exposure, risk and effort. A component may depend on other components.
- Each vulnerable finding receives one **Recommendation**, which names the replacement and the standard.
- A **Migration Plan** assigns every vulnerable component to one **Phase**. A plan is produced by one **Solver** and has an energy.


## 5.3 Flow Diagram


### 5.3.1 Context Diagram

Figure 5.3 shows the system as a single process with its external entities. The user supplies a project and settings and receives the inventory, risk scores, plan and report. Project files are read from the local machine, and for the GitHub option a source archive is requested from GitHub.

![Figure 5.3: Level 0 data flow diagram (context diagram)](dfd0.png){width=5.3}

### 5.3.2 Level 1 Diagram

Figure 5.4 decomposes the system into seven processes. Process 1.0 scans the project and writes the crypto inventory (D1). Process 2.0 groups the findings into components and computes risk, effort and dependencies. Process 3.0 selects replacements. Process 4.0 builds the QUBO matrix from the risk, effort and dependency data. Process 5.0 solves the QUBO and stores the plans in the results store (D3). Process 6.0 measures algorithms independently and stores timings. Process 7.0 reads the inventory and the results and produces the explanations and the report for the user.

![Figure 5.4: Level 1 data flow diagram](dfd1.png){width=5.6}


### 5.3.3 Activity Flow


Figure 5.5 shows the flow of activities, including the one decision point in the pipeline: QAOA runs only if the user requests it and the problem needs no more than 20 qubits.

![Figure 5.5: Activity diagram of the analysis](activity.png){width=4.3}


## 5.4 Sequence Diagram


Figure 5.6 shows the order of calls for a complete analysis. When the user chooses a project, the dashboard calls the pipeline's `analyze` function, which calls the scanner, the risk scorer and the recommender in turn and returns an Analysis. When the user reaches the Plan step, the dashboard calls `plan`, which builds the QUBO and runs the classical solvers. QAOA is called separately, and only when the user asks for it, because it takes much longer.

![Figure 5.6: Sequence diagram for a complete analysis](sequence.png){width=5.7}


## 5.5 Class Diagram


Figure 5.7 shows the data classes. A ScanResult contains many Finding records. Findings are grouped into Component records, each of which also holds its dependencies, context values, risk and effort. A Recommendation refers to one Finding. A MigrationQubo is built from the components and is solved to give one SolveResult per solver. An Analysis object holds all of these for one project and is what the pipeline returns to the dashboard.

![Figure 5.7: Class diagram of the data model](classdiagram.png){width=5.6}


## 5.6 System Architecture


The system has a layered architecture, shown in Figure 5.8.

![Figure 5.8: Layered architecture of the system](architecture.png){width=5.5}

**Presentation layer.** The Streamlit dashboard is the only part the user interacts with. It contains no analysis logic; it calls the pipeline and displays what is returned. Three files make up this layer: the application (`app.py`), the visual components and stylesheet (`ui.py`), and the plain-language explanations and glossary (`explain.py`).

**Analysis layer.** The scanner produces the inventory, the risk scorer turns it into scored components with dependencies, and the recommender attaches a replacement to each vulnerable finding.

**Optimisation layer.** The QUBO builder encodes the planning problem as a matrix, the solvers minimise it, and the result is decoded into a phased plan.

**Support modules.** The knowledge base holds what is known about each algorithm and is consulted by the scanner, the risk scorer and the recommender. The benchmark module measures algorithms and the sample application. The fetch module downloads GitHub repositories. The pipeline module calls the stages in order.

TABLE: Table 5.2: Modules of the system and their responsibilities
| Module | File | Responsibility |
|---|---|---|
| Knowledge base | qsmf/knowledge.py | Threat category, vulnerability, usage weights and effort weights |
| Data models | qsmf/models.py | Finding, Component, Recommendation and ScanResult records |
| Scanner | qsmf/scanner.py | Cryptographic inventory from code, certificates and dependencies |
| Risk scorer | qsmf/risk.py | Components, dependencies, risk and effort, readiness score |
| Recommender | qsmf/recommender.py | Replacement for each vulnerable finding |
| QUBO builder | qsmf/qubo.py | QUBO matrix, encoding and decoding of plans |
| Solvers | qsmf/solvers.py | Exact, greedy, simulated annealing and QAOA |
| Pipeline | qsmf/pipeline.py | Runs the stages in order |
| Benchmark | qsmf/benchmark.py | Timing and size measurements |
| Fetch | qsmf/fetch.py | Safe download of GitHub repositories |
| Dashboard | dashboard/app.py, ui.py, explain.py | Guided user interface |
| Sample application | sample_app/legacy, sample_app/migrated | Case study before and after migration |
| Experiments | experiments/run_experiments.py | Regenerates all results |


### 5.6.1 Design Goals


The design was guided by the following goals.

- **Separation of concerns.** Each module has one responsibility and communicates with the others through a small number of plain data records. A module can be understood, tested and replaced on its own.
- **Language independence after the scan.** Only the scanner knows about Python syntax. Everything downstream works on the inventory, so support for another language requires only another scanner.
- **Explainability.** Every number shown to the user comes from a formula or rule simple enough to be checked by hand.
- **Graceful limits.** When a problem exceeds what a solver can handle, the system says so and continues with the solvers that can.
- **No execution of analysed code.** The system reads projects; it never imports or runs them.
- **Reproducibility.** Random choices are seeded, and every experiment can be regenerated by a script.


## 5.7 Design of the Scanner


### 5.7.1 Inputs and Outputs

The scanner takes the path of a folder and returns a ScanResult containing the list of findings, the number of files scanned, the list of files that could not be read with the reason, and a map from each Python file to the project files it imports.

### 5.7.2 Rule Tables

Detection is driven by tables and not by code, so that support for a new library is added by adding entries.

- **Call rules** map the fully qualified name of a function or class to an algorithm and a usage. For example `cryptography.hazmat.primitives.asymmetric.rsa.generate_private_key` maps to (RSA, key generation), and `hashlib.md5` maps to (MD5, hash). The table has entries for classical public-key algorithms, hashes, symmetric ciphers and the post-quantum algorithms, so that migrated code is recognised as safe.
- **Attribute rules** cover constants that are referenced but not called, such as `ssl.PROTOCOL_TLSv1`.
- **JWT rules** map the algorithm names used in JSON Web Tokens (RS256, PS256, ES256 and so on) to RSA and ECDSA.
- **Dependency rules** list cryptographic libraries and, where applicable, the first version that supports post-quantum algorithms.

### 5.7.3 Algorithm

```
for each Python file in the project (excluding virtual environments and test code):
    parse the file into a syntax tree; on failure record it as skipped and continue
    walk the tree:
        on an import statement: record local name -> qualified name
        on a call:    resolve the called name; if it is in the call rules, record a finding
                      and read the key size from the arguments
        on an attribute reference: if it is in the attribute rules, record a finding
    resolve the file's imports to other files of the project
for each certificate or key file: load it and record the public-key algorithm and size
for each requirements file: record libraries listed in the dependency rules
```

### 5.7.4 Design Decisions

- **Test code is excluded.** Files in `tests` folders and files named `test_*.py` are not part of the shipped system and would distort the plan.
- **Duplicates on one line are merged.** An expression such as `OAEP(mgf=MGF1(SHA1()), algorithm=SHA1())` mentions SHA-1 twice; it is reported once.
- **Unreadable files do not stop the scan.** They are listed with the reason, in accordance with requirement NFR-5.
- **Key files are parsed, not pattern-matched.** The public-key type is read from the decoded key, so the result does not depend on the file name.


## 5.8 Design of the Risk Model


### 5.8.1 Components

A component is one Python module that contains at least one cryptographic finding. The module was chosen as the unit because it is the smallest unit that a developer changes and tests as a whole.

### 5.8.2 Severity of a Finding

Each finding f has a severity between 0 and 1:

EQ: s_f = v(algorithm) × w(usage)

The vulnerability v is 1.0 for algorithms broken by Shor's algorithm, between 0.5 and 0.8 for classically weak algorithms, between 0.1 and 0.3 for symmetric keys weakened by Grover's algorithm, and 0 for quantum-safe algorithms. The usage weight w reflects the harvest-now-decrypt-later argument of Section 2.3.4.

TABLE: Table 5.3: Usage weights and effort weights
| Usage | Weight w | Effort (person-days per usage) | Reason for the weight |
|---|---|---|---|
| Key exchange | 1.0 | 2.0 | Recorded sessions can be decrypted later |
| Encryption (key transport) | 1.0 | 2.0 | Recorded ciphertext can be decrypted later |
| Key generation | 0.9 | 1.0 | Keys feed encryption or signing |
| Signature | 0.8 | 1.5 | Forgery requires the quantum computer to exist |
| Certificate | 0.8 | 1.0 | A signature with a long lifetime |
| Symmetric cipher | 0.7 | 0.5 | Weakened, fixed by a longer key |
| Hash | 0.6 | 0.5 | Classically weak, simple replacement |
| Protocol version | 0.6 | 1.0 | Configuration change |

### 5.8.3 Risk of a Component

The risk of a component combines its worst finding with the average of its findings, and scales the result by the component's context:

EQ: base = 0.7 × max(s_f) + 0.3 × mean(s_f)

EQ: context = 0.5 + 0.25 × σ + 0.25 × ε

EQ: Risk = 100 × base × context

Here σ is the sensitivity and ε the exposure of the component, each entered on a scale of 1 to 3 and mapped to 0, 0.5 and 1. The worst finding dominates because one broken key exchange is enough to expose a component, while the average prevents a component with many problems from being ranked equal to a component with one. The context factor ranges from 0.5 to 1.0, so that a component of low sensitivity and exposure still carries half of its base risk: its algorithms are still broken.

Sensitivity and exposure are estimated from the module's name (for example, names containing "key", "auth" or "token" are treated as sensitive, and names containing "api", "server" or "exchange" as exposed), can be supplied in an optional `qsmf.json` file placed in the project, and can be edited in the dashboard. This is the adaptive element of the framework: the same code yields a different plan when its context is different.

### 5.8.4 Effort and Readiness

The effort of migrating a component is estimated as one base day, plus the effort weight of each vulnerable usage from Table 5.3, plus half a day for each component that depends on it and must be retested. The readiness score of a project is 100 minus the mean risk of its components, so that a project with no vulnerable cryptography scores 100.

### 5.8.5 Dependencies

Component A depends on component B if B is reachable from A in the import graph, possibly through modules that contain no cryptography. The transitive reduction is then taken, so that only direct dependencies remain. If the dependency graph contains a cycle, the reduction is skipped and all the edges are kept; the planning model handles cycles by placing the modules concerned in the same phase.


## 5.9 Design of the Recommender


The recommender is a rule engine. Its rules are summarised in Table 5.4.

TABLE: Table 5.4: Recommendation rules
| Finding | Usage | Replacement | Standard |
|---|---|---|---|
| RSA-OAEP, RSA-PKCS1v15, ECDH, DH, X25519, X448 | Key exchange or encryption | ML-KEM-768; ML-KEM-1024 if sensitivity is high; hybrid with X25519 suggested if exposure is high | FIPS 203 |
| RSA-PSS, RSA-PKCS1v15, ECDSA, DSA, Ed25519, Ed448 | Signature | ML-DSA-65; ML-DSA-87 if sensitivity is high | FIPS 204 |
| RSA, ECC | Key generation | ML-KEM for encryption keys and ML-DSA for signing keys | FIPS 203 / 204 |
| RSA, ECC, DSA | Certificate | ML-DSA-65 certificate; SLH-DSA for long-lived roots | FIPS 204 / 205 |
| MD5, SHA-1 | Hash | SHA-256 or SHA3-256 | FIPS 180-4 / 202 |
| AES-128, AES-192, DES, 3DES, RC4, Blowfish | Symmetric | AES-256-GCM | FIPS 197 |
| SSLv3, TLS 1.0, TLS 1.1 | Protocol | TLS 1.3 with hybrid key exchange | RFC 8446 |

Each recommendation carries a reason composed of the explanation of the weakness from the knowledge base and the reason for the chosen parameter set.


## 5.10 QUBO Formulation of Migration Planning


This section presents the central design element of the project.

### 5.10.1 Decision Variables

Let there be n vulnerable components and P migration phases. For each component i and each phase p a binary variable is defined:

EQ: x[i,p] = 1 if component i is migrated in phase p, and 0 otherwise.

There are N = n × P variables, and in the quantum formulation each is one qubit. The variable for (i, p) is stored at position i × P + p of the bit vector. Figure 5.9 shows the encoding of the optimal plan for the case-study application: each row contains exactly one 1.

![Figure 5.9: Binary encoding of a plan: one variable per component and phase](plan_grid.png){width=4.3}

### 5.10.2 Inputs

- r_i: the risk of component i divided by the largest risk, so that 0 < r_i ≤ 1.
- e_i: the effort of component i divided by the total effort, so that the e_i sum to 1.
- D: the set of pairs (i, j) such that component i depends on component j.
- w_r, w_b: weights of the two objectives. A: the penalty weight.

### 5.10.3 Energy Function

The energy to be minimised is the sum of four terms.

**Risk term.** A component scheduled in phase p is charged its risk multiplied by p/(P - 1), which is 0 for the first phase and 1 for the last:

EQ: H_risk = (w_r / n) Σ_i Σ_p r_i (p / (P - 1)) x[i,p]

**Balance term.** The share of the total effort placed in each phase should be close to 1/P:

EQ: H_bal = w_b Σ_p ( Σ_i e_i x[i,p] - 1/P )²

**One-hot term.** Each component must be placed in exactly one phase:

EQ: H_one = A Σ_i ( 1 - Σ_p x[i,p] )²

**Dependency term.** If i depends on j, then i must not be in an earlier phase than j. Every combination in which i is in phase p and j is in a later phase q is penalised:

EQ: H_dep = A Σ_(i,j)∈D Σ_(p<q) x[i,p] x[j,q]

The first two terms are the objective; the last two are constraints. All four are at most quadratic in the variables, so their sum is a QUBO.

### 5.10.4 Why No Slack Variables Are Needed

The usual way to express a workload limit is a capacity constraint for each phase, "the effort in phase p must not exceed C". An inequality of this kind can be put into a QUBO only by adding slack variables, typically several per phase, each of which costs a qubit. The formulation above avoids this by replacing the limit with a target. Squaring the deviation from the equal share 1/P gives a term that contains only products of pairs of the existing variables. The number of qubits therefore remains exactly n × P. This matters because the number of qubits is the limiting resource both on simulators and on hardware.

### 5.10.5 Expansion to Matrix Form

Using x² = x for binary variables, each term is expanded into coefficients of single variables (the diagonal of Q), coefficients of pairs of variables (the off-diagonal of Q) and a constant.

- H_risk contributes (w_r / n) r_i p/(P - 1) to the diagonal entry of x[i,p].
- H_one expands to A (1 - Σ_p x[i,p] + 2 Σ_(p<q) x[i,p] x[i,q]) for each component: -A on each diagonal entry, +2A between each pair of phases of the same component, and a constant A.
- H_dep contributes +A between x[i,p] and x[j,q] for each dependency and each p < q.
- H_bal expands to w_b (e_i² - 2e_i/P) on the diagonal entry of x[i,p], 2 w_b e_i e_k between x[i,p] and x[k,p] for each pair of components in the same phase, and a constant w_b/P² per phase.

Figure 5.10 shows the resulting matrix for the case-study application. The bright blocks on the diagonal are the one-hot penalties within each component, and the off-diagonal blocks are the dependency penalties and the balance couplings.

![Figure 5.10: QUBO matrix of the case-study application (15 variables)](qubo_heatmap.png){width=5.0}

### 5.10.6 Choice of the Penalty Weight

**Proposition.** If A > w_r + w_b (1 - 1/P), then every bit string of minimum energy is a valid plan: it assigns each component exactly one phase and violates no dependency.

**Proof.** Consider first a valid plan. Its one-hot and dependency terms are zero. Since r_i ≤ 1 and p/(P - 1) ≤ 1, the risk term is at most w_r. Let L_p be the share of effort in phase p. The L_p are non-negative and sum to 1, so

EQ: Σ_p (L_p - 1/P)² = Σ_p L_p² - 1/P ≤ 1 - 1/P,

because the sum of squares of non-negative numbers that add up to 1 is at most 1. Hence the balance term is at most w_b (1 - 1/P), and the energy of every valid plan is at most w_r + w_b (1 - 1/P).

Now consider an invalid bit string. Either some component has zero or more than one phase, in which case its squared one-hot expression is at least 1, or some dependency is violated, in which case one product in the dependency term equals 1. In both cases the constraint terms contribute at least A. The risk and balance terms are never negative. So the energy of every invalid string is at least A.

If A > w_r + w_b (1 - 1/P), every invalid string has higher energy than every valid plan. A valid plan always exists, for example the plan that places every component in the same phase. Therefore the minimum is attained only at valid plans. ∎

The system uses A = max(2, w_r + w_b). With the default weights w_r = w_b = 1 and P = 3, the bound is 1.67 and A = 2. The proposition gives the smallest safe value; a much larger penalty would also be correct but would compress the differences between valid plans relative to the scale of the coefficients, which is known to make the problem harder for QAOA. Figure 5.11 shows the separation for the case-study application: all valid plans lie below the penalty value and all invalid bit strings lie above it.

![Figure 5.11: Energies of all 32,768 bit strings of the case-study instance](energy_hist.png){width=5.3}

### 5.10.7 Worked Example

For the case-study application the components, their risks and efforts are: key_exchange (86.6, 6.0), keystore (56.2, 5.5), envelope (64.3, 4.0), integrity (20.5, 2.5) and signing (60.0, 4.0). The total effort is 22 person-days. The optimal plan places key_exchange and keystore in phase 1, envelope and integrity in phase 2, and signing in phase 3.

*Risk term.* The normalised risks are 1.000, 0.649, 0.742, 0.237 and 0.693. Phase 1 components are charged 0, phase 2 components half their risk and phase 3 components their full risk:

EQ: H_risk = (1/5) (0 + 0 + 0.371 + 0.118 + 0.693) = 0.236

*Balance term.* The effort shares are 11.5/22 = 0.523, 6.5/22 = 0.295 and 4.0/22 = 0.182, against a target of 0.333:

EQ: H_bal = (0.189)² + (-0.038)² + (-0.152)² = 0.036 + 0.001 + 0.023 = 0.060

*Total.* The constraint terms are zero, so the energy is 0.236 + 0.060 = 0.297, which is the value reported by the solvers.

### 5.10.8 Decoding

A bit vector returned by a solver is reshaped into n rows of P bits. A row with exactly one 1 gives the phase of that component; any other row marks the plan as invalid. The dependency rules are then checked. Only valid plans are shown to the user.


## 5.11 Design of the Solvers


All solvers take a MigrationQubo and return a SolveResult containing the bit vector, the decoded assignment, the energy, a validity flag, the time taken and solver-specific information. This common interface is what allows them to be compared.

TABLE: Table 5.5: Solvers and their characteristics
| Solver | Method | Guarantee | Practical limit | Role |
|---|---|---|---|---|
| Exact | Enumerates all P^n assignments | Optimal | About 5 million assignments | Reference |
| Greedy | Risk order, dependencies first, fill phases | Valid, not optimal | None | Baseline for manual planning |
| Simulated annealing | Bit-flip Metropolis search, 400 sweeps, 8 restarts | None | Hundreds of variables | Practical solver |
| QAOA | Variational quantum circuit on a simulator | None | 20 qubits | Quantum solver under study |

**Exact.** Only assignments with one phase per component are enumerated, P^n of them instead of 2^(nP). By the proposition the best of them is the global minimum of the QUBO.

**Greedy.** Among the components whose dependencies have already been placed, the one with the highest risk is taken next. It is added to the current phase unless that would exceed an equal share of the total effort, in which case a new phase is started. A final pass moves a component later if a circular dependency would otherwise be violated.

**Simulated annealing.** The search works directly on the bit vector. For efficiency it maintains, for every bit, the change in energy that flipping it would cause, and updates these values after each accepted flip, so that a step costs time proportional to N and not N².

**QAOA.** The QUBO is converted to Ising form. Coefficients are divided by the largest magnitude so that the angles are comparable across instances. Two interchangeable simulators are provided: one builds the gate circuit in Qiskit and evaluates it with Qiskit's state-vector class, and the other computes the same state directly with array operations, exploiting the fact that the cost operator is diagonal. Both give the same probabilities; the second is faster and is used for larger instances. The optimiser starts from a linear ramp and from additional starting points, the best angles are kept, the final distribution is sampled 2048 times, and the lowest-energy sample is returned.


## 5.12 Design of the Sample Application


The case study is a secure file-transfer application. It was designed so that each kind of cryptographic usage appears in its own module, and so that the application logic is separated from the cryptography.

TABLE: Table 5.6: Modules of the sample application in both versions
| Module | Purpose | Legacy version | Migrated version |
|---|---|---|---|
| keystore | Long-term identity keys | RSA-2048, EC P-256 | ML-KEM-768, ML-DSA-65 |
| key_exchange | Session key agreement | Ephemeral ECDH P-256, HKDF | ML-KEM-768 encapsulation, HKDF |
| envelope | File encryption | AES-128-GCM, key wrapped with RSA-OAEP (SHA-1) | AES-256-GCM, key wrapped with ML-KEM-768 |
| signing | Package signature | ECDSA P-256 with SHA-256 | ML-DSA-65 |
| integrity | Checksums and fingerprints | MD5, SHA-1 | SHA-256, SHA3-256 |
| transfer | Send and receive a file | No cryptography of its own | Identical file |

Figure 5.12 shows the dependencies between the modules of the legacy version, with each module's risk score.

![Figure 5.12: Dependencies and risk scores of the case-study modules](sample_deps.png){width=4.6}

The `transfer` module is byte-for-byte identical in the two versions. It calls only four operations (initiate a key exchange, seal an envelope, sign, compute a fingerprint) and has no knowledge of which algorithms implement them. This is a demonstration of crypto-agility and is the reason the migration of this application could be confined to five modules.


## 5.13 User Interface Design


### 5.13.1 Principles

The interface was redesigned during the project after a review found the first version, a set of tabs with a settings sidebar, difficult to follow. The redesign applies four principles.

1. **Guide the user.** The analysis is presented as a start page, six numbered steps and a summary, with Back and Next buttons.
2. **One layout for every step.** Each step states what it does, shows one main result, and then states what the result means.
3. **Explain everything.** The "what this means" text is generated from the actual numbers of the project being analysed. Every technical term appears in a glossary, and settings and metrics carry a one-line explanation.
4. **Keep detail out of the way.** Full tables, secondary charts and advanced settings are placed in sections that open on request.

### 5.13.2 Screens

TABLE: Table 5.7: Screens of the dashboard
| Screen | Main result | Details on request |
|---|---|---|
| Start | Introduction and project picker | - |
| 1 Scan | Readiness score and crypto spectrum | Algorithm charts, full inventory, libraries, skipped files |
| 2 Risk | Risk per module and dependency map | Editable sensitivity and exposure table |
| 3 Replace | Summary of replacements | Every replacement with file, line and reason |
| 4 Plan | Phase lanes | Advanced settings, plan table, QUBO matrix |
| 5 Solvers | Solver comparison | QAOA run, QAOA metrics, circuit |
| 6 Before and after | Before and after spectrum strips | Timings, algorithm-by-algorithm charts |
| Summary | All conclusions on one page | Downloadable HTML report |

### 5.13.3 The Crypto Spectrum

The signature element of the interface is the crypto spectrum: a strip with one coloured bar for every cryptographic usage found, ordered from broken (red) through classically weak (orange) and weakened (amber) to safe (teal). It shows the state of a code base at a glance and, in the before-and-after step, makes the effect of migration visible as a change of colour.

### 5.13.4 Colour and Typography

One colour scale is used consistently for risk throughout the interface, so that red always means broken and teal always means safe. Text is set in IBM Plex Sans with a monospaced face reserved for file names and code.


## 5.14 Security Design


Because the system analyses code from untrusted sources, the following measures were designed in.

- **No execution.** Source files are parsed, never imported or run.
- **Restricted download.** The GitHub option accepts only links to github.com that match the pattern of a repository address, and downloads only the source archive over HTTPS, with limits of 150 MB and 20,000 files.
- **Safe extraction.** Before an archive is extracted, every entry is checked to ensure that it would be written inside the temporary folder; an archive containing a path that escapes the folder is rejected.
- **Escaped output.** File names and source lines from an analysed project are escaped before being placed into the page or the report, so that a hostile file name cannot inject markup.
- **Hosted mode.** When the system is deployed on a public server, the local-folder option is hidden so that visitors cannot scan the server's own files.


# 6. SYSTEM IMPLEMENTATION

This chapter describes how the design of Chapter 5 was implemented. It gives the structure of the project and then describes each module in turn, with the key parts of the code and the reasons for the main implementation choices. Code shown within the sections is abridged for readability; the core source files are listed in full in the final section of the chapter.


## 6.1 Project Structure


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


## 6.2 Knowledge Base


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


## 6.3 Data Models


The records exchanged between modules are Python dataclasses. A `Finding` holds the file, line, algorithm, usage, key size, the source line and the kind of source (code, certificate or dependency). Its `family`, `threat` and `vulnerable` properties are computed from the knowledge base and are not stored, so that a change to the knowledge base is reflected everywhere without rescanning. A `Component` holds a module name, its findings, the components it depends on, sensitivity, exposure, risk and effort. A `Recommendation` links a finding to its replacement, standard and reason. A `ScanResult` holds everything the scanner produces.


## 6.4 Scanner


### 6.4.1 Rule Table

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

### 6.4.2 The Syntax-Tree Visitor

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

### 6.4.3 Key Sizes

The key size is taken from the arguments of the call when it is written as a literal. For RSA it is the `key_size` keyword or the second positional argument. For elliptic curves the curve is passed as an object such as `ec.SECP256R1()`, and the size is taken from the digits in the class name. For `AESGCM.generate_key` it is the `bit_length` keyword, which lets the scanner distinguish AES-128 from AES-256.

### 6.4.4 Certificates, Keys and Dependencies

Files with the extensions `.pem`, `.crt`, `.cer`, `.key` and `.pub` are read. If the content is a certificate, it is parsed with the X.509 loader of the `cryptography` library and its public key is examined; if it is a private or public key, it is loaded directly. The type of the key object determines the algorithm (RSA, EC, DSA, Ed25519, ML-DSA and so on), and its size is read from the object. An encrypted or malformed key is recorded as skipped.

Each line of a `requirements.txt` file is matched against the dependency rules. A library with no post-quantum support is always reported. The `cryptography` library is reported only if a version older than 48 is pinned.

### 6.4.5 Import Resolution

For the dependency graph, each import statement is resolved to a file of the project. Relative imports (`from . import keystore`, `from .keystore import Identity`) are resolved against the package of the importing file; absolute imports are resolved against the project root. Imports of external libraries resolve to nothing and are dropped.


## 6.5 Risk Scorer


The risk formula of Section 5.8 is a few lines of code:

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


## 6.6 Recommender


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


## 6.7 QUBO Builder


The function `build_qubo` constructs the upper-triangular matrix Q and the constant offset term by term, following the expansion of Section 5.10.5:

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


## 6.8 Solvers


### 6.8.1 Exact Solver

The exact solver enumerates assignments with `itertools.product` in blocks of 20,000, converts each block into a matrix of bit vectors, and evaluates all their energies at once. It refuses problems with more than five million assignments by raising `TooLargeForSimulator`, which the pipeline turns into a notice for the user.

### 6.8.2 Greedy Solver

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

### 6.8.3 Simulated Annealing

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

### 6.8.4 QAOA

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


## 6.9 Pipeline


The pipeline module offers three functions. `analyze(path, overrides)` runs the scanner, the risk scorer and the recommender and returns an `Analysis`. `plan(analysis, phases, use, w_risk, w_balance)` builds the QUBO and calls `run_solver` for each requested solver. `run_solver` runs one solver and stores its result; it catches the `TooLargeForSimulator` exception and records a notice, so that one solver exceeding its limit never prevents the others from running. `best_result` returns the lowest-energy valid plan.


## 6.10 Sample Application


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


## 6.11 Benchmark Module


Each operation is executed a number of times and the median time is reported, which is robust against occasional delays caused by the operating system. Sizes are measured from the serialised objects. Three functions are provided: key-establishment benchmarks (RSA-OAEP at 2048 and 3072 bits, ECDH P-256, X25519, ML-KEM-768 and ML-KEM-1024), signature benchmarks (RSA-PSS, ECDSA, Ed25519, ML-DSA-44, 65 and 87, and SLH-DSA), and an application benchmark that imports both versions of the sample application and times identity creation, sending and receiving a file.


## 6.12 GitHub Fetch Module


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


## 6.13 Dashboard


### 6.13.1 Navigation and State

Streamlit reruns the whole script on every interaction, so the position in the guided sequence and the user's choices are kept in session state. The step bar is a segmented control bound to a state key; the Back and Next buttons change that key in a callback, which runs before the script is rerun. The selected project, the edited sensitivity and exposure values and the plan settings are stored under their own keys so that they persist when the user moves between steps.

### 6.13.2 Caching

Scanning is cached with `st.cache_resource`, keyed by the project path and the edited context values, so that moving between steps does not rescan the project. The plan is rebuilt only when the project, the context values or the plan settings change.

### 6.13.3 Explanations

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

### 6.13.4 Visual Components

The module `ui.py` holds the stylesheet and functions that return HTML for the summary band with the crypto spectrum, the replacement summary, the phase lanes and the glossary. Every string that originates from an analysed project passes through an escaping function before it is inserted into HTML.


## 6.14 Experiment Script


The script `experiments/run_experiments.py` runs five experiments and writes their results as CSV tables and PNG figures: the case-study application (E1), QAOA on random instances (E2), the classical solvers at larger sizes (E3), the algorithm and application benchmarks (E4) and the open-source projects (E5). A command-line option selects a single experiment. All random choices are seeded by the instance number, so the experiments can be repeated exactly.


## 6.15 Deployment


For Windows two batch files are provided. `setup.bat` creates a private Python environment in the project folder and installs the libraries listed in `requirements.txt`; `run.bat` starts the dashboard and opens it in the browser. On Linux and macOS the same is done with two commands. The system can also be hosted on a free Streamlit hosting service directly from a source repository; setting the environment variable `QSMF_HOSTED` hides the local-folder option in that case.


## 6.16 Implementation Challenges


Several problems encountered during implementation, and their solutions, are worth recording.

- **Post-quantum libraries on Windows.** The commonly used `liboqs` library must be compiled from source, which frequently fails on Windows. The problem was avoided by using the post-quantum algorithms that are now part of the standard `cryptography` package.
- **Bit ordering.** Qiskit numbers qubits from the least significant bit. The vector of energies used by the fast simulator had to be indexed in the same way, so that bit k of a state index corresponds to variable k. A test that compares the two simulators guards against regressions.
- **QAOA not improving with depth.** With independent random starting angles, three layers were sometimes no better than two, because the optimiser stopped in a poor local optimum. Starting each depth from the interpolated optimum of the previous depth solved this.
- **Circular imports in real projects.** In some open-source projects the modules import each other in a cycle, for which no strict ordering exists. The dependency term was defined to allow co-migration in the same phase, and the greedy solver was given a repair pass.
- **Test code in the plan.** When real repositories were scanned, test files that exercise cryptography appeared as components. Test code is now excluded from scanning.
- **State lost between dashboard steps.** Streamlit discards the state of widgets that are not drawn. Choices made on one step are therefore copied into separate session-state entries.
- **Penalty weight.** The penalty was initially a fixed constant, which was safe only for the default objective weights. It is now computed from the weights according to the proposition.


## 6.17 Source Code


The complete source of the seven core modules of the framework is listed below: the knowledge base, the scanner, the risk scorer, the recommender, the QUBO builder, the solvers and the pipeline. The dashboard, the sample application in both versions, the benchmark module, the experiment script and the automated tests are part of the project repository.

{{CODE}}


# 7. SYSTEM TESTING

System testing establishes that the system does what the requirements say and that its results can be trusted. This is particularly important for this project because two of its outputs, the migration plan and the QAOA statistics, come from numerical algorithms whose correctness cannot be judged by inspection.


The strategy rests on four ideas.

1. **Automate everything that can be automated.** The project has 55 automated test cases written with pytest that run in under one minute. They were run after every change.
2. **Test each module on its own.** Each module has its own test file, with small inputs constructed for the purpose.
3. **Cross-check numerical results.** Where an independent way of computing the same result exists, the two are compared: the exact solver against a brute-force check of every bit string, the Ising form against the QUBO form, the fast QAOA simulator against Qiskit, and the proven penalty bound against exhaustive enumeration.
4. **Test the user interface as a user would.** The dashboard is driven by automated tests that click through the whole guided sequence, and it was additionally examined in a real browser.


TABLE: Table 7.1: Levels of testing applied
| Level | What was tested | How |
|---|---|---|
| Unit testing | Individual functions of the scanner, risk scorer, recommender, QUBO builder, solvers, fetch module and explanations | pytest with small hand-built inputs |
| Integration testing | The pipeline from scan to plan on the sample application; both versions of the sample application end to end | pytest |
| System testing | The complete dashboard from project selection to report download | Streamlit's application test framework and a headless browser |
| Validation testing | Agreement of independent computations; the mathematical guarantee of the formulation | pytest with exhaustive enumeration |
| Security testing | Rejection of unsafe archives and non-GitHub links; escaping of project text | pytest |
| Performance testing | Time of scanning, planning and QAOA against the non-functional requirements | Experiment script |
| Field testing | Analysis of five public open-source projects | Experiment script and manual inspection |


## 7.1 Unit Testing


Table 7.2 lists the automated test functions. Several are parameterised and run with several inputs, which is why the 37 functions listed produce 55 test cases. The name of each test states what it verifies.

{{TEST_TABLE:Table 7.2: Automated unit and integration test cases}}

### 7.1.1 Scanner Tests

The scanner tests write small Python files to a temporary folder and check the findings. The most important are:

- **Key sizes.** A file that generates an RSA-2048 key and a P-384 key must produce exactly the findings (RSA, key generation, 2048) and (ECC, key generation, 384).
- **Import aliases.** `import hashlib as h`, `from hashlib import sha1 as weak` and `hashlib.new("sha1")` must all be recognised, while `h.sha256` must not be reported.
- **Comments and strings.** A file whose only mention of cryptography is in a comment and a string literal must produce no finding. This is the test that distinguishes syntax-tree analysis from text search.
- **Multiple libraries.** PyCryptodome key generation, Triple DES, a JWT signed with RS256 and a legacy TLS constant in one file must each be found.
- **Post-quantum code.** ML-KEM key generation must be found and classified as not vulnerable.
- **Robustness.** A file with a syntax error must be listed as skipped while the other files are still scanned.
- **Test code.** Files in a `tests` folder and files named `test_*.py` must be excluded.
- **Certificates.** The RSA certificate of the legacy sample and the ML-DSA certificate of the migrated sample must be identified correctly.

### 7.1.2 Risk and Recommendation Tests

- **Ordering of risk.** Key exchange must score above signatures, signatures above hashes, post-quantum code must score zero, and RSA encryption with maximum sensitivity and exposure must score exactly 100.
- **Transitive dependencies.** If module `top` imports `mid`, `mid` imports `low`, and only `top` and `low` contain cryptography, then `top` must depend on `low`.
- **Recommendations.** ECDH must map to ML-KEM-768, RSA-OAEP with high sensitivity to ML-KEM-1024, ECDSA to ML-DSA-65, MD5 to SHA-256, AES-128 to AES-256-GCM, and ML-DSA-65 to no recommendation.
- **Sample application.** The legacy version must yield exactly five components and a readiness below 60; the migrated version must score 100 with no recommendations.

### 7.1.3 Planner and Solver Tests

These tests carry the most weight, because they establish that the optimisation is correct.

- **Hand-computed energies.** For a two-component, two-phase instance with one dependency, the energy of the valid balanced plan must be exactly 0.25 and the energy of the plan that violates the dependency must be exactly 2.5. The values were computed by hand from the formulas of Section 5.10.
- **Objective equals energy.** For a valid plan the sum of the risk and balance terms, computed separately, must equal the QUBO energy.
- **Exact solver is the true minimum.** For 12-variable instances, the energy returned by the exact solver must equal the minimum over all 4,096 bit strings, valid or not.
- **Ising form.** For random bit vectors, the Ising expression in the variables z must equal the QUBO energy.
- **Solvers agree.** On small instances simulated annealing must find the exact optimum, QAOA must return a valid plan close to it, and the greedy plan must be valid and not better than the optimum.
- **Simulator equivalence.** The probabilities from the Qiskit circuit and from the fast simulator must agree to within 10^-10.
- **Size limit.** QAOA must refuse a 24-qubit problem, and the pipeline must still produce a valid plan with the classical solvers.
- **Dependencies respected.** In the optimal plan of the sample application, no component may be in an earlier phase than a component it depends on.
- **Penalty bound.** For four combinations of objective weights, including the extremes, every valid plan must have energy at most w_r + w_b (1 - 1/P), every invalid bit string must have energy at least the penalty, and the minimum must be a valid plan. This test checks the proposition of Section 5.10.6 on every one of the 4,096 bit strings of each instance.

### 7.1.4 Application and Benchmark Tests

- **Round trip and tamper detection.** In both versions of the sample application, a file sent by one user must be received intact by the other, and flipping one bit of the signature must cause the receiver to reject the package.
- **Sizes.** The benchmark must report the sizes fixed by the standards: an ML-KEM-768 public key of 1,184 bytes and ciphertext of 1,088 bytes, an ML-DSA-65 signature of 3,309 bytes, and an RSA-2048 ciphertext of 256 bytes.

### 7.1.5 Fetch Module Tests

- **Accepted links.** Six forms of GitHub address, including the short `owner/repo` form and addresses with a branch and sub-folder, must be parsed into the correct owner, repository, branch and sub-folder.
- **Rejected links.** An empty string, a GitLab address, an address with no repository, plain text and an address that merely contains "github.com" inside another domain must all be rejected.
- **Unsafe archive.** A zip file containing the entry `../outside.txt` must be rejected, and no file may be written outside the destination.

### 7.1.6 Explanation Tests

- The explanations for the sample application must mention the correct counts, the correct highest-risk module and its algorithm, and the number of dependency rules.
- A project with no Python files must be reported as such, and not as a clean result.
- Text containing HTML markup must be escaped in both the page and the downloadable report.
- Every glossary entry must have a group, a one-line explanation and a longer explanation.


## 7.2 Integration Testing


Integration testing checks that the modules work correctly together. Three integration paths were tested.

- **Scan to plan.** The pipeline was run on the legacy sample application from scanning through to planning. The test checks that five components are found, that a valid plan is produced with one row per component, and that no component is scheduled before a component it depends on.
- **Application modules.** In both versions of the sample application the key store, key exchange, envelope, signing and integrity modules are exercised together by sending a file from one user to another and receiving it. The file must arrive intact, and a package whose signature has been altered by one bit must be rejected.
- **Fallback between solvers.** A problem too large for the quantum simulator is passed through the pipeline. The test checks that QAOA is refused with a clear notice and that the classical solvers still deliver a valid plan.

These tests are part of the automated suite listed in the previous section, in the files for the planner and for the applications.


## 7.3 System Testing


The dashboard was tested with Streamlit's application test framework, which runs the application without a browser and allows a test to set widgets, click buttons and inspect what is displayed.

TABLE: Table 7.3: System test cases for the dashboard
| ID | Scenario | Steps | Expected result | Result |
|---|---|---|---|---|
| ST-01 | Start page loads | Open the application | Introduction and project picker shown; sample selected | Pass |
| ST-02 | Guided sequence | Press Next through all steps | Each step shows its title, result and explanation without error | Pass |
| ST-03 | Scan explanation | Go to step 1 | "Step 1 of 6" and "What this means" shown | Pass |
| ST-04 | Risk explanation | Go to step 2 | Most urgent module named | Pass |
| ST-05 | Replacements | Go to step 3 | ML-KEM shown as a replacement | Pass |
| ST-06 | Plan built automatically | Go to step 4 | Phase 1 shown; dependency rules reported as respected | Pass |
| ST-07 | Solver comparison | Go to step 5 | Best solver named | Pass |
| ST-08 | QAOA run | Press "Run QAOA on the quantum simulator" | QAOA metrics shown, including the number of qubits | Pass |
| ST-09 | Benchmarks | Press "Measure speed and size" in step 6 | Explanation mentions the bytes of cryptographic data | Pass |
| ST-10 | Summary | Go to Summary | Migration plan section shown | Pass |
| ST-11 | Back navigation | Press Back from Summary | Step 6 shown | Pass |
| ST-12 | Glossary | Press Glossary | Glossary opens with Shor's algorithm explained | Pass |
| ST-13 | Migrated sample | Select the migrated sample and open steps 4, 5 and Summary | "Nothing to plan" messages; no error | Pass |
| ST-14 | GitHub link, not found | Enter a link to a missing repository | Error message shown; Next disabled | Pass |
| ST-15 | GitHub link, valid | Enter a valid link and press Download | "Ready to analyse" shown; Next leads to the scan of that project | Pass |

In addition, the dashboard was opened in a headless Chromium browser controlled by a script that clicked through the complete sequence, ran QAOA and the benchmarks, downloaded the report and captured a screenshot of every screen. The screenshots, which appear in Chapter 8, were inspected for layout defects. This uncovered and led to the correction of several problems that the automated tests could not see, including a clipped title, a stylesheet that was not being applied, overlapping chart titles, and a collision between an internal identifier of the GitHub form and a session-state key that caused an error when a repository was downloaded.


## 7.4 Acceptance Testing


Acceptance testing checks the finished system against the requirements stated in Chapter 2. Each functional requirement was demonstrated on the running system.

TABLE: Table 7.4: Acceptance of the functional requirements
| Requirements | What was demonstrated | Result |
|---|---|---|
| FR-1 | A project was supplied as the sample, as a GitHub link, as a zip file and as a folder | Accepted |
| FR-2 to FR-6 | The inventory of the sample application lists every usage with file, line, algorithm, purpose and key size, includes the certificate and the libraries, and classifies each algorithm | Accepted |
| FR-7, FR-8 | Five components were formed with risk scores and the correct dependencies | Accepted |
| FR-9 | Changing the exposure of a module changed its risk score and the plan | Accepted |
| FR-10 | A replacement, standard and reason were shown for all 14 vulnerable findings | Accepted |
| FR-11, FR-12 | A valid three-phase plan was produced by the exact, greedy and simulated-annealing solvers | Accepted |
| FR-13, FR-14 | QAOA ran on the 15-qubit problem; for a 24-qubit problem the system reported the limit and continued | Accepted |
| FR-15, FR-16 | The plan was shown by phase and the solvers were compared on energy, validity and time | Accepted |
| FR-17 | Classical and post-quantum algorithms and both versions of the sample application were timed | Accepted |
| FR-18, FR-19 | Every step showed an explanation generated from the data; the glossary opened from every page | Accepted |
| FR-20 | The inventory, replacements and plan were downloaded as CSV and the analysis as an HTML report | Accepted |


### 7.4.1 Field Testing on Open-Source Projects


The system was run on five public Python projects obtained through the GitHub option: PyCryptodome, Paramiko, python-jose, PyJWT and python-rsa. The purpose was to expose the system to code that was not written for it. All five were scanned and planned without error. The exercise revealed three things that were then addressed: test files were appearing as components and are now excluded; Paramiko's modules import each other in a cycle, which required the greedy solver's repair pass; and Paramiko's plan needs 24 qubits at three phases, which confirmed that the fallback to classical solvers works and is reported to the user.

It also revealed a limitation that remains. A project that reaches cryptography through a library outside the scanner's rule table, for example PyNaCl, which calls the libsodium library, is reported as containing no recognised cryptography. The dashboard states explicitly that such a result is not proof of safety.


## 7.5 Security Testing


TABLE: Table 7.5: Security test cases
| ID | Threat | Test | Result |
|---|---|---|---|
| SEC-01 | Archive writes outside the temporary folder (path traversal) | Zip containing `../outside.txt` | Rejected; nothing written |
| SEC-02 | Download from an arbitrary server | Links to other domains, including look-alike addresses | Rejected |
| SEC-03 | Markup injection through file names or code | Text containing `<script>` passed to the page and report builders | Escaped |
| SEC-04 | Execution of analysed code | Review of the scanner: files are parsed with `ast.parse` and never imported | Confirmed by design |
| SEC-05 | Oversized download | Size limit of 150 MB and 20,000 files enforced before extraction | Confirmed by design |


## 7.6 Performance Testing


Performance was measured during the experiments of Chapter 8 against the non-functional requirements.

TABLE: Table 7.6: Performance against requirements
| Requirement | Target | Measured | Met |
|---|---|---|---|
| NFR-2: scan up to 200 files | Under 5 s | 186 files (PyCryptodome) scanned in under 3 s including download | Yes |
| NFR-3: classical plan, 40 components | Under 5 s | 1.55 s (simulated annealing, 120 variables) | Yes |
| NFR-4: QAOA up to 15 qubits | Under 1 min | 12 s at three layers, 15 qubits | Yes |


## 7.7 Usability Testing


Usability testing examined whether a person who is not a specialist can operate the system and understand its output. The first version of the dashboard, a row of tabs with a settings panel at the side, was found difficult to follow during a project review: it was not clear where to begin, technical terms were unexplained, and results were shown without interpretation. The interface was redesigned in response, and the redesigned version was checked against the following points.

TABLE: Table 7.7: Usability checks
| Check | How the system meets it |
|---|---|
| A new user knows where to start | The start page explains the problem and the tool and selects a sample project by default |
| The order of work is clear | Six numbered steps with Back and Next buttons |
| Each screen is understandable on its own | Every step states what it does, shows one main result and says what the result means |
| Technical terms are explained | A glossary on every page and one-line help beside settings and metrics |
| Detail does not overwhelm | Full tables, extra charts and advanced settings open only on request |
| Errors tell the user what to do | Messages for a wrong link, a missing folder or a problem too large for the simulator state the cause and the remedy |
| A clean result is not misread | A project with no Python code, or no recognised cryptography, is reported as such and not as safe |
| Results can be taken away | Downloads for the inventory, replacements, plan and full report |


## 7.8 Validation of the Mathematical Results


Three independent validations were carried out beyond the unit tests.

1. **Worked example.** The energy of the optimal plan of the sample application was computed by hand in Section 5.10.7 and equals the value returned by the solvers, 0.297.
2. **Exhaustive check of the case-study instance.** All 32,768 bit strings of the 15-variable instance were evaluated. Every valid plan has energy below the penalty value and every invalid string has energy at or above it (Figure 5.11).
3. **Agreement between solvers.** On the sample application, exact enumeration, simulated annealing and QAOA return the same plan. On ten random 15-variable instances, simulated annealing matched the exact optimum every time.


## 7.9 Test Results


TABLE: Table 7.8: Summary of test results
| Category | Test cases | Passed | Failed |
|---|---|---|---|
| Scanner | 10 | 10 | 0 |
| Risk and recommendation | 4 | 4 | 0 |
| QUBO and solvers | 17 | 17 | 0 |
| Fetch module | 13 | 13 | 0 |
| Explanations and report | 4 | 4 | 0 |
| Sample applications and benchmark | 3 | 3 | 0 |
| Dashboard (automated) | 4 | 4 | 0 |
| **Total automated** | **55** | **55** | **0** |
| Dashboard system scenarios | 15 | 15 | 0 |
| Security scenarios | 5 | 5 | 0 |

All 55 automated test cases pass. The full suite runs in about 45 seconds on the development machine.


### 7.9.1 Defects Found and Corrected


Testing found the following defects during development, all of which were corrected.

TABLE: Table 7.9: Notable defects found by testing
| Defect | How it was found | Correction |
|---|---|---|
| The same algorithm reported twice for one line | Scan of the sample application | Findings are de-duplicated by line, algorithm and usage |
| Greedy plan invalid for projects with circular imports | Field test on Paramiko | Repair pass added to the greedy solver |
| Error when downloading a GitHub repository | Browser test | Form identifier renamed so that it no longer collides with session state |
| Test files included in the migration plan | Field test on PyJWT | Test code excluded from scanning |
| QAOA slower than a minute at 18 qubits | Field test on python-rsa | Fewer optimiser restarts for large instances |
| Three QAOA layers no better than two | Experiment E2 | Interpolated starting angles |
| Penalty weight unsafe for large objective weights | Review of the proof | Penalty computed from the weights |
| Styles not applied; title clipped | Browser screenshots | Stylesheet selectors corrected |


# 8. RESULTS AND SCREENSHOTS

This chapter shows the system in operation and then presents the results of five experiments: the case-study application (E1), QAOA on synthetic instances (E2), the classical solvers at larger sizes (E3), the performance of classical and post-quantum algorithms (E4) and the analysis of open-source projects (E5).


## 8.1 Screenshots of the System


The system is operated through a web dashboard that guides the user through the analysis. The screens are shown in the order in which a user meets them. Screens that also illustrate a result are shown with that result later in this chapter.


### 8.1.1 Running the System


1. Install Python 3.11 or later from python.org. On the first screen of the installer, tick the box "Add python.exe to PATH".
2. Copy the project folder to the computer.
3. Double-click `setup.bat`. A window opens, creates a private Python environment inside the project folder and downloads the required libraries. This needs an internet connection and takes a few minutes. It is done once.
4. Double-click `run.bat`. The dashboard opens in the default web browser at the address http://localhost:8501. Keep the black window open while using the dashboard; closing it stops the system.

No compiler, quantum hardware or online account is required. After installation the system works without an internet connection, except for the GitHub option.


### 8.1.2 Start Page


The start page (Figure 8.1) explains the problem, what the tool does and how to use it, and asks for a project. Four sources are offered.

- **Sample app.** The included file-transfer application, in its version before migration or after migration. This works without internet and is the best way to learn the tool.
- **GitHub link.** Paste the address of a public repository containing Python code, for example `https://github.com/owner/repository`, and press Download. A branch address ending in `/tree/branch` and the short form `owner/repository` are also accepted. Only the source archive is downloaded; nothing from it is run.
- **Zip file.** Upload a zip archive of a project.
- **Folder.** Type the path of a project folder on the computer.

When a project is ready, a green message confirms it and the Next button becomes active.

![Figure 8.1: Start page](ui_start.png){width=5.6}


### 8.1.3 Step 1: Scan


The scan step (Figure 8.7) shows the quantum-readiness score from 0 to 100, the number of files scanned, the number of cryptographic usages, how many are vulnerable and how many modules are affected. The crypto spectrum shows one bar per usage: red for algorithms broken by Shor's algorithm, orange for algorithms that are already weak, amber for symmetric keys weakened by Grover's algorithm and teal for quantum-safe algorithms. The box "What this means" states the result in words. Three sections can be opened for detail: charts of the algorithms found, the full inventory with file and line (downloadable as CSV or JSON), and the libraries to review.


### 8.1.4 Step 2: Risk


The risk step (Figure 8.2) shows the risk score of each module and a map of which module must wait for which. To correct the context of a module, open "Adjust sensitivity and exposure" and change the values (1 low, 2 medium, 3 high). Sensitivity is how secret the data handled by the module is; exposure is how reachable the module is from outside. All later steps are recomputed.

![Figure 8.2: Risk step](ui_risk.png){width=5.6}


### 8.1.5 Step 3: Replace


The replace step (Figure 8.9) lists each algorithm found and its replacement, with the number of places it occurs. Opening "Every replacement, with file, line and reason" shows each occurrence and why that replacement was chosen. The list can be downloaded as CSV.


### 8.1.6 Step 4: Plan


The plan step (Figure 8.10) builds the migration plan automatically and shows one lane per phase, with the modules to be migrated in that phase, their risk and their estimated effort. "Advanced settings" allows the number of phases (2 to 4), the priority given to fixing risky modules early, the priority given to equal workload, and the classical solvers to be changed. The plan can be viewed as a table and downloaded, and the QUBO matrix behind it can be inspected.


### 8.1.7 Step 5: Solvers


The solvers step (Figure 8.3) compares the solvers on the energy of their plans and on run time. To run the quantum solver, choose the number of circuit layers and press "Run QAOA on the quantum simulator". This takes from a few seconds to about a minute depending on the size of the problem. The numbers shown afterwards are the number of qubits, the approximation ratio, and the chances that a single measurement gives the best plan or a valid plan. If the problem needs more than 20 qubits, a message explains that QAOA cannot run and suggests reducing the number of phases.

![Figure 8.3: Solvers step after running QAOA](ui_solvers.png){width=5.6}


### 8.1.8 Step 6: Before and After


This step (Figure 8.19) compares the two versions of the sample application. The two strips show the cryptographic usages of each version. Pressing "Measure speed and size on this computer" times the classical and post-quantum algorithms and the application itself; the results appear as charts and, on request, as tables that can be downloaded.


### 8.1.9 Summary and Report


The summary page (Figure 8.4) collects the conclusions of every step. "Download full report (HTML)" saves a self-contained report (Figure 8.5) containing the explanations and all tables, which can be opened in any browser and printed.

![Figure 8.4: Summary page](ui_summary.png){width=5.6}

![Figure 8.5: Downloaded HTML report](ui_report.png){width=5.6}


### 8.1.10 Glossary


The Glossary button at the top right of every page opens a list of the technical terms used, grouped under the threat, the replacements, this tool and the planning maths (Figure 8.6). Each term has a one-line explanation followed by a longer one.

![Figure 8.6: Glossary](ui_glossary.png){width=5.6}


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

The legacy version of the secure file-transfer application consists of ten files. The scanner reported 14 quantum-vulnerable usages, 13 in five Python modules and one RSA-2048 certificate, together with three library dependencies to review. Figure 8.7 shows the scan step of the dashboard for this application. Of the 14 usages, ten are public-key algorithms broken by Shor's algorithm (RSA, RSA-OAEP, ECC key generation, ECDH and ECDSA), three are classically weak hashes (MD5 and SHA-1) and one is a symmetric key weakened by Grover's algorithm (AES-128).

![Figure 8.7: Scan step for the legacy case-study application](ui_scan.png){width=5.6}

### 8.3.2 Risk Assessment

Table 8.2 gives the risk and effort of each component, and Figure 8.8 shows the risk scores. The key-exchange module has the highest risk (86.6): it performs elliptic-curve key agreement, which is exposed to harvest-now-decrypt-later attacks, and it is the module that faces the network. The integrity module has the lowest (20.5): it uses only hash functions, which are weak but are not broken by a quantum computer. The readiness score of the application, 100 minus the mean of the five risks, is 42.5.

{{CSV:e1_components.csv|Table 8.2: Components of the legacy case-study application}}

![Figure 8.8: Risk score of each component of the case-study application](risk_bars.png){width=4.8}

### 8.3.3 Recommendations

The recommender produced 13 replacements for the code findings and one for the certificate. RSA-OAEP key transport and ECDH key agreement are both mapped to ML-KEM-768, ECDSA to ML-DSA-65, the hashes to SHA-256 or SHA3-256, and AES-128 to AES-256-GCM. Because every component in this application has sensitivity 2 or lower, the general-purpose parameter sets were chosen. Figure 8.9 shows the replacement summary as displayed.

![Figure 8.9: Replacement step for the case-study application](ui_replace.png){width=5.6}

### 8.3.4 Migration Plan

With five components and three phases the QUBO has 15 variables. Table 8.3 gives the optimal plan and Figure 8.10 shows it in the dashboard.

{{CSV:e1_plan.csv|Table 8.3: Optimal three-phase plan for the case-study application}}

![Figure 8.10: Plan step for the case-study application](ui_plan.png){width=5.6}

The plan can be read as follows. Phase 1 migrates the key store and the key-exchange module. The key store has to go first because three other modules depend on it, and the key-exchange module is the riskiest component and depends only on the key store. Together they account for 50% of the total risk. Phase 2 migrates the envelope module, which wraps file keys, together with the integrity module on which it depends. Phase 3 migrates the signing module. All four dependency rules are satisfied.

### 8.3.5 Solver Comparison on the Case Study

{{CSV:e1_solvers.csv|Table 8.4: Solvers on the case-study application (plan given as the phase of each component in alphabetical order)}}

Exact enumeration, simulated annealing and QAOA return the same plan, with energy 0.297. The greedy heuristic returns a valid but worse plan with energy 0.466, which is 57% higher. The reason is instructive. The greedy rule places the key store in phase 1, as it must, and then finds that adding the key-exchange module would exceed an equal share of the effort, so it starts phase 2. The riskiest module is thereby delayed by one phase, and three modules are left for phase 3. The optimiser instead accepts a heavier first phase in exchange for removing the largest risk early. Figure 8.11 compares the workload per phase of the plans.

![Figure 8.11: Effort per phase in the plans of the classical solvers](plan_loads.png){width=5.2}

QAOA required about 15 to 25 seconds on the simulator for this 15-qubit instance, against 0.2 seconds for simulated annealing and a millisecond for exact enumeration.


## 8.4 Experiment E2: QAOA on Synthetic Instances


### 8.4.1 Method

Random instances were generated with 2 to 6 components and 3 phases, giving 6, 9, 12, 15 and 18 qubits, with ten instances per size. Risks were drawn uniformly between 20 and 100, efforts between 1 and 8 person-days, and each possible dependency was included with probability 0.3, in a way that guarantees no cycles. For each instance QAOA was run with one, two and three layers, 150 runs in all. At one layer the optimiser started from a linear ramp and two random points; at each further layer it started from the interpolated optimum of the previous layer and from a linear ramp. The exact optimum of every instance was computed for reference.

### 8.4.2 Results

{{CSV:e2_qaoa_summary.csv|Table 8.5: QAOA on random instances (mean of 10 instances per size)|cols=Qubits,Layers p,Approximation ratio,P(valid),P(optimal),Amplification,QAOA success (2048 shots),Uniform success (2048 shots),Found optimum,Time (s)|rename=Qubits,p,Approx. ratio,P(valid),P(optimal),Amplification,QAOA success,Uniform success,Found optimum,Time (s)|round=4|size=8.5}}

In Table 8.5, P(valid) and P(optimal) are the probabilities that a single measurement gives a valid plan and an optimal plan. Amplification is P(optimal) divided by the probability of an optimal string under uniform random sampling. "QAOA success" and "Uniform success" are the probabilities that at least one of 2,048 measurements is optimal, computed from the single-shot probabilities. "Found optimum" is the fraction of the ten runs in which the best of the 2,048 simulated measurements was in fact optimal.

![Figure 8.12: Probability of measuring the optimal plan in one shot](e2_p_optimal.png){width=4.6}

![Figure 8.13: Approximation ratio of QAOA by problem size and depth](e2_approximation_ratio.png){width=4.6}

![Figure 8.14: Probability that a single measurement is a valid plan](e2_p_valid.png){width=4.6}

![Figure 8.15: Simulation time of QAOA](e2_time.png){width=4.6}

### 8.4.3 Discussion

**QAOA concentrates probability on good plans.** At 18 qubits there are 262,144 bit strings, of which a single one is typically optimal. With three layers, a single measurement returns the optimum with probability 0.25%, which is 644 times the uniform rate. In the same setting 37% of measurements are valid plans, although valid plans make up less than 0.3% of all bit strings. The algorithm is therefore doing what it is designed to do.

**The single-shot probability still falls with size.** Figure 8.12 shows that P(optimal) decreases roughly exponentially as qubits are added, from about 12% at 6 qubits to 0.25% at 18 qubits with three layers. The amplification grows with size, but not fast enough to offset the growth of the search space.

**Post-selection is what yields correct plans.** Because many measurements are taken and the best is kept, the optimum was found in every one of the 50 runs with three layers, and in 141 of the 150 runs overall. The nine failures all occurred at 18 qubits, eight of them with a single layer. Uniform random sampling with the same number of measurements would be expected to find the optimum in only 0.8% of attempts at that size. The answer is thus obtained from the measurement statistics, and not from the expected energy.

**Depth helps, and helps more as the problem grows.** With interpolated starting angles the approximation ratio rises from about 0.92 with one layer to about 0.97 with three layers at every size (Figure 8.13). At 6 qubits the third layer adds almost nothing, while at 18 qubits it roughly doubles the probability of the optimum compared with two layers and raises it twelve-fold compared with one.

**QAOA is not competitive with classical solvers here.** Simulation time grows exponentially (Figure 8.15), reaching about 104 seconds per run at 18 qubits and three layers, whereas simulated annealing solves the same instances in a fraction of a second. On real quantum hardware the circuits would run quickly, but noise would reduce the probabilities reported here. The honest conclusion is that at sizes that can be simulated QAOA reproduces the optimal plans but offers no advantage.


## 8.5 Experiment E3: Classical Solvers at Scale


### 8.5.1 Method

Random instances with 5, 10, 20, 30 and 40 components (15 to 120 variables) were generated, ten per size. Simulated annealing and the greedy heuristic were run on all of them, and exact enumeration on those with up to 10 components.

### 8.5.2 Results

{{CSV:e3_classical_summary.csv|Table 8.6: Classical solvers on random instances (mean of 10 instances per size)|cols=Components,Variables,Exact energy,SA energy,Greedy energy,SA optimal,SA time (s),Greedy excess over SA (%)|rename=Components,Variables,Exact energy,SA energy,Greedy energy,SA optimal (fraction),SA time (s),Greedy excess (%)|round=3}}

![Figure 8.16: Plan energy of the classical solvers against the number of components](e3_classical_energy.png){width=4.8}

### 8.5.3 Discussion

Simulated annealing found the exact optimum on all ten instances with 5 components. With 10 components it found the optimum on four of ten instances and was on average 2.2% above it on the others, which indicates that it is a good but not perfect heuristic at the settings used. All plans produced by simulated annealing and by the greedy heuristic were valid at every size.

The greedy plans were consistently worse: 94% higher energy at 5 components, 71% at 10, and between 17% and 24% for 20 to 40 components. The gap narrows as the number of components grows because with many small components an equal-share fill becomes naturally close to balanced, but it does not close. Simulated annealing took 1.55 seconds at 120 variables, so optimisation costs essentially nothing compared with the benefit.

This experiment answers the practical question of which solver the framework should use. Exact enumeration is used when it is feasible, and simulated annealing otherwise. The system selects the lowest-energy valid plan among the solvers that ran, which implements this policy automatically.


## 8.6 Experiment E4: Performance Before and After Migration


### 8.6.1 Algorithm-Level Measurements

Table 8.7 gives the median time of each operation over 30 repetitions and the sizes of the objects exchanged.

{{CSV:e4_algorithms.csv|Table 8.7: Classical and post-quantum algorithms (times in milliseconds, sizes in bytes)|cols=Algorithm,Quantum-safe,Keygen (ms),Encapsulate / Sign (ms),Decapsulate / Verify (ms),Public key (bytes),Ciphertext / Signature (bytes)|rename=Algorithm,Quantum-safe,Keygen,Encaps / Sign,Decaps / Verify,Public key,Ciphertext / Signature|round=3|size=9}}

![Figure 8.17: Key-establishment algorithms: time and size](e4_kem.png){width=5.7}

![Figure 8.18: Signature algorithms: time and size](e4_signature.png){width=5.7}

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

Scanning the migrated version of the application gives a readiness score of 100, with no vulnerable usage, against 42.5 and 14 vulnerable usages before. Figure 8.19 shows the comparison as presented by the dashboard: the crypto spectrum changes from mostly red to entirely teal.

![Figure 8.19: Before-and-after step of the dashboard](ui_after.png){width=5.6}


## 8.7 Experiment E5: Open-Source Projects


### 8.7.1 Method

Five public Python projects that implement or use cryptography were downloaded through the GitHub option of the system at their default branch in October 2026 and analysed with the default settings.

### 8.7.2 Results

{{CSV:e5_repositories.csv|Table 8.9: Analysis of open-source projects (three phases)|cols=Repository,Files,Vulnerable,Modules,Readiness,QUBO variables,Exact energy,Simulated annealing energy,Greedy energy|rename=Repository,Files,Vulnerable usages,Modules,Readiness,Variables,Exact,SA,Greedy|round=3|size=9}}

### 8.7.3 Discussion

All five projects contain quantum-vulnerable cryptography in their non-test code, and their readiness scores lie between 28 and 41. This is expected, since these are libraries whose purpose is to provide RSA, elliptic-curve and JWT functionality; the result confirms that the scanner finds such usage in code it was not written for.

For PyCryptodome, with five affected modules, the optimised plan has an energy of 0.280 against 0.695 for the greedy plan, a reduction of 60%. For Paramiko the reduction is 42%. For the three projects with one or two affected modules there is essentially only one sensible plan and all solvers agree.

Paramiko is an instructive case. Seven of its eight affected modules are reachable from one another through the package's import structure, so the model treats them as mutually dependent and the optimal plan migrates all eight in a single phase. The greedy heuristic splits them and pays a larger imbalance penalty. This shows that the formulation handles circular dependencies correctly. It also exposes a limitation: reachability through imports is a coarse measure of dependency, and when a package's initialisation file imports every module, almost everything appears to depend on everything else. A finer analysis, based on which names are actually used, would give more useful plans for such projects.

Paramiko's plan requires 24 variables with three phases, more than the 20 qubits the simulator handles. The system reported this and used the classical solvers, as designed. Figure 8.20 shows the plan computed for PyCryptodome, which was supplied to the system as a GitHub link.

![Figure 8.20: Optimal three-phase plan computed for the PyCryptodome project](plan_pycryptodome.png){width=5.6}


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


# 9. CONCLUSION

The arrival of large quantum computers will break the public-key cryptography on which present-day software depends, and the standards and deadlines for replacing it are now in place. The difficulty has moved from designing new algorithms to migrating existing systems. This project set out to support that migration for Python software with a single framework that finds vulnerable cryptography, assesses it, recommends replacements, plans the order of migration and measures the outcome, and to examine whether the planning step can be treated as a quantum optimisation problem.

The Adaptive Quantum-Safe Cryptographic Migration Framework developed in this project meets those aims. Its scanner builds a cryptographic inventory by analysing the syntax tree of each source file, which makes it immune to the false matches of text search and able to follow import aliases. Its risk model gives every module a score from a short documented formula that reflects the weakness of the algorithm, the purpose it serves and the context of the module, and that the user can adapt. Its recommender maps every vulnerable usage to the NIST standards FIPS 203, 204 and 205. The whole analysis is presented through a guided dashboard that explains each result in plain language and exports a report.

The central technical contribution is the formulation of phased migration planning as a QUBO problem. The formulation rewards early migration of risky components, forbids migrating a component before one it depends on, and balances effort across phases, using exactly one binary variable per component and phase and no slack variables. A bound on the penalty weight was proved under which every optimal solution is a valid plan, and the bound was confirmed by exhaustive enumeration.

The evaluation supports three conclusions. Optimised plans were consistently better than plans produced by a greedy ordering: by 57% on the case-study application, by up to 60% on open-source projects and by 17% to 94% on random instances. QAOA, simulated at up to 18 qubits, concentrated probability on the optimal plan by a factor of up to 644 over random sampling and, with three layers and the best of 2,048 measurements, found the optimum in every run; it did not, however, outperform simulated annealing, which was two orders of magnitude faster and scaled to 120 variables. Finally, migrating the case-study application to ML-KEM-768 and ML-DSA-65 removed all 14 vulnerable usages and raised its readiness score from 42.5 to 100, with time differences of a few milliseconds and about 5 KB of additional cryptographic data per transfer.

The project therefore shows that the migration to post-quantum cryptography can be planned systematically and automatically from source code, that mathematical optimisation improves the plan, and that the problem can be expressed in a form suitable for quantum optimisers, while establishing honestly that at present the classical solver is the practical one.


#### Key Learnings


- **Discovery is the foundation.** Every later stage depends on the accuracy of the inventory. Analysing program structure instead of text was the single most important design decision.
- **Constraints deserve proof, not tuning.** Penalty weights in QUBO models are commonly chosen by trial and error. Deriving a bound removed a source of silent errors and made the formulation trustworthy.
- **Independent checks build confidence in numerical code.** Comparing solvers with each other, and a fast simulator with a reference simulator, caught errors that would otherwise have gone unnoticed.
- **Quantum results must be reported with their limits.** The most useful statement about QAOA in this project is a precise account of what it achieved and what it did not.
- **Real inputs find real defects.** Running the system on open-source projects revealed problems that the purpose-built sample could not.
- **Explanation is part of the product.** The system became usable by non-specialists only after each step was given a plain-language account of its result.


# 10. FUTURE ENHANCEMENT

The work can be extended in several directions.

1. **More languages.** Scanners for Java, JavaScript, Go and C would make the framework applicable to most enterprise software. Because only the scanner depends on the language, the rest of the pipeline would be reused unchanged.
2. **Validation of the scanner.** Measuring precision and recall against a labelled corpus of projects would quantify the accuracy of discovery and guide the extension of the rule table.
3. **Finer dependency analysis.** Replacing import reachability with an analysis of which functions and data actually flow between modules would give more precise ordering constraints, particularly for packages with circular imports.
4. **Calibration of the risk and effort models.** The coefficients could be calibrated with practitioners or with data from completed migrations, and Mosca's inequality could be incorporated explicitly through the lifetime of the data each component protects.
5. **Constraint-preserving quantum circuits.** Replacing the standard QAOA mixer with an XY mixer would confine the search to assignments with one phase per component, which should raise the probability of valid and optimal plans.
6. **Execution on quantum hardware.** Running the smaller instances on a real quantum processor, with error mitigation, would show how noise affects the results obtained in simulation.
7. **Other quantum and hybrid optimisers.** Quantum annealing and recursive or warm-started variants of QAOA could be compared on the same formulation.
8. **Organisation-level planning.** The model could be extended from modules to applications and services, with team capacity, deadlines and external dependencies such as certificate authorities and partner systems.
9. **Automated code transformation.** For common patterns, such as replacing an ECDH exchange with ML-KEM encapsulation, the framework could propose the code change itself.
10. **Continuous monitoring.** Integrated into a build pipeline, the scanner could track the readiness score over time and prevent new uses of vulnerable algorithms.
11. **Standard inventory formats.** Exporting the inventory as a Cryptography Bill of Materials would allow it to be exchanged with other tools.
12. **Hybrid and protocol-level migration.** The recommender could model hybrid key exchange and the migration of TLS configurations and certificates in more detail.


# 11. REFERENCES

[1] P. W. Shor, "Polynomial-time algorithms for prime factorization and discrete logarithms on a quantum computer," *SIAM Journal on Computing*, vol. 26, no. 5, pp. 1484-1509, 1997.

[2] L. K. Grover, "A fast quantum mechanical algorithm for database search," in *Proceedings of the 28th Annual ACM Symposium on Theory of Computing (STOC)*, 1996, pp. 212-219.

[3] C. Gidney and M. Ekerå, "How to factor 2048 bit RSA integers in 8 hours using 20 million noisy qubits," *Quantum*, vol. 5, p. 433, 2021.

[4] M. Mosca, "Cybersecurity in an era with quantum computers: Will we be ready?," *IEEE Security & Privacy*, vol. 16, no. 5, pp. 38-41, 2018.

[5] National Institute of Standards and Technology, "Module-Lattice-Based Key-Encapsulation Mechanism Standard," FIPS 203, August 2024.

[6] National Institute of Standards and Technology, "Module-Lattice-Based Digital Signature Standard," FIPS 204, August 2024.

[7] National Institute of Standards and Technology, "Stateless Hash-Based Digital Signature Standard," FIPS 205, August 2024.

[8] D. Moody, R. Perlner, A. Regenscheid, A. Robinson and D. Cooper, "Transition to Post-Quantum Cryptography Standards," NIST IR 8547 (Initial Public Draft), November 2024.

[9] D. J. Bernstein and T. Lange, "Post-quantum cryptography," *Nature*, vol. 549, pp. 188-194, 2017.

[10] D. Joseph et al., "Transitioning organizations to post-quantum cryptography," *Nature*, vol. 605, pp. 237-243, 2022.

[11] D. Ott, C. Peikert et al., "Identifying research challenges in post quantum cryptography migration and cryptographic agility," arXiv:1909.07353, 2019.

[12] K. F. Hasan, L. Simpson, M. A. R. Baee, C. Islam, Z. Rahman, W. Armstrong, P. Gauravaram and M. McKague, "A framework for migrating to post-quantum cryptography: Security dependency analysis and case studies," *IEEE Access*, vol. 12, 2024, doi: 10.1109/ACCESS.2024.3360412.

[13] A. I. Weinberg, "Preparing for the post quantum era: Quantum ready architecture for security and risk management (QUASAR) - a strategic framework for cybersecurity," arXiv:2505.17034, 2025.

[14] C. Näther and E. Hirsch, "Hidden ciphers and where to find them: Static discovery and assessment of cryptographic assets in software," arXiv:2608.04857, 2026.

[15] S. Rahaman et al., "CryptoGuard: High precision detection of cryptographic vulnerabilities in massive-sized Java projects," in *Proceedings of the ACM SIGSAC Conference on Computer and Communications Security (CCS)*, 2019, pp. 2455-2472.

[16] S. Krüger, J. Späth, K. Ali, E. Bodden and M. Mezini, "CrySL: An extensible approach to validating the correct usage of cryptographic APIs," in *Proceedings of the 32nd European Conference on Object-Oriented Programming (ECOOP)*, 2018, pp. 10:1-10:27.

[17] A.-K. Wickert, L. Baumgärtner, F. Breitfelder and M. Mezini, "Python crypto misuses in the wild," in *Proceedings of the 15th ACM/IEEE International Symposium on Empirical Software Engineering and Measurement (ESEM)*, 2021, doi: 10.1145/3475716.3484195.

[18] M. Egele, D. Brumley, Y. Fratantonio and C. Kruegel, "An empirical study of cryptographic misuse in Android applications," in *Proceedings of the ACM SIGSAC Conference on Computer and Communications Security (CCS)*, 2013, pp. 73-84.

[19] C. Paquin, D. Stebila and G. Tamvada, "Benchmarking post-quantum cryptography in TLS," in *Post-Quantum Cryptography (PQCrypto 2020)*, Lecture Notes in Computer Science, vol. 12100, Springer, 2020, pp. 72-91.

[20] D. Sikeridis, P. Kampanakis and M. Devetsikiotis, "Post-quantum authentication in TLS 1.3: A performance study," in *Proceedings of the Network and Distributed System Security Symposium (NDSS)*, 2020.

[21] A. Lucas, "Ising formulations of many NP problems," *Frontiers in Physics*, vol. 2, article 5, 2014.

[22] F. Glover, G. Kochenberger and Y. Du, "Quantum bridge analytics I: A tutorial on formulating and using QUBO models," *4OR*, vol. 17, pp. 335-371, 2019.

[23] G. Kochenberger, J.-K. Hao, F. Glover, M. Lewis, Z. Lü, H. Wang and Y. Wang, "The unconstrained binary quadratic programming problem: A survey," *Journal of Combinatorial Optimization*, vol. 28, pp. 58-81, 2014.

[24] E. Farhi, J. Goldstone and S. Gutmann, "A quantum approximate optimization algorithm," arXiv:1411.4028, 2014.

[25] S. Hadfield, Z. Wang, B. O'Gorman, E. G. Rieffel, D. Venturelli and R. Biswas, "From the quantum approximate optimization algorithm to a quantum alternating operator ansatz," *Algorithms*, vol. 12, no. 2, article 34, 2019.

[26] L. Zhou, S.-T. Wang, S. Choi, H. Pichler and M. D. Lukin, "Quantum approximate optimization algorithm: Performance, mechanism, and implementation on near-term devices," *Physical Review X*, vol. 10, article 021067, 2020.

[27] K. Blekos et al., "A review on quantum approximate optimization algorithm and its variants," *Physics Reports*, vol. 1068, pp. 1-66, 2024.

[28] S. Kirkpatrick, C. D. Gelatt and M. P. Vecchi, "Optimization by simulated annealing," *Science*, vol. 220, no. 4598, pp. 671-680, 1983.

[29] M. J. D. Powell, "A direct search optimization method that models the objective and constraint functions by linear interpolation," in *Advances in Optimization and Numerical Analysis*, Kluwer Academic, 1994, pp. 51-67.

[30] A. Javadi-Abhari et al., "Quantum computing with Qiskit," arXiv:2405.08810, 2024.

[31] R. L. Rivest, A. Shamir and L. Adleman, "A method for obtaining digital signatures and public-key cryptosystems," *Communications of the ACM*, vol. 21, no. 2, pp. 120-126, 1978.

[32] W. Diffie and M. E. Hellman, "New directions in cryptography," *IEEE Transactions on Information Theory*, vol. 22, no. 6, pp. 644-654, 1976.

[33] O. Regev, "On lattices, learning with errors, random linear codes, and cryptography," *Journal of the ACM*, vol. 56, no. 6, article 34, 2009.

[34] J. Bos et al., "CRYSTALS-Kyber: A CCA-secure module-lattice-based KEM," in *Proceedings of the IEEE European Symposium on Security and Privacy (EuroS&P)*, 2018, pp. 353-367.

[35] L. Ducas et al., "CRYSTALS-Dilithium: A lattice-based digital signature scheme," *IACR Transactions on Cryptographic Hardware and Embedded Systems*, vol. 2018, no. 1, pp. 238-268, 2018.

[36] D. J. Bernstein et al., "The SPHINCS+ signature framework," in *Proceedings of the ACM SIGSAC Conference on Computer and Communications Security (CCS)*, 2019, pp. 2129-2146.

[37] J. Preskill, "Quantum computing in the NISQ era and beyond," *Quantum*, vol. 2, p. 79, 2018.

[38] M. A. Nielsen and I. L. Chuang, *Quantum Computation and Quantum Information*, 10th anniversary edition, Cambridge University Press, 2010.

[39] D. Stebila and M. Mosca, "Post-quantum key exchange for the Internet and the Open Quantum Safe project," in *Selected Areas in Cryptography (SAC 2016)*, Lecture Notes in Computer Science, vol. 10532, Springer, 2017, pp. 14-37.

[40] C. R. Harris et al., "Array programming with NumPy," *Nature*, vol. 585, pp. 357-362, 2020.

[41] P. Virtanen et al., "SciPy 1.0: Fundamental algorithms for scientific computing in Python," *Nature Methods*, vol. 17, pp. 261-272, 2020.

[42] A. A. Hagberg, D. A. Schult and P. J. Swart, "Exploring network structure, dynamics, and function using NetworkX," in *Proceedings of the 7th Python in Science Conference (SciPy 2008)*, 2008, pp. 11-15.

[43] National Security Agency, "Announcing the Commercial National Security Algorithm Suite 2.0," Cybersecurity Advisory, September 2022.

[44] National Institute of Standards and Technology, National Cybersecurity Center of Excellence, "Migration to Post-Quantum Cryptography: Preparation for Considering the Implementation and Adoption of Quantum Safe Cryptography," NIST SP 1800-38 (Preliminary Draft), 2023.


# 12. PROJECT WORK MAPPING WITH PROGRAMME OUTCOMES

**Course Title:** B.Tech Major Project

**Course Code:** IT3523

**Department:** Information Technology

**Batch Number:** [Batch No.]

**Title of the Project:** Adaptive Quantum-Safe Cryptographic Migration Framework

**Academic Year:** 2026 – 2027

#### Project Performance

TABLE: -
| Classification of Project | Application | Product | Research | Review |
|---|---|---|---|---|
| | ✓ | | ✓ | |

#### Project Course Outcomes (COs)

TABLE: -
| CO No | Course Outcome Statement |
|---|---|
| CO1 | Identify the problem statement by analyzing various domains. |
| CO2 | Design and implement solutions to the computational problems by applying engineering knowledge. |
| CO3 | Present technical report by applying different visualization tools and Evaluation metrics. |
| CO4 | Analyze ethical, environmental, legal and security issues related to computing projects. |

#### Program Outcomes (POs)

TABLE: -
| PO No | Program Outcome Statement |
|---|---|
| PO1 | **Engineering Knowledge:** Apply knowledge of mathematics, natural science, computing, engineering fundamentals and an engineering specialization as specified in WK1 to WK4 respectively to develop to the solution of complex engineering problems. |
| PO2 | **Problem Analysis:** Identify, formulate, review research literature and analyze complex engineering problems reaching substantiated conclusions with consideration for sustainable development. (WK1 to WK4) |
| PO3 | **Design / Development of Solutions:** Design creative solutions for complex engineering problems and design/develop systems/components/processes to meet identified needs with consideration for the public health and safety, whole-life cost, net zero carbon, culture, society and environment as required. (WK5) |
| PO4 | **Conduct Investigations of Complex Problems:** Conduct investigations of complex engineering problems using research-based knowledge including design of experiments, modelling, analysis & interpretation of data to provide valid conclusions. (WK8) |
| PO5 | **Engineering Tool Usage:** Create, select and apply appropriate techniques, resources and modern engineering & IT tools, including prediction and modelling recognizing their limitations to solve complex engineering problems. (WK2 and WK6) |
| PO6 | **The Engineer and The World:** Analyze and evaluate societal and environmental aspects while solving complex engineering problems for its impact on sustainability with reference to economy, health, safety, legal framework, culture and environment. (WK1, WK5, and WK7) |
| PO7 | **Ethics:** Apply ethical principles and commit to professional ethics, human values, diversity and inclusion; adhere to national & international laws. (WK9) |
| PO8 | **Individual & Collaborative Team Work:** Function effectively as an individual, and as a member or leader in diverse/multi-disciplinary teams. |
| PO9 | **Communication:** Communicate effectively and inclusively within the engineering community and society at large, such as being able to comprehend and write effective reports and design documentation, make effective presentations considering cultural, language, and learning differences. |
| PO10 | **Project Management and Finance:** Apply knowledge and understanding of engineering management principles and economic decision-making and apply these to one's own work, as a member and leader in a team, and to manage projects and in multidisciplinary environments. |
| PO11 | **Life Long Learning:** Recognize the need for, and have the preparation and ability for i) independent and life-long learning ii) adaptability to new and emerging technologies and iii) critical thinking in the broadest context of technological change. (WK8) |

#### Program Specific Outcomes (PSOs)

TABLE: -
| PSO No | PSO Statement |
|---|---|
| PSO1 | Organize, maintain and protect IT Infrastructural resources. |
| PSO2 | Design and Develop web, mobile, and smart apps based software solutions to the real world problems. |

## 12.1 Mapping Table

#### CO – PO / PSO Mapping Table (3-High, 2-Moderate, 1-Low)

TABLE: -
| CO/PO | PO1 | PO2 | PO3 | PO4 | PO5 | PO6 | PO7 | PO8 | PO9 | PO10 | PO11 | PSO1 | PSO2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CO1 | 3 | 3 | 2 | 2 | 2 | 2 | | | 2 | | 2 | 3 | 2 |
| CO2 | 3 | 3 | 3 | 3 | 3 | 2 | 2 | 3 | 3 | 3 | 3 | 3 | 3 |
| CO3 | | 2 | 2 | 3 | 3 | | | 2 | 3 | 2 | 2 | 2 | 2 |
| CO4 | | 2 | | 2 | | 3 | 3 | 2 | 2 | 2 | 2 | 3 | 1 |

#### Justification of CO-PO/PSO Mapping

TABLE: -
| PO No | Mapping (HIGH/MEDIUM/LOW) | Justification |
|---|---|---|
| PO1 | 3 | Applied knowledge of cryptography, quantum computing, combinatorial optimisation and programming (Python, Qiskit) to build the migration framework. |
| PO2 | 3 | Reviewed the literature on post-quantum migration, identified that the ordering of migration is left to manual judgement, and formulated it as an optimisation problem. |
| PO3 | 3 | Designed and developed a complete system: scanner, risk model, recommender, QUBO planner, four solvers and a guided dashboard. |
| PO4 | 3 | Conducted experiments on a case-study application, five open-source projects and 150 QAOA runs, with analysis and interpretation of the data and a proof verified exhaustively. |
| PO5 | 3 | Used modern tools such as Python, Qiskit, the cryptography library, NumPy, SciPy, NetworkX, Streamlit and pytest, and stated the limits of quantum simulation. |
| PO6 | 2 | Evaluated the impact of the quantum threat on sectors that hold long-lived confidential data, such as banking, healthcare and government. |
| PO7 | 3 | Reported results honestly, including that the quantum algorithm did not outperform classical methods; analysed code is never executed and only public repositories are read. |
| PO8 | 3 | Worked as a team across design, implementation, testing, experiments and documentation. |
| PO9 | 3 | Prepared the technical report, diagrams, a research paper, a user manual and presentations, and built explanations of every result into the system. |
| PO10 | 2 | Planned the work in increments, used only free open-source software, and included effort estimation in the migration plan itself. |
| PO11 | 3 | Learned emerging technologies independently: the NIST post-quantum standards of 2024, QUBO modelling and the QAOA quantum algorithm. |

TABLE: -
| PSO No | Mapping (1/2/3) | Justification |
|---|---|---|
| PSO1 | 3 | The project protects IT infrastructure directly: it finds quantum-vulnerable cryptography in software and plans its replacement with standardised quantum-safe algorithms. |
| PSO2 | 3 | The project delivers a web-based application that solves a real-world problem and accepts any public Python project as input. |

#### Sustainable Development Goals (SDGs)

TABLE: -
| SDG No | Goal | SDG No | Goal |
|---|---|---|---|
| SDG No 1 | No Poverty | SDG No 10 | Reduced Inequalities |
| SDG No 2 | Zero Hunger | SDG No 11 | Sustainable Cities and Communities |
| SDG No 3 | Good Health and Well-being | SDG No 12 | Responsible Consumption and Production |
| SDG No 4 | Quality Education | SDG No 13 | Climate Action |
| SDG No 5 | Gender Equality | SDG No 14 | Life Below Water |
| SDG No 6 | Clean Water and Sanitation | SDG No 15 | Life on Land |
| SDG No 7 | Affordable and Clean Energy | SDG No 16 | Peace, Justice and Strong Institutions |
| SDG No 8 | Decent Work and Economic Growth | SDG No 17 | Partnerships for the Goals |
| SDG No 9 | Industry, Innovation and Infrastructure | | |

#### Sustainable Development Goals (SDGs) Alignment

TABLE: -
| SDG No | Goal | Relevance to the Project |
|---|---|---|
| 9 | Industry, Innovation and Infrastructure | The project applies new technologies, post-quantum cryptography and quantum optimisation, to keep digital infrastructure secure as quantum computers develop. |
| 11 | Sustainable Cities and Communities | Digital public services such as e-governance and payments depend on encryption; planning their migration keeps them trustworthy. |
| 16 | Peace, Justice and Strong Institutions | Protecting confidential data held by government, legal and financial institutions against future decryption strengthens those institutions. |

{{SIGNATURES}}


# PAPER PREPARED FROM THE PROJECT WORK

The following pages reproduce the research paper prepared from this work.

{{PAPER_PAGES}}
