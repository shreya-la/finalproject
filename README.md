# Adaptive Quantum-Safe Cryptographic Migration Framework

Finds quantum-vulnerable cryptography (RSA, ECC, DH, weak hashes and ciphers) in a Python project,
recommends NIST post-quantum replacements, and produces an optimised, phased migration plan.
The plan is formulated as a QUBO problem and solved with classical methods and with QAOA on a
quantum simulator. A sample application is included in both its legacy and migrated form to
measure security and performance before and after migration.

## Run it on Windows

1. Install Python 3.11 or newer from <https://www.python.org/downloads/>. On the first installer
   screen tick **Add python.exe to PATH**.
2. Double-click `setup.bat` (once; needs internet; takes a few minutes).
3. Double-click `run.bat`. The dashboard opens in the browser at <http://localhost:8501>.

No compiler, Docker, quantum hardware or online account is needed. After setup it works offline.

On Linux or macOS:

```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run dashboard/app.py
```

## Using the dashboard

The dashboard is a guided walk-through. The **Start** page explains the problem and asks for a project;
**Next** and **Back** move through six steps and a summary. Every step states what it does, shows the
result, and then says in plain language what the result means. The **Glossary** button (top right)
explains every technical term.

| Project source | Use it for |
|---|---|
| Sample app | The included demo, before and after migration. Works offline |
| GitHub link | Paste the URL of any public repository with Python code. Needs internet |
| Zip file | A zipped project |
| Folder | A project folder on this computer |

A GitHub link can be `https://github.com/owner/repo`, a branch link ending in `/tree/branch`, or just
`owner/repo`. Only the source archive is downloaded; nothing from it is executed, and Git is not needed.

| Step | What it shows |
|---|---|
| 1 Scan | Readiness score and crypto spectrum; the full inventory with file and line (CSV/JSON download) |
| 2 Risk | Risk score per module and the dependency map; sensitivity and exposure can be edited |
| 3 Replace | The PQC replacement for each algorithm, with the standard and the reason |
| 4 Plan | The phased migration plan, built automatically; phases and priorities under Advanced settings |
| 5 Solvers | Exact, greedy and simulated annealing compared; a button runs QAOA on the simulator |
| 6 Before and after | The sample app before and after migration: readiness, speed and size |
| Summary | Everything in one page, with a downloadable HTML report |

Setting the environment variable `QSMF_HOSTED=1` hides the Folder option, for use on a public server.

## Project layout

```
qsmf/                the framework
  knowledge.py       which algorithms are broken by quantum computers, and how
  scanner.py         finds crypto usage in code, certificates and requirements.txt
  risk.py            groups findings into components; risk and effort scores
  recommender.py     rule engine: classical algorithm -> PQC replacement
  qubo.py            the QUBO formulation of migration planning
  solvers.py         exact, greedy, simulated annealing, QAOA
  pipeline.py        runs the steps in order
  fetch.py           downloads a public GitHub repository for scanning
  benchmark.py       timing and size measurements
sample_app/legacy/   secure file transfer using RSA, ECDH, ECDSA, AES-128, MD5, SHA-1
sample_app/migrated/ the same app using ML-KEM-768, ML-DSA-65, AES-256, SHA-256
dashboard/app.py     the web dashboard (ui.py: styles and HTML blocks; explain.py: glossary and
                     the plain-language text for each step)
experiments/         script that regenerates every table and figure
paper/               the research paper (LaTeX source, figures, built PDF)
tests/               automated tests
docs/WALKTHROUGH.md  plain-language explanation of every module
```

## Other commands

Run these from the project folder (on Windows use `.venv\Scripts\python` in place of `.venv/bin/python`).

```
.venv/bin/python -m pytest -q                         # run the tests (or double-click test.bat)
.venv/bin/python experiments/run_experiments.py       # regenerate results into experiments/results/
.venv/bin/python -m sample_app.legacy.main            # run the sample app, legacy version
.venv/bin/python -m sample_app.migrated.main          # run the sample app, migrated version
```

## Research paper

`paper/paper.tex` is the paper in IEEE conference format; `paper/paper.pdf` is the built copy.
Its QAOA table and the numbers quoted in the text are generated from the experiment results:

```
.venv/bin/python experiments/run_experiments.py     # about 40 minutes; --only qaoa reruns one experiment
.venv/bin/python paper/make_tables.py               # writes paper/generated/ and copies the figures
```

To build the PDF, upload the `paper` folder to Overleaf (free) or run `tectonic paper.tex` inside it.
Before submission, replace the author placeholders and check the venue's template and AI-disclosure policy.

## Project report

`report/Project_Report.docx` (and `.pdf`) is the project report in the college's format: twelve chapters,
a border on every page, the project title in the header and the college name with the page number in the
footer. To rebuild after a change (needs LibreOffice for the PDF step, about six minutes):

```
.venv/bin/python report/make_figures.py
.venv/bin/python report/build_college.py
```

Names, roll numbers, guide, department and year are set at the top of `report/build_college.py`.
The chapter text is in `report/chapters/*.md` and `report/college/*.md`; the build script arranges it into
the college's chapter order and renumbers sections, figures and tables. `report/old_format/` holds the
earlier 212-page version in a general layout.

## Limits to state honestly

- QAOA runs on a classical simulator and is limited to 20 qubits (for example 6 components x 3 phases).
  Larger projects are planned with the classical solvers, and the dashboard says so.
- At these sizes QAOA does not outperform the classical solvers; the project compares them.
- Risk and effort scores are heuristic models, documented in `qsmf/risk.py`, not measurements.
- Test code (`tests/` folders, `test_*.py`) is left out of the inventory, since it is not shipped.
- The scanner covers Python source, PEM certificates/keys and `requirements.txt`. It recognises the
  libraries listed in `qsmf/scanner.py`; crypto called through other libraries is not detected.
- The framework plans the migration. The code change itself is demonstrated on the sample app,
  not performed automatically on arbitrary projects.
# finalyear-project
