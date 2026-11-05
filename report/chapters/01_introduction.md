# CHAPTER 1: Introduction

## 1.1 Overview

Modern software depends on cryptography at almost every point where data is stored or moved. When a user opens a banking application, a secure connection is negotiated with a key-exchange algorithm, the server proves its identity with a digital signature, and the data that follows is protected with a symmetric cipher. The same building blocks protect software updates, electronic payments, messaging, medical records and government systems. For three decades the public-key part of this machinery has been provided by two families of algorithms: RSA, whose security rests on the difficulty of factoring large integers, and elliptic-curve cryptography (ECC), whose security rests on the difficulty of the elliptic-curve discrete logarithm problem.

Both problems are hard for ordinary computers. Neither is hard for a quantum computer. In 1994 Peter Shor described a quantum algorithm that factors integers and computes discrete logarithms in polynomial time. A quantum computer large and reliable enough to run Shor's algorithm against the key sizes in use today does not yet exist, but progress in quantum hardware and in the efficiency of the algorithm has been steady, and published resource estimates for breaking RSA-2048 have fallen by orders of magnitude over the past decade. Such a machine is usually called a cryptographically relevant quantum computer (CRQC).

The threat is not confined to the future. An adversary can record encrypted traffic today and store it until a CRQC becomes available, an attack known as "harvest now, decrypt later" (HNDL). Any information that must remain confidential for many years, such as health records, state secrets, intellectual property or long-lived credentials, is therefore already at risk if it is protected only by RSA or ECC key exchange.

The response of the cryptographic community has been to design post-quantum cryptography (PQC): algorithms that run on ordinary computers but rest on mathematical problems for which no efficient quantum algorithm is known. After an eight-year public evaluation, the National Institute of Standards and Technology (NIST) published the first three PQC standards in August 2024: ML-KEM (FIPS 203) for key establishment, and ML-DSA (FIPS 204) and SLH-DSA (FIPS 205) for digital signatures. In its draft transition report, NIST IR 8547, NIST proposes that quantum-vulnerable public-key algorithms be deprecated after 2030 and disallowed after 2035.

The standards exist; the remaining problem is migration. This project builds a framework that helps an organisation carry out that migration for software written in Python, and studies whether a quantum optimisation algorithm can help to plan it.

## 1.2 Motivation

Replacing a cryptographic algorithm sounds like a small change, but in practice it is one of the slowest kinds of change in software engineering. Earlier transitions, from DES to AES, from MD5 and SHA-1 to SHA-2, and from SSL to modern TLS, each took more than a decade, and remnants of the old algorithms are still found in production systems. The post-quantum transition is larger than any of these, for four reasons.

- **Scale.** Every use of public-key cryptography is affected: key exchange, encryption, digital signatures, certificates and the protocols built on them.
- **Invisibility.** Most organisations do not know where cryptography is used in their systems. It is buried in application code, in libraries, in configuration files and in certificates. A migration cannot begin without an inventory.
- **Interdependence.** Components that use cryptography depend on each other. A module that wraps keys cannot be migrated before the module that generates those keys, and a client cannot switch to a new algorithm before the server understands it.
- **Cost.** Post-quantum algorithms have different performance characteristics. Keys, ciphertexts and signatures are larger, sometimes by a factor of fifty, and the effect on a particular application must be measured before it is deployed.

Because of these factors, an organisation must decide the order in which to migrate. The most exposed and most sensitive components should be migrated first, but the order must respect the dependencies between components, and the work in each phase must fit the capacity of the team. Today this decision is usually made by hand with a spreadsheet or a priority matrix. It is, however, a combinatorial optimisation problem: with five components and three phases there are 243 possible plans, with ten components there are 59,049, and with twenty there are more than three billion.

Combinatorial optimisation is also one of the application areas most often proposed for quantum computers. Algorithms such as the Quantum Approximate Optimization Algorithm (QAOA) take problems written in a standard binary form called QUBO. This suggests an interesting question, which is the research motivation of this project: can the task of planning the migration away from quantum-vulnerable cryptography itself be written as a QUBO problem and solved with a quantum algorithm, and how does such a solution compare with classical methods?

## 1.3 Problem Statement

Organisations that must migrate their software from quantum-vulnerable cryptography to post-quantum cryptography lack an integrated tool that:

1. discovers where cryptographic algorithms are used in the source code, certificates and dependencies of a project, with file and line precision;
2. assesses how urgent each usage is, taking into account the weakness of the algorithm, the purpose it serves, and the sensitivity and exposure of the component;
3. recommends the appropriate standardised post-quantum replacement for each usage;
4. computes an optimised, phased migration order that respects the dependencies between components and balances effort; and
5. demonstrates, with measurements, the effect of migration on security and performance.

The problem addressed by this project is to design, implement and evaluate such a framework for Python software, to formulate the migration-ordering task as a QUBO problem, and to compare classical solvers and QAOA on that problem.

