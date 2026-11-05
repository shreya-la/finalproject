"""Plain-language explanations: the glossary, and the "what this means" text for each step.

Each *_meaning function reads the actual results and returns a list of
sentences. Names wrapped in `backticks` are shown as code by the dashboard.
"""

from collections import Counter
from html import escape

from qsmf.risk import finding_severity, level

USAGE_WORDS = {
    "key_exchange": "key exchange", "encryption": "encryption", "keygen": "key generation",
    "signature": "digital signatures", "hash": "hashing", "symmetric": "symmetric encryption",
    "protocol": "its connection protocol", "certificate": "a certificate",
}

# term -> (group, one-line explanation, fuller explanation)
GLOSSARY = {
    "RSA": ("The threat", "A widely used public-key algorithm whose security rests on factoring large numbers.",
            "Used for encryption and signatures since the 1970s. A large quantum computer factors those numbers "
            "quickly, so RSA offers no protection against one."),
    "ECC": ("The threat", "Elliptic-curve cryptography: public-key algorithms such as ECDH and ECDSA.",
            "Smaller and faster than RSA, and used in most modern software. It is broken by the same quantum "
            "algorithm as RSA."),
    "Shor's algorithm": ("The threat", "The quantum algorithm that breaks RSA and elliptic-curve cryptography.",
                         "It solves factoring and discrete logarithms efficiently, the two problems that today's "
                         "public-key cryptography depends on. Making keys longer does not help."),
    "Grover's algorithm": ("The threat", "A quantum search algorithm that halves the strength of symmetric keys.",
                           "A 128-bit AES key gives only about 64 bits of security against it. Doubling the key "
                           "size (AES-256) restores the margin, so symmetric crypto is weakened, not broken."),
    "Harvest now, decrypt later": ("The threat", "Recording encrypted data today to decrypt it once quantum "
                                   "computers exist.",
                                   "This is why migration is urgent before such a computer is built: anything "
                                   "that must stay secret for years is already at risk."),
    "Post-quantum cryptography (PQC)": ("The replacements", "Algorithms that run on ordinary computers but resist "
                                        "quantum attacks.",
                                        "They rest on mathematical problems that no known quantum algorithm "
                                        "solves efficiently. NIST published the first standards in 2024."),
    "ML-KEM": ("The replacements", "The NIST standard (FIPS 203) for agreeing on a secret key. Replaces RSA "
               "encryption and ECDH.",
               "A key encapsulation mechanism: the sender uses the receiver's public key to create a shared "
               "secret plus a ciphertext; the receiver recovers the secret. Based on lattice problems."),
    "ML-DSA": ("The replacements", "The NIST standard (FIPS 204) for digital signatures. Replaces RSA and ECDSA "
               "signatures.",
               "Lattice-based. Signing and verifying are fast, but keys and signatures are much larger than "
               "elliptic-curve ones."),
    "SLH-DSA": ("The replacements", "The NIST standard (FIPS 205) for hash-based signatures.",
                "Its security depends only on hash functions, which makes it a conservative choice for "
                "long-lived keys such as root certificates. Signatures are large and slow to create."),
    "Quantum-readiness score": ("This tool", "0 to 100: how far the project is from being quantum-safe.",
                                "It is 100 minus the average risk of the modules that use cryptography. 100 means "
                                "no vulnerable cryptography was found."),
    "Risk score": ("This tool", "0 to 100 per module: how weak its algorithms are, scaled by sensitivity and "
                   "exposure.",
                   "Algorithm weakness times how it is used gives a base value; that is multiplied by a context "
                   "factor between 0.5 and 1 that grows with how sensitive and how exposed the module is."),
    "Migration phase": ("This tool", "One round of work in which a group of modules is migrated together.",
                        "Splitting the work into phases lets the riskiest parts be fixed first without changing "
                        "everything at once."),
    "QUBO": ("The planning maths", "Quadratic Unconstrained Binary Optimisation: a problem written as yes/no "
             "decisions.",
             "Each decision here is 'module X goes in phase Y'. Every plan gets a single number, its energy, and "
             "the task is to find the plan with the lowest one. Quantum optimisers take problems in this form."),
    "Energy": ("The planning maths", "The single number that scores a plan. Lower is better.",
               "It adds up the cost of leaving risky modules until late, the unevenness of the workload, and "
               "large penalties for breaking a rule such as migrating a module before what it depends on."),
    "Qubit": ("The planning maths", "The quantum version of a bit. One is needed per yes/no decision.",
              "Simulating qubits on a laptop needs memory that doubles with each one added, which is why this "
              "tool limits the quantum solver to 20."),
    "QAOA": ("The planning maths", "Quantum Approximate Optimization Algorithm: a quantum method for QUBO problems.",
             "It prepares all possible plans at once, then repeatedly applies two operations whose strengths are "
             "tuned by an ordinary optimiser so that good plans become more likely to be measured. Here it runs "
             "on a simulator."),
    "Simulated annealing": ("The planning maths", "A classical method that improves a plan by random small changes.",
                            "It sometimes accepts a worse plan early on so that it does not get stuck, and "
                            "becomes stricter as it goes."),
    "Approximation ratio": ("The planning maths", "How close QAOA's average result is to the best possible, "
                            "from 0 to 1.",
                            "1 would mean every measurement gives the best plan."),
}


