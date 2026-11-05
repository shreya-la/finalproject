# CHAPTER 3: System Analysis

## 3.1 Introduction

System analysis establishes what the system must do before deciding how it will do it. This chapter examines the way post-quantum migration is approached at present and the shortcomings of that approach, describes the proposed system and its advantages, studies the feasibility of building it, and specifies the functional and non-functional requirements. The chapter closes with the hardware and software requirements and the process model followed.

## 3.2 Existing System

At present an organisation that wishes to prepare its software for the post-quantum transition typically proceeds as follows.

1. **Manual or semi-automatic inventory.** Developers search the code base for the names of cryptographic algorithms using text search, or run a general-purpose security scanner that reports cryptographic misuse among many other issues. Certificates are listed separately, often from a certificate-management system.
2. **Spreadsheet assessment.** The findings are entered into a spreadsheet. Each system is given a qualitative rating, such as high, medium or low, by the people who know it.
3. **Reference to standards.** An engineer consults the NIST publications to decide which post-quantum algorithm should replace each classical one.
4. **Manual scheduling.** A project manager decides the order of work, usually by sorting the spreadsheet by priority and adjusting by hand for known dependencies.
5. **Separate performance study.** If performance is considered at all, it is studied in a separate exercise, often relying on published figures measured on other hardware.

### 3.2.1 Limitations of the Existing System

- **Text search is inaccurate.** A search for "RSA" or "md5" matches comments, documentation strings and variable names, and misses code in which the library is imported under another name. The result contains both false alarms and omissions.
- **General security scanners answer a different question.** They report insecure use of cryptography. A correct use of RSA-2048 with OAEP padding raises no warning, although it is exactly what must be migrated.
- **Assessment is subjective.** Qualitative ratings depend on who assigns them and cannot be compared across teams or recomputed when circumstances change.
- **Ordering ignores interactions.** Sorting by priority treats components as independent. It cannot guarantee that a component is not scheduled before something it depends on, and it does not balance the workload across phases.
- **The steps are disconnected.** Inventory, assessment, recommendation, scheduling and measurement are done with different tools by different people. When the code changes, the whole exercise must be repeated by hand.
- **No evidence of effect.** There is no direct way to show how the security posture and the performance of an application change as a result of migration.

## 3.3 Proposed System

The proposed system, the Adaptive Quantum-Safe Cryptographic Migration Framework, replaces the disconnected manual steps with a single automated pipeline.

1. **Automated inventory.** The scanner parses Python source into syntax trees, resolves imports, and reports every use of a cryptographic algorithm with its file, line, purpose and key size. Certificates, key files and dependency lists are included.
2. **Quantitative risk assessment.** Each module receives a score from 0 to 100 computed from a documented formula. The two context inputs, sensitivity and exposure, can be adjusted by the user, and every later result is recomputed.
3. **Standards-based recommendation.** A rule engine selects the replacement from FIPS 203, 204 and 205 and gives the reason for each choice.
4. **Optimised planning.** The assignment of modules to phases is formulated as a QUBO problem and solved. The plan respects dependencies by construction and balances effort.
5. **Solver comparison.** Exact, greedy, simulated-annealing and QAOA solutions are shown side by side.
6. **Measured evaluation.** A sample application in legacy and migrated form is scanned and timed on the user's machine.
7. **Guided presentation.** A web dashboard leads the user through the stages, explains each result in plain language and exports a report.

### 3.3.1 Advantages of the Proposed System

- **Accuracy.** Syntax-tree analysis ignores comments and strings and follows import aliases.
- **Relevance.** The scanner is designed for quantum vulnerability and therefore reports correct uses of algorithms that will be broken.
- **Repeatability.** The same input always produces the same inventory, scores and plan. The analysis can be rerun whenever the code changes.
- **Transparency.** Every score and recommendation is produced by a short formula or rule that can be inspected and explained.
- **Better plans.** In the experiments of Chapter 8, optimised plans were up to 60% better than plans produced by a greedy ordering under the same objective.
- **Integration.** One tool covers the whole path from source code to plan and evidence.
- **Accessibility.** The dashboard requires no knowledge of cryptography or optimisation to operate, and a glossary explains every technical term.

TABLE: Table 3.1: Comparison of the existing and proposed systems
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

## 3.4 Feasibility Study

A feasibility study determines whether the proposed system can be built and used with the resources available. Four aspects were examined.

### 3.4.1 Technical Feasibility

The technical question is whether each part of the system can be implemented with available technology.

- **Scanning.** Python's standard library includes the `ast` module, which parses source code into a syntax tree. No external parser is needed.
- **Post-quantum algorithms.** Since version 48 (May 2026), the standard Python `cryptography` library provides ML-KEM and ML-DSA through OpenSSL 3.5 and later, and ships prebuilt packages for Windows, Linux and macOS. This was verified before implementation began. SLH-DSA is available from the `slh-dsa` package, which also provides prebuilt packages.
- **Quantum simulation.** Qiskit installs with a single command and includes a state-vector simulator. Simulating n qubits requires storing 2^n complex numbers; 20 qubits need about 16 megabytes, which is well within the memory of a laptop. No quantum hardware or cloud account is needed.
- **Optimisation.** NumPy and SciPy provide the numerical routines for the QUBO matrix, simulated annealing and the COBYLA optimiser.
- **User interface.** Streamlit builds interactive web applications in pure Python.

