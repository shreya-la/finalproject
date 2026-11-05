[[INTEGRATION]]
Integration testing checks that the modules work correctly together. Three integration paths were tested.

- **Scan to plan.** The pipeline was run on the legacy sample application from scanning through to planning. The test checks that five components are found, that a valid plan is produced with one row per component, and that no component is scheduled before a component it depends on.
- **Application modules.** In both versions of the sample application the key store, key exchange, envelope, signing and integrity modules are exercised together by sending a file from one user to another and receiving it. The file must arrive intact, and a package whose signature has been altered by one bit must be rejected.
- **Fallback between solvers.** A problem too large for the quantum simulator is passed through the pipeline. The test checks that QAOA is refused with a clear notice and that the classical solvers still deliver a valid plan.

These tests are part of the automated suite listed in the previous section, in the files for the planner and for the applications.

[[ACCEPTANCE]]
Acceptance testing checks the finished system against the requirements stated in Chapter 2. Each functional requirement was demonstrated on the running system.

TABLE: Table S7.1: Acceptance of the functional requirements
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

[[USABILITY]]
Usability testing examined whether a person who is not a specialist can operate the system and understand its output. The first version of the dashboard, a row of tabs with a settings panel at the side, was found difficult to follow during a project review: it was not clear where to begin, technical terms were unexplained, and results were shown without interpretation. The interface was redesigned in response, and the redesigned version was checked against the following points.

TABLE: Table S7.2: Usability checks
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