def tip(term):
    """The one-line explanation of a glossary term."""
    return GLOSSARY[term][1]


def _count(n, singular, plural=None):
    return f"{n} {singular if n == 1 else (plural or singular + 's')}"


def _names(items, limit=4):
    items = list(dict.fromkeys(items))
    shown = ", ".join(items[:limit])
    return shown + (f" and {len(items) - limit} more" if len(items) > limit else "")


def scan_meaning(analysis):
    scan = analysis.scan
    crypto = [f for f in scan.findings if f.source != "dependency"]
    if not scan.imports and not any(name.endswith(".py") for name, _ in scan.skipped):
        return ["This project contains no Python files. This tool analyses Python projects, so the clean result "
                "here says nothing about the project's security."]
    if not crypto:
        return ["No cryptography that this tool recognises was found.",
                "That is not proof the project is safe: cryptography reached through libraries outside the "
                "scanner's rule list is not detected."]
    by = Counter(f.threat for f in crypto)
    algos = lambda t: _names(f.algorithm for f in crypto if f.threat == t)
    lines = [f"This project uses cryptography in {_count(len(crypto), 'place')} across "
             f"{_count(len({f.file for f in crypto}), 'file')}."]
    if by["shor"]:
        lines.append(f"{by['shor']} of them ({algos('shor')}) are public-key algorithms that a large quantum "
                     "computer breaks completely with Shor's algorithm. Longer keys do not help.")
    if by["classical"]:
        lines.append(f"{by['classical']} use algorithms that are already weak today, without any quantum "
                     f"computer ({algos('classical')}).")
    if by["grover"]:
        lines.append(f"{by['grover']} use symmetric keys that become too short once Grover's algorithm halves "
                     f"their strength ({algos('grover')}).")
    if by["safe"]:
        lines.append(f"{by['safe']} are already quantum-safe ({algos('safe')}).")
    if by["safe"] == len(crypto):
        lines.append("Nothing here needs migrating.")
    return lines