All components are therefore technically feasible on an ordinary laptop. The one technical limit, the number of qubits that can be simulated, is handled by design: larger problems are solved by the classical solvers and the user is informed.

### 3.4.2 Economic Feasibility

Every software component used is open source and free of charge: Python, `cryptography`, Qiskit, NumPy, SciPy, NetworkX, pandas, Plotly, Streamlit and pytest. No licences, cloud services or special hardware are required. The system runs on the laptops already available to the project team. The only cost is development time. The project is therefore economically feasible.

### 3.4.3 Operational Feasibility

Operational feasibility concerns whether the intended users can operate the system. Installation on Windows consists of installing Python and double-clicking one script; starting the system is a second double-click. The dashboard presents the analysis as a sequence of numbered steps with Back and Next buttons, each step states what it does and what the result means, and a default sample project allows the system to be explored without any preparation. Analysing a real project requires only pasting a GitHub link or selecting a folder. The system is therefore operationally feasible for users who are not specialists in cryptography.

### 3.4.4 Schedule Feasibility

The work divides into modules with clear interfaces that could be developed and tested independently: scanner, risk scorer, recommender, QUBO builder, solvers, benchmark, sample application and dashboard. This allowed the modules to be completed in sequence within the project period, with testing carried out alongside implementation.

## 3.5 Requirements Specification

### 3.5.1 Functional Requirements

TABLE: Table 3.2: Functional requirements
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

### 3.5.2 Non-Functional Requirements

TABLE: Table 3.3: Non-functional requirements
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

### 3.5.3 User Characteristics

Three kinds of user are anticipated.

- **Security analysts and developers**, who want to know where vulnerable cryptography is in a code base and what to do about it. They use the inventory, the replacement list and the plan.
- **Project managers**, who want a phased schedule and an estimate of effort. They use the plan and the summary report.
- **Students and examiners**, who want to understand the approach. They use the explanations, the glossary and the solver comparison.

### 3.5.4 Assumptions and Dependencies

- The project to be analysed is written in Python and uses one or more of the supported cryptographic libraries.
- Algorithms are selected in the source code through direct calls; algorithms chosen at run time from configuration are not visible to static analysis.
- Dependencies between components are adequately represented by import relationships.
- The risk and effort models are heuristic estimates intended for relative comparison, not absolute measurements.

## 3.6 Hardware and Software Requirements

TABLE: Table 3.4: Hardware requirements
| Item | Minimum | Recommended |
|---|---|---|
| Processor | Dual-core, 2 GHz | Quad-core or better |
| Memory | 4 GB | 8 GB |
| Disk space | 1 GB free | 2 GB free |
| Display | 1280 x 720 | 1920 x 1080 |
| Network | Required for installation and the GitHub option only | Broadband |

TABLE: Table 3.5: Software requirements
| Item | Requirement |
|---|---|
| Operating system | Windows 10 or 11, Linux, or macOS |
| Language | Python 3.11 or later |
| Cryptography | `cryptography` 48 or later (ML-KEM, ML-DSA), `slh-dsa` |
| Quantum computing | Qiskit 2.0 or later |
| Numerical libraries | NumPy 2.0, SciPy 1.13, pandas 2.2, NetworkX 3.3 or later |
| User interface | Streamlit 1.50 or later, Plotly 5.24 or later |
| Plotting | Matplotlib 3.9 or later |
| Testing | pytest 8 or later |
| Browser | Any current version of Chrome, Edge or Firefox |

## 3.7 Process Model

The project followed an incremental process. The system was divided into increments, each of which delivered a working, tested part of the pipeline.

1. **Increment 1: core analysis.** Knowledge base, scanner, risk scorer and recommender, verified on hand-written test files.
2. **Increment 2: optimisation.** QUBO builder and the four solvers, verified by comparing the solvers with each other and with brute-force enumeration.
3. **Increment 3: evidence.** The sample application in two versions and the benchmark module.
4. **Increment 4: presentation.** The pipeline module, the dashboard, the GitHub download module, and later the redesign of the dashboard as a guided sequence with explanations.
5. **Increment 5: evaluation.** The experiment script, the extended experiments and the documentation.

An incremental model was chosen because the later parts depend on the outputs of the earlier ones, and because it allowed each part to be demonstrated at project reviews as it was completed. Feedback from the reviews was incorporated in later increments; the guided dashboard, the GitHub input and the plain-language explanations were all added in response to such feedback.

## 3.8 Summary

This chapter analysed the current manual approach to migration planning and identified its limitations, described the proposed system and its advantages, established that the system is technically, economically, operationally and schedule feasible, and specified twenty functional and eleven non-functional requirements. The next chapter presents the theory needed to understand the design.
