CENTER: **[ TITLE PAGE ]**

CENTER: This page is reserved for the college title page.

CENTER: Replace it with the title page in the format prescribed by the institution.

PAGEBREAK

CENTER: **[ CERTIFICATE ]**

CENTER: This page is reserved for the bonafide certificate.

CENTER: Replace it with the certificate in the format prescribed by the institution.

PAGEBREAK

CENTER: **[ DECLARATION ]**

CENTER: This page is reserved for the declaration by the candidates.

CENTER: Replace it with the declaration in the format prescribed by the institution.

PAGEBREAK

# Acknowledgement

We express our sincere gratitude to our project guide for the continuous guidance, encouragement and technical direction given to us throughout this project. The regular reviews and the questions raised at each stage shaped both the scope of the work and the way it is reported here.

We thank the Head of the Department and the project coordinators for providing the facilities and the schedule within which this work was carried out, and the members of the project review committee for their observations during the review presentations, several of which led directly to improvements in the system.

We are grateful to the Principal and the management of the institution for the academic environment and the resources made available to us.

We acknowledge the developers and maintainers of the open-source software on which this project is built, in particular the Python `cryptography` library, Qiskit, NumPy, SciPy, NetworkX, pandas, Plotly and Streamlit, and the authors of the open-source projects that were analysed as test subjects. We also acknowledge the National Institute of Standards and Technology, whose published post-quantum standards are the basis of the recommendations made by the system.

Finally, we thank our families and friends for their support during the course of this work.

# Abstract

The public-key algorithms that secure almost all software today, RSA and elliptic-curve cryptography, will be broken by a sufficiently large quantum computer running Shor's algorithm. Encrypted data that is recorded today can be decrypted once such a machine exists, so organisations must replace these algorithms with post-quantum cryptography (PQC) well before that time. In 2024 the National Institute of Standards and Technology published the first PQC standards, ML-KEM (FIPS 203), ML-DSA (FIPS 204) and SLH-DSA (FIPS 205), and proposed that quantum-vulnerable algorithms be deprecated after 2030 and disallowed after 2035.

Migration is difficult because cryptography is spread across many software components that depend on one another. An organisation has to find where vulnerable cryptography is used, decide what should replace it, and decide in which order the components should be migrated. Existing tools support the first two tasks; the third is normally left to manual judgement.

This project presents an Adaptive Quantum-Safe Cryptographic Migration Framework for Python software that addresses all three tasks. A scanner based on abstract-syntax-tree analysis builds a cryptographic inventory of a project from its source code, certificates, key files and dependency list. Each module that uses cryptography is given a risk score from the weakness of its algorithms, the purpose they serve, and the sensitivity and exposure of the module. A rule engine recommends the replacement for every vulnerable usage from the NIST standards. The migration order is then formulated as a Quadratic Unconstrained Binary Optimisation (QUBO) problem in which modules are assigned to migration phases so that high-risk modules are migrated early, no module is migrated before one it depends on, and the work is balanced across phases. A penalty bound is proved under which the minimum-energy solution is always a valid plan.

The QUBO is solved by exact enumeration, a greedy heuristic, simulated annealing and the Quantum Approximate Optimization Algorithm (QAOA), executed on a quantum simulator using Qiskit. The framework is delivered as a guided web dashboard that accepts a sample application, a public GitHub repository, a zip file or a local folder, explains every result in plain language and exports a full report.

The system was evaluated on a purpose-built secure file-transfer application, on five open-source projects and on synthetic problem instances. For the case-study application the scanner found 14 vulnerable usages (13 in five modules and one certificate) and the optimised plan was 57% better than the greedy plan. On the open-source projects optimised plans were up to 60% better than greedy plans. In 150 QAOA runs of up to 18 qubits, QAOA raised the probability of measuring the optimal plan by a mean factor of 644 over uniform sampling at the largest size and, at three circuit layers, returned the optimal plan in every run when the best of 2048 measurements was kept; it did not outperform simulated annealing, which was faster and scaled to 120 variables. Migrating the case-study application to ML-KEM-768 and ML-DSA-65 removed all vulnerable usages, reduced key-generation time from 81 ms to 1.2 ms, and increased the cryptographic data carried by each transfer from 433 to 5573 bytes.

**Keywords:** post-quantum cryptography, cryptographic migration, crypto-agility, cryptographic inventory, QUBO, QAOA, simulated annealing, ML-KEM, ML-DSA, static analysis.

{{CONTENTS}}

# List of Abbreviations

TABLE: -
| Abbreviation | Expansion |
|---|---|
| AES | Advanced Encryption Standard |
| API | Application Programming Interface |
| AST | Abstract Syntax Tree |
| CBOM | Cryptography Bill of Materials |
| COBYLA | Constrained Optimization BY Linear Approximation |
| CRQC | Cryptographically Relevant Quantum Computer |
| CSV | Comma-Separated Values |
| DFD | Data Flow Diagram |
| DH | Diffie-Hellman |
| DSA | Digital Signature Algorithm |
| ECC | Elliptic-Curve Cryptography |
| ECDH | Elliptic-Curve Diffie-Hellman |
| ECDSA | Elliptic-Curve Digital Signature Algorithm |
| FIPS | Federal Information Processing Standard |
| GCM | Galois/Counter Mode |
| HKDF | HMAC-based Key Derivation Function |
| HNDL | Harvest Now, Decrypt Later |
| JWT | JSON Web Token |
| KEM | Key Encapsulation Mechanism |
| MD5 | Message Digest 5 |
| ML-DSA | Module-Lattice-Based Digital Signature Algorithm |
| ML-KEM | Module-Lattice-Based Key-Encapsulation Mechanism |
| NIST | National Institute of Standards and Technology |
| OAEP | Optimal Asymmetric Encryption Padding |
| PEM | Privacy-Enhanced Mail (file format) |
| PQC | Post-Quantum Cryptography |
| PSS | Probabilistic Signature Scheme |
| QAOA | Quantum Approximate Optimization Algorithm |
| QUBO | Quadratic Unconstrained Binary Optimisation |
| RSA | Rivest-Shamir-Adleman |
| SA | Simulated Annealing |
| SHA | Secure Hash Algorithm |
| SLH-DSA | Stateless Hash-Based Digital Signature Algorithm |
| SRS | Software Requirements Specification |
| TLS | Transport Layer Security |
| UI | User Interface |
| UML | Unified Modeling Language |