def risk_meaning(components):
    todo = sorted((c for c in components if c.risk > 0), key=lambda c: -c.risk)
    if not todo:
        return ["No module carries quantum risk."]
    top = todo[0]
    worst = max(top.findings, key=finding_severity)
    why = f"it uses {worst.algorithm} for {USAGE_WORDS.get(worst.usage, worst.usage)}"
    if top.exposure >= 3:
        why += " and is reachable from outside the system"
    if top.sensitivity >= 3:
        why += " and handles highly sensitive data"
    lines = [f"The most urgent module is `{top.name}` with a risk of {top.risk:.0f} out of 100: {why}."]
    serious = sum(level(c.risk) in ("Critical", "High") for c in todo)
    lines.append(f"{_count(serious, 'module is', 'modules are')} critical or high risk; "
                 f"{_count(len(todo) - serious, 'is', 'are')} medium or low.")
    pairs = [(c.name, d) for c in todo for d in c.depends_on]
    if pairs:
        a, b = pairs[0]
        lines.append(f"{_count(len({p[0] for p in pairs}), 'module depends', 'modules depend')} on others. "
                     f"For example `{a}` uses `{b}`, so `{b}` has to be migrated first or in the same phase.")
    lines.append("Key exchange and encryption score higher than signatures, because encrypted data recorded today "
                 "can be decrypted later, while a signature can only be forged once a quantum computer exists.")
    return lines


def replace_meaning(recommendations):
    if not recommendations:
        return ["Every algorithm found is already quantum-safe, so nothing needs replacing."]
    text = " ".join(r.replacement for r in recommendations)
    lines = [f"{_count(len(recommendations), 'replacement is', 'replacements are')} needed."]
    if "ML-KEM" in text:
        lines.append("ML-KEM takes over wherever two parties agree on a secret key. It replaces both RSA "
                     "encryption and elliptic-curve key exchange.")
    if "ML-DSA" in text:
        lines.append("ML-DSA takes over digital signatures from RSA and ECDSA.")
    if "SHA-256" in text or "AES-256" in text:
        lines.append("Hashes and symmetric ciphers are not broken by quantum computers, only weakened, so they "
                     "need stronger settings (SHA-256, AES-256) and not a new kind of algorithm.")
    lines.append("The parameter set (for example ML-KEM-768 or ML-KEM-1024) is chosen from how sensitive each "
                 "module is.")
    return lines


def plan_meaning(model, result):
    total = float(model.risks.sum())
    loads = model.phase_loads(result.assignment)
    first = [i for i, p in enumerate(result.assignment) if p == 0]
    share = 100 * sum(model.risks[i] for i in first) / total if total else 0
    lines = [f"Phase 1 migrates {_names((f'`{model.names[i]}`' for i in first), 3) or 'nothing'}, which removes "
             f"{share:.0f}% of the total risk in the first round of work."]
    lines.append("Workload per phase: " + ", ".join(f"{x:.1f}" for x in loads) + " person-days.")
    if model.deps:
        broken = model.violations(result.assignment)
        lines.append(f"All {len(model.deps)} dependency rules are respected: no module is migrated before one it "
                     "relies on." if not broken else f"{broken} dependency rules are broken by this plan.")
    lines.append("Effort figures are estimates from the number and kind of changes, not measurements.")
    return lines


def solver_meaning(results):
    valid = {n: r for n, r in results.items() if r.feasible}
    if not valid:
        return ["No solver produced a valid plan."]
    best = min(r.energy for r in valid.values())
    winners = [n for n, r in valid.items() if abs(r.energy - best) < 1e-9]
    lines = [f"{_names(winners)} found the best plan (energy {best:.3f})." if len(winners) > 1
             else f"{winners[0]} found the best plan (energy {best:.3f})."]
    greedy = results.get("Greedy")
    if greedy and greedy.feasible and greedy.energy > best + 1e-9 and best > 0:
        lines.append(f"The greedy plan, which is what a person would do by hand, is "
                     f"{100 * (greedy.energy - best) / best:.0f}% worse. That gap is what optimisation gains.")
    qaoa, sa = results.get("QAOA"), results.get("Simulated annealing")
    if qaoa:
        outcome = "reached the same plan" if abs(qaoa.energy - best) < 1e-9 and qaoa.feasible else (
            "found a valid but weaker plan" if qaoa.feasible else "did not find a valid plan")
        lines.append(f"QAOA {outcome} in {qaoa.seconds:.1f} seconds"
                     + (f", against {sa.seconds:.2f} for simulated annealing." if sa else "."))
        lines.append(f"A single QAOA measurement gives the best plan only {100 * qaoa.info['p_optimal']:.2f}% of "
                     "the time; the answer comes from keeping the best of 2,048 measurements. On a simulator at "
                     "this size, QAOA is a comparison point and does not beat the classical solvers.")
    return lines