## 1.4 Objectives

The objectives of the project are:

1. To build a static scanner that identifies the use of quantum-vulnerable and classically weak cryptographic algorithms in Python source code, in certificate and key files, and in dependency lists, and produces a cryptographic inventory.
2. To define a risk model that assigns each component a risk score reflecting algorithm weakness, usage, sensitivity and exposure, and to derive the dependencies between components from the project's import structure.
3. To implement a rule-based recommender that maps each vulnerable usage to a replacement from NIST FIPS 203, FIPS 204 and FIPS 205, adapting the parameter set to the component's context.
4. To formulate phased migration planning as a QUBO problem, to prove a condition under which its optimal solutions are valid plans, and to implement the formulation.
5. To solve the QUBO with exact enumeration, a greedy heuristic, simulated annealing and QAOA on a quantum simulator, and to compare the solvers on solution quality and time.
6. To build a sample application in a legacy version and a migrated version, and to measure security and performance before and after migration.
7. To deliver the system as an easy-to-use web dashboard that explains each result in plain language and exports a report.

## 1.5 Scope of the Project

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

## 1.6 Proposed Solution in Brief

The proposed system is a pipeline of six stages, illustrated in Figure 1.1.

![Figure 1.1: Overview of the proposed framework](architecture.png){width=5.4}

1. **Scanner.** Each Python file is parsed into an abstract syntax tree. Import statements are followed so that every call can be resolved to its fully qualified name, which is matched against a table of rules. Certificates, key files and the dependency list are also read. The output is a cryptographic inventory.
2. **Risk scorer.** Findings are grouped by module. Each module becomes a component with a risk score between 0 and 100 and an estimated migration effort. Dependencies between components are derived from the import graph.
3. **Recommender.** A rule engine selects the post-quantum replacement for each vulnerable finding.
4. **QUBO builder.** The assignment of components to migration phases is encoded as a QUBO matrix.
5. **Solvers.** The QUBO is solved exactly, greedily, by simulated annealing and by QAOA.
6. **Plan and evaluation.** The lowest-energy valid plan is presented, the solvers are compared, and the effect of migration is measured on the sample application.

The whole pipeline is operated through a web dashboard that guides the user through the stages in order.

## 1.7 Contributions

The main contributions of this project are the following.

- A formulation of phased post-quantum migration planning as a QUBO problem containing risk, dependency and workload-balance terms. The workload term is written so that it needs no additional slack variables, which keeps the number of qubits equal to the number of components multiplied by the number of phases.
- A proof of a bound on the penalty weight under which every minimum-energy solution of the QUBO is a valid migration plan, together with tests that confirm the bound exhaustively on small instances.
- A complete, working framework for Python projects that covers discovery, risk assessment, recommendation, planning and evaluation, with 55 automated tests.
- An experimental comparison of four solvers, including QAOA with up to 18 qubits, on synthetic instances, on five open-source projects and on a case-study application, reported together with the limitations of the quantum approach.
- A case-study application implemented in both classical and post-quantum cryptography, with measurements of the difference.

## 1.8 Methodology

The project followed an iterative development methodology with five stages.

1. **Study.** The quantum threat, the NIST post-quantum standards, existing migration frameworks, static analysis of cryptographic code, QUBO modelling and QAOA were studied from the published literature (Chapter 2 and Chapter 4).
2. **Analysis and design.** Requirements were written down, the system was decomposed into independent modules with defined interfaces, and the QUBO formulation was derived on paper and checked on small examples (Chapter 3 and Chapter 5).
3. **Implementation.** The modules were implemented in Python one at a time, each with its own unit tests, and then integrated through a pipeline module and a dashboard (Chapter 6).
4. **Verification.** Automated tests were written for every module, including tests that compare the solvers against each other and against a brute-force check of every possible bit string on small instances (Chapter 7).
5. **Evaluation.** Experiments were run on the case-study application, on open-source projects and on random instances, and the results were analysed (Chapter 8).

## 1.9 Organisation of the Report

The remainder of this report is organised as follows.

- **Chapter 2** surveys the literature on the quantum threat, post-quantum standards, migration frameworks, detection of cryptography in code, and quantum optimisation.
- **Chapter 3** analyses the existing and proposed systems, examines feasibility and specifies the requirements.
- **Chapter 4** presents the theoretical background: classical and post-quantum cryptography, Shor's and Grover's algorithms, QUBO, the Ising model, simulated annealing and QAOA.
- **Chapter 5** describes the design of the system, including the architecture, the data flow and UML diagrams, and the QUBO formulation with its proof.
- **Chapter 6** describes the implementation of every module.
- **Chapter 7** describes the testing strategy and the test results.
- **Chapter 8** presents and discusses the experimental results.
- **Chapter 9** concludes the report and identifies future work.
- The **appendices** contain the complete source code, the user manual, sample outputs, the research paper prepared from this work and a function reference.
