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

TABLE: Table S4.1: Versions of the software used during development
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