def after_meaning(before, after, app=None):
    lines = [f"Migrating the sample app raises its readiness score from {before.readiness:.0f} to "
             f"{after.readiness:.0f} and removes all "
             f"{sum(f.vulnerable for f in before.scan.findings)} vulnerable usages."]
    if app is not None:
        b, a = app.iloc[0], app.iloc[1]
        def ratio(x, y):
            r = max(x, y) / max(min(x, y), 1e-9)
            return f"about {r:.0f} times" if r >= 10 else f"{r:.1f} times"

        faster = lambda col: "faster" if a[col] < b[col] else "slower"
        lines.append(f"Creating keys is {ratio(b['Identity keygen (ms)'], a['Identity keygen (ms)'])} "
                     f"{faster('Identity keygen (ms)')} after migration, because RSA key generation is slow.")
        lines.append(f"Sending a file is {ratio(b['Send (ms)'], a['Send (ms)'])} {faster('Send (ms)')} and "
                     f"receiving is {ratio(b['Receive (ms)'], a['Receive (ms)'])} {faster('Receive (ms)')}; "
                     "both stay within a few milliseconds.")
        lines.append(f"The cost is size: each transfer carries {a['Crypto overhead (bytes)']:,} bytes of "
                     f"cryptographic data, up from {b['Crypto overhead (bytes)']:,}, because post-quantum keys "
                     "and signatures are larger.")
    return lines


def build_report(title, analysis, done, result, tables):
    """A self-contained HTML report of the whole analysis. `tables` maps heading -> DataFrame."""
    def block(heading, lines):
        items = "".join(f"<li>{escape(line).replace('`', '')}</li>" for line in lines)
        return f"<h2>{escape(heading)}</h2><ul>{items}</ul>"

    recs = analysis.recommendations + analysis.other_recommendations
    parts = [f"<h1>Quantum-safe migration report</h1><p class='sub'>{escape(title)}</p>",
             f"<p class='score'>Quantum-readiness score: <b>{analysis.readiness:.0f} / 100</b></p>",
             block("What was found", scan_meaning(analysis)),
             block("Where the risk is", risk_meaning(analysis.components)),
             block("What to replace it with", replace_meaning(recs))]
    if done is not None and result is not None:
        parts.append(block("Migration plan", plan_meaning(done.model, result)))
        parts.append(block("Solver comparison", solver_meaning(done.results)))
    for heading, frame in tables.items():
        if frame is not None and len(frame):
            parts.append(f"<h2>{escape(heading)}</h2>" + frame.to_html(index=False, escape=True, border=0))
    style = ("body{font-family:'Segoe UI',system-ui,sans-serif;color:#1B2340;max-width:980px;margin:40px auto;"
             "padding:0 24px;line-height:1.5}h1{margin-bottom:0}h2{margin-top:34px;font-size:1.15rem;"
             "border-bottom:1px solid #DCE0EC;padding-bottom:6px}.sub{color:#5C6585;margin-top:4px}"
             ".score{font-size:1.1rem}table{border-collapse:collapse;width:100%;font-size:.85rem}"
             "th,td{text-align:left;padding:6px 10px;border-bottom:1px solid #DCE0EC;vertical-align:top}"
             "th{color:#5C6585;font-weight:600}")
    return (f"<!doctype html><html lang='en'><head><meta charset='utf-8'><title>Migration report</title>"
            f"<style>{style}</style></head><body>{''.join(parts)}</body></html>")
