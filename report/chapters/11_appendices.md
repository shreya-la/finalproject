# APPENDIX A: Source Code

This appendix lists the complete source code of the project: the framework package, the dashboard, both versions of the sample application, the experiment script and the automated tests. The files are listed in the order in which they are described in Chapter 6.

{{CODE_LISTING}}

# APPENDIX B: User Manual

## B.1 Installation on Windows

1. Install Python 3.11 or later from python.org. On the first screen of the installer, tick the box "Add python.exe to PATH".
2. Copy the project folder to the computer.
3. Double-click `setup.bat`. A window opens, creates a private Python environment inside the project folder and downloads the required libraries. This needs an internet connection and takes a few minutes. It is done once.
4. Double-click `run.bat`. The dashboard opens in the default web browser at the address http://localhost:8501. Keep the black window open while using the dashboard; closing it stops the system.

No compiler, quantum hardware or online account is required. After installation the system works without an internet connection, except for the GitHub option.

## B.2 Installation on Linux and macOS

Open a terminal in the project folder and run:

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run dashboard/app.py
```

## B.3 The Start Page

The start page (Figure B.1) explains the problem, what the tool does and how to use it, and asks for a project. Four sources are offered.

- **Sample app.** The included file-transfer application, in its version before migration or after migration. This works without internet and is the best way to learn the tool.
- **GitHub link.** Paste the address of a public repository containing Python code, for example `https://github.com/owner/repository`, and press Download. A branch address ending in `/tree/branch` and the short form `owner/repository` are also accepted. Only the source archive is downloaded; nothing from it is run.
- **Zip file.** Upload a zip archive of a project.
- **Folder.** Type the path of a project folder on the computer.

When a project is ready, a green message confirms it and the Next button becomes active.

![Figure B.1: Start page](ui_start.png){width=5.6}

## B.4 Step 1: Scan

The scan step (Figure 8.1) shows the quantum-readiness score from 0 to 100, the number of files scanned, the number of cryptographic usages, how many are vulnerable and how many modules are affected. The crypto spectrum shows one bar per usage: red for algorithms broken by Shor's algorithm, orange for algorithms that are already weak, amber for symmetric keys weakened by Grover's algorithm and teal for quantum-safe algorithms. The box "What this means" states the result in words. Three sections can be opened for detail: charts of the algorithms found, the full inventory with file and line (downloadable as CSV or JSON), and the libraries to review.

## B.5 Step 2: Risk

The risk step (Figure B.2) shows the risk score of each module and a map of which module must wait for which. To correct the context of a module, open "Adjust sensitivity and exposure" and change the values (1 low, 2 medium, 3 high). Sensitivity is how secret the data handled by the module is; exposure is how reachable the module is from outside. All later steps are recomputed.

![Figure B.2: Risk step](ui_risk.png){width=5.6}

## B.6 Step 3: Replace

The replace step (Figure 8.3) lists each algorithm found and its replacement, with the number of places it occurs. Opening "Every replacement, with file, line and reason" shows each occurrence and why that replacement was chosen. The list can be downloaded as CSV.

## B.7 Step 4: Plan

The plan step (Figure 8.4) builds the migration plan automatically and shows one lane per phase, with the modules to be migrated in that phase, their risk and their estimated effort. "Advanced settings" allows the number of phases (2 to 4), the priority given to fixing risky modules early, the priority given to equal workload, and the classical solvers to be changed. The plan can be viewed as a table and downloaded, and the QUBO matrix behind it can be inspected.

## B.8 Step 5: Solvers

The solvers step (Figure B.3) compares the solvers on the energy of their plans and on run time. To run the quantum solver, choose the number of circuit layers and press "Run QAOA on the quantum simulator". This takes from a few seconds to about a minute depending on the size of the problem. The numbers shown afterwards are the number of qubits, the approximation ratio, and the chances that a single measurement gives the best plan or a valid plan. If the problem needs more than 20 qubits, a message explains that QAOA cannot run and suggests reducing the number of phases.

![Figure B.3: Solvers step after running QAOA](ui_solvers.png){width=5.6}

## B.9 Step 6: Before and After

This step (Figure 8.13) compares the two versions of the sample application. The two strips show the cryptographic usages of each version. Pressing "Measure speed and size on this computer" times the classical and post-quantum algorithms and the application itself; the results appear as charts and, on request, as tables that can be downloaded.

## B.10 Summary and Report

