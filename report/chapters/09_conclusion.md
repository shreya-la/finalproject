# CHAPTER 9: Conclusion and Future Scope

## 9.1 Conclusion

The arrival of large quantum computers will break the public-key cryptography on which present-day software depends, and the standards and deadlines for replacing it are now in place. The difficulty has moved from designing new algorithms to migrating existing systems. This project set out to support that migration for Python software with a single framework that finds vulnerable cryptography, assesses it, recommends replacements, plans the order of migration and measures the outcome, and to examine whether the planning step can be treated as a quantum optimisation problem.

The Adaptive Quantum-Safe Cryptographic Migration Framework developed in this project meets those aims. Its scanner builds a cryptographic inventory by analysing the syntax tree of each source file, which makes it immune to the false matches of text search and able to follow import aliases. Its risk model gives every module a score from a short documented formula that reflects the weakness of the algorithm, the purpose it serves and the context of the module, and that the user can adapt. Its recommender maps every vulnerable usage to the NIST standards FIPS 203, 204 and 205. The whole analysis is presented through a guided dashboard that explains each result in plain language and exports a report.

The central technical contribution is the formulation of phased migration planning as a QUBO problem. The formulation rewards early migration of risky components, forbids migrating a component before one it depends on, and balances effort across phases, using exactly one binary variable per component and phase and no slack variables. A bound on the penalty weight was proved under which every optimal solution is a valid plan, and the bound was confirmed by exhaustive enumeration.

The evaluation supports three conclusions. Optimised plans were consistently better than plans produced by a greedy ordering: by 57% on the case-study application, by up to 60% on open-source projects and by 17% to 94% on random instances. QAOA, simulated at up to 18 qubits, concentrated probability on the optimal plan by a factor of up to 644 over random sampling and, with three layers and the best of 2,048 measurements, found the optimum in every run; it did not, however, outperform simulated annealing, which was two orders of magnitude faster and scaled to 120 variables. Finally, migrating the case-study application to ML-KEM-768 and ML-DSA-65 removed all 14 vulnerable usages and raised its readiness score from 42.5 to 100, with time differences of a few milliseconds and about 5 KB of additional cryptographic data per transfer.

The project therefore shows that the migration to post-quantum cryptography can be planned systematically and automatically from source code, that mathematical optimisation improves the plan, and that the problem can be expressed in a form suitable for quantum optimisers, while establishing honestly that at present the classical solver is the practical one.

## 9.2 Key Learnings

- **Discovery is the foundation.** Every later stage depends on the accuracy of the inventory. Analysing program structure instead of text was the single most important design decision.
- **Constraints deserve proof, not tuning.** Penalty weights in QUBO models are commonly chosen by trial and error. Deriving a bound removed a source of silent errors and made the formulation trustworthy.
- **Independent checks build confidence in numerical code.** Comparing solvers with each other, and a fast simulator with a reference simulator, caught errors that would otherwise have gone unnoticed.
- **Quantum results must be reported with their limits.** The most useful statement about QAOA in this project is a precise account of what it achieved and what it did not.
- **Real inputs find real defects.** Running the system on open-source projects revealed problems that the purpose-built sample could not.
- **Explanation is part of the product.** The system became usable by non-specialists only after each step was given a plain-language account of its result.

## 9.3 Future Scope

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
