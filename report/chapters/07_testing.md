# CHAPTER 7: Testing

## 7.1 Introduction

Testing establishes that the system does what the requirements say and that its results can be trusted. This is particularly important for this project because two of its outputs, the migration plan and the QAOA statistics, are the results of numerical algorithms whose correctness cannot be judged by inspection. This chapter describes the testing strategy, the levels of testing, the test cases and their results.

## 7.2 Testing Strategy

The strategy rests on four ideas.

1. **Automate everything that can be automated.** The project has 55 automated test cases written with pytest that run in under one minute. They were run after every change.
2. **Test each module on its own.** Each module has its own test file, with small inputs constructed for the purpose.
3. **Cross-check numerical results.** Where an independent way of computing the same result exists, the two are compared: the exact solver against a brute-force check of every bit string, the Ising form against the QUBO form, the fast QAOA simulator against Qiskit, and the proven penalty bound against exhaustive enumeration.
4. **Test the user interface as a user would.** The dashboard is driven by automated tests that click through the whole guided sequence, and it was additionally examined in a real browser.

## 7.3 Levels of Testing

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

## 7.4 Unit and Integration Test Cases

Table 7.2 lists the automated test functions. Several are parameterised and run with several inputs, which is why the 37 functions listed produce 55 test cases. The name of each test states what it verifies.

{{TEST_TABLE}}

### 7.4.1 Scanner Tests

The scanner tests write small Python files to a temporary folder and check the findings. The most important are:

- **Key sizes.** A file that generates an RSA-2048 key and a P-384 key must produce exactly the findings (RSA, key generation, 2048) and (ECC, key generation, 384).
- **Import aliases.** `import hashlib as h`, `from hashlib import sha1 as weak` and `hashlib.new("sha1")` must all be recognised, while `h.sha256` must not be reported.
- **Comments and strings.** A file whose only mention of cryptography is in a comment and a string literal must produce no finding. This is the test that distinguishes syntax-tree analysis from text search.
- **Multiple libraries.** PyCryptodome key generation, Triple DES, a JWT signed with RS256 and a legacy TLS constant in one file must each be found.
- **Post-quantum code.** ML-KEM key generation must be found and classified as not vulnerable.
- **Robustness.** A file with a syntax error must be listed as skipped while the other files are still scanned.
- **Test code.** Files in a `tests` folder and files named `test_*.py` must be excluded.
- **Certificates.** The RSA certificate of the legacy sample and the ML-DSA certificate of the migrated sample must be identified correctly.

### 7.4.2 Risk and Recommendation Tests

- **Ordering of risk.** Key exchange must score above signatures, signatures above hashes, post-quantum code must score zero, and RSA encryption with maximum sensitivity and exposure must score exactly 100.
- **Transitive dependencies.** If module `top` imports `mid`, `mid` imports `low`, and only `top` and `low` contain cryptography, then `top` must depend on `low`.
- **Recommendations.** ECDH must map to ML-KEM-768, RSA-OAEP with high sensitivity to ML-KEM-1024, ECDSA to ML-DSA-65, MD5 to SHA-256, AES-128 to AES-256-GCM, and ML-DSA-65 to no recommendation.
- **Sample application.** The legacy version must yield exactly five components and a readiness below 60; the migrated version must score 100 with no recommendations.

### 7.4.3 Planner and Solver Tests

These tests carry the most weight, because they establish that the optimisation is correct.

- **Hand-computed energies.** For a two-component, two-phase instance with one dependency, the energy of the valid balanced plan must be exactly 0.25 and the energy of the plan that violates the dependency must be exactly 2.5. The values were computed by hand from the formulas of Section 5.9.
- **Objective equals energy.** For a valid plan the sum of the risk and balance terms, computed separately, must equal the QUBO energy.
- **Exact solver is the true minimum.** For 12-variable instances, the energy returned by the exact solver must equal the minimum over all 4,096 bit strings, valid or not.
- **Ising form.** For random bit vectors, the Ising expression in the variables z must equal the QUBO energy.
- **Solvers agree.** On small instances simulated annealing must find the exact optimum, QAOA must return a valid plan close to it, and the greedy plan must be valid and not better than the optimum.
- **Simulator equivalence.** The probabilities from the Qiskit circuit and from the fast simulator must agree to within 10^-10.
- **Size limit.** QAOA must refuse a 24-qubit problem, and the pipeline must still produce a valid plan with the classical solvers.
- **Dependencies respected.** In the optimal plan of the sample application, no component may be in an earlier phase than a component it depends on.
- **Penalty bound.** For four combinations of objective weights, including the extremes, every valid plan must have energy at most w_r + w_b (1 - 1/P), every invalid bit string must have energy at least the penalty, and the minimum must be a valid plan. This test checks the proposition of Section 5.9.6 on every one of the 4,096 bit strings of each instance.

### 7.4.4 Application and Benchmark Tests