The summary page (Figure B.4) collects the conclusions of every step. "Download full report (HTML)" saves a self-contained report (Figure B.5) containing the explanations and all tables, which can be opened in any browser and printed.

![Figure B.4: Summary page](ui_summary.png){width=5.6}

![Figure B.5: Downloaded HTML report](ui_report.png){width=5.6}

## B.11 Glossary

The Glossary button at the top right of every page opens a list of the technical terms used, grouped under the threat, the replacements, this tool and the planning maths (Figure B.6). Each term has a one-line explanation followed by a longer one.

![Figure B.6: Glossary](ui_glossary.png){width=5.6}

## B.12 Other Commands

TABLE: Table B.1: Commands available from the project folder
| Purpose | Command (Windows) |
|---|---|
| Run the automated tests | Double-click `test.bat`, or `.venv\Scripts\python -m pytest -q` |
| Run the legacy sample application | `.venv\Scripts\python -m sample_app.legacy.main` |
| Run the migrated sample application | `.venv\Scripts\python -m sample_app.migrated.main` |
| Regenerate all experimental results | `.venv\Scripts\python experiments\run_experiments.py` |
| Regenerate one experiment | `.venv\Scripts\python experiments\run_experiments.py --only qaoa` |
| Rebuild this report | `.venv\Scripts\python report\make_figures.py` then `report\build_report.py` |

## B.13 Troubleshooting

TABLE: Table B.2: Common problems and solutions
| Problem | Cause | Solution |
|---|---|---|
| "Python was not found" during setup | Python is not installed or not on the PATH | Reinstall Python and tick "Add python.exe to PATH" |
| Setup stops with a download error | No internet connection | Connect to the internet and run `setup.bat` again |
| The browser does not open | Browser blocked or not set as default | Open http://localhost:8501 manually |
| "was not found" for a GitHub link | The link is wrong or the repository is private | Check the link; only public repositories can be read |
| "Could not reach GitHub" | No internet connection | Use the sample app, a zip file or a folder |
| Score of 100 for a project known to use cryptography | The project uses a library outside the scanner's rule list, or contains no Python | Read the "What this means" box; a clean result is not proof of safety |
| QAOA cannot run | The plan needs more than 20 qubits | Reduce the number of phases in step 4, or use the classical solvers |

# APPENDIX C: Sample Outputs

## C.1 Cryptographic Inventory of the Case-Study Application

{{CSV:sample_inventory.csv|Table C.1: Inventory produced by the scanner for the legacy case-study application|size=9}}

## C.2 Replacements for the Case-Study Application

{{CSV:sample_replacements.csv|Table C.2: Replacements recommended for the legacy case-study application|size=9}}

## C.3 Output of the Sample Application

Running the two versions of the sample application from the command line prints the following.

```
> python -m sample_app.legacy.main
[sample_app.legacy] delivered report.txt: 4200 bytes, crypto overhead 433 bytes

> python -m sample_app.migrated.main
[sample_app.migrated] delivered report.txt: 4200 bytes, crypto overhead 5573 bytes
```

## C.4 Output of the Automated Tests

```
> python -m pytest -q
.......................................................                  [100%]
55 passed in 44.96s
```

## C.5 Raw Results of the QAOA Experiment

{{CSV:e2_qaoa_raw.csv|Table C.3: Individual QAOA runs of experiment E2|cols=Qubits,Seed,Layers p,Approximation ratio,P(optimal),P(valid),Amplification,Found optimum,Time (s)|rename=Qubits,Instance,p,Approx. ratio,P(optimal),P(valid),Amplification,Found,Time (s)|round=4|size=8.5}}

## C.6 Raw Results of the Classical Solver Experiment

{{CSV:e3_classical_raw.csv|Table C.4: Individual runs of experiment E3|cols=Components,Seed,Exact energy,SA energy,SA optimal,SA time (s),Greedy energy,Greedy excess over SA (%)|rename=Components,Instance,Exact energy,SA energy,SA optimal,SA time (s),Greedy energy,Greedy excess (%)|round=4|size=8.5}}

# APPENDIX D: Research Paper

The following pages reproduce the research paper prepared from this work, "Planning the Migration to Post-Quantum Cryptography as a QUBO Problem: An Adaptive Framework Evaluated with QAOA and Classical Solvers", in IEEE conference format.

{{PAPER_PAGES}}

# APPENDIX E: Function Reference

This appendix lists every function and class of the framework and the dashboard, module by module, with its parameters and purpose. It is generated from the source code, so it always matches the implementation in Appendix A.

{{API_REFERENCE}}