- **Round trip and tamper detection.** In both versions of the sample application, a file sent by one user must be received intact by the other, and flipping one bit of the signature must cause the receiver to reject the package.
- **Sizes.** The benchmark must report the sizes fixed by the standards: an ML-KEM-768 public key of 1,184 bytes and ciphertext of 1,088 bytes, an ML-DSA-65 signature of 3,309 bytes, and an RSA-2048 ciphertext of 256 bytes.

### 7.4.5 Fetch Module Tests

- **Accepted links.** Six forms of GitHub address, including the short `owner/repo` form and addresses with a branch and sub-folder, must be parsed into the correct owner, repository, branch and sub-folder.
- **Rejected links.** An empty string, a GitLab address, an address with no repository, plain text and an address that merely contains "github.com" inside another domain must all be rejected.
- **Unsafe archive.** A zip file containing the entry `../outside.txt` must be rejected, and no file may be written outside the destination.

### 7.4.6 Explanation Tests

- The explanations for the sample application must mention the correct counts, the correct highest-risk module and its algorithm, and the number of dependency rules.
- A project with no Python files must be reported as such, and not as a clean result.
- Text containing HTML markup must be escaped in both the page and the downloadable report.
- Every glossary entry must have a group, a one-line explanation and a longer explanation.

## 7.5 System Testing of the Dashboard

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

In addition, the dashboard was opened in a headless Chromium browser controlled by a script that clicked through the complete sequence, ran QAOA and the benchmarks, downloaded the report and captured a screenshot of every screen. The screenshots, which appear in Appendix B, were inspected for layout defects. This uncovered and led to the correction of several problems that the automated tests could not see, including a clipped title, a stylesheet that was not being applied, overlapping chart titles, and a collision between an internal identifier of the GitHub form and a session-state key that caused an error when a repository was downloaded.

## 7.6 Validation of the Mathematical Results

Three independent validations were carried out beyond the unit tests.

1. **Worked example.** The energy of the optimal plan of the sample application was computed by hand in Section 5.9.7 and equals the value returned by the solvers, 0.297.
2. **Exhaustive check of the case-study instance.** All 32,768 bit strings of the 15-variable instance were evaluated. Every valid plan has energy below the penalty value and every invalid string has energy at or above it (Figure 5.10).
3. **Agreement between solvers.** On the sample application, exact enumeration, simulated annealing and QAOA return the same plan. On ten random 15-variable instances, simulated annealing matched the exact optimum every time.

## 7.7 Security Testing

TABLE: Table 7.4: Security test cases
| ID | Threat | Test | Result |
|---|---|---|---|
| SEC-01 | Archive writes outside the temporary folder (path traversal) | Zip containing `../outside.txt` | Rejected; nothing written |
| SEC-02 | Download from an arbitrary server | Links to other domains, including look-alike addresses | Rejected |
| SEC-03 | Markup injection through file names or code | Text containing `<script>` passed to the page and report builders | Escaped |
| SEC-04 | Execution of analysed code | Review of the scanner: files are parsed with `ast.parse` and never imported | Confirmed by design |
| SEC-05 | Oversized download | Size limit of 150 MB and 20,000 files enforced before extraction | Confirmed by design |

## 7.8 Performance Testing

Performance was measured during the experiments of Chapter 8 against the non-functional requirements.

TABLE: Table 7.5: Performance against requirements
| Requirement | Target | Measured | Met |
|---|---|---|---|
| NFR-2: scan up to 200 files | Under 5 s | 186 files (PyCryptodome) scanned in under 3 s including download | Yes |
| NFR-3: classical plan, 40 components | Under 5 s | 1.55 s (simulated annealing, 120 variables) | Yes |
| NFR-4: QAOA up to 15 qubits | Under 1 min | 12 s at three layers, 15 qubits | Yes |

## 7.9 Field Testing on Open-Source Projects

The system was run on five public Python projects obtained through the GitHub option: PyCryptodome, Paramiko, python-jose, PyJWT and python-rsa. The purpose was to expose the system to code that was not written for it. All five were scanned and planned without error. The exercise revealed three things that were then addressed: test files were appearing as components and are now excluded; Paramiko's modules import each other in a cycle, which required the greedy solver's repair pass; and Paramiko's plan needs 24 qubits at three phases, which confirmed that the fallback to classical solvers works and is reported to the user.

It also revealed a limitation that remains. A project that reaches cryptography through a library outside the scanner's rule table, for example PyNaCl, which calls the libsodium library, is reported as containing no recognised cryptography. The dashboard states explicitly that such a result is not proof of safety.

## 7.10 Test Results

TABLE: Table 7.6: Summary of test results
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

## 7.11 Defects Found and Corrected

Testing found the following defects during development, all of which were corrected.

TABLE: Table 7.7: Notable defects found by testing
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

## 7.12 Summary

The system was tested at unit, integration, system and validation levels with 55 automated test cases and 20 system and security scenarios, all of which pass. The correctness of the optimisation was established by independent cross-checks, including an exhaustive verification of the proven penalty bound. Field testing on real projects found defects that were corrected and one limitation that is documented. The next chapter presents the experimental results.
