"""Reproduces every table and figure used in the report and the paper.

Run from the project folder:   python experiments/run_experiments.py
Options:  --quick (fewer repetitions)   --max-components 5 (skips the slow 18-qubit QAOA runs)
          --no-repos (skip the experiment that downloads public repositories)
The full run takes roughly 30 to 40 minutes.
Output:   experiments/results/*.csv and *.png
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from qsmf import benchmark, pipeline, solvers
from qsmf.qubo import random_instance

OUT = Path(__file__).resolve().parent / "results"


def save(df, name):
    df.to_csv(OUT / f"{name}.csv", index=False)
    print(f"\n== {name} ==\n{df.to_string(index=False)}")


def fig(name):
    plt.tight_layout()
    plt.savefig(OUT / f"{name}.png", dpi=200)
    plt.close()


def exp_sample_app():
    """E1: the sample application, before and after migration."""
    before, after = pipeline.analyze(ROOT / "sample_app/legacy"), pipeline.analyze(ROOT / "sample_app/migrated")
    save(pd.DataFrame([{"Component": c.name, "Risk": c.risk, "Effort (days)": c.effort,
                        "Vulnerable uses": len(c.vulnerable_findings), "Depends on": ", ".join(c.depends_on) or "-"}
                       for c in before.components]), "e1_components")
    save(pd.DataFrame([
        {"Version": "Before", "Readiness": before.readiness, "Vulnerable uses": sum(f.vulnerable for f in before.scan.findings)},
        {"Version": "After", "Readiness": after.readiness, "Vulnerable uses": sum(f.vulnerable for f in after.scan.findings)},
    ]), "e1_readiness")
    pipeline.plan(before, qaoa_layers=2)
    save(pd.DataFrame([{"Solver": r.solver, "Energy": round(r.energy, 4), "Valid": r.feasible,
                        "Time (s)": round(r.seconds, 3), "Plan": " ".join(str(p + 1) for p in r.assignment)}
                       for r in before.results.values()]), "e1_solvers")
    save(pd.DataFrame(pipeline.plan_table(before.model, pipeline.best_result(before))), "e1_plan")


def exp_qaoa(max_components, seeds):
    """E2: QAOA against the exact optimum on random instances of growing size.

    For each instance the angles for p layers start from the interpolated optimum
    of p-1 layers, so adding a layer cannot make the expected energy worse.
    """
    rows = []
    for n in range(2, max_components + 1):
        for seed in range(seeds):
            m = random_instance(n, 3, seed=seed)
            exact = solvers.solve_exact(m)
            previous = None
            for p in (1, 2, 3):
                ramp = np.concatenate([np.linspace(0.1, 0.5, p), np.linspace(0.5, 0.1, p)])
                if previous is None:
                    rng = np.random.default_rng(seed)
                    starts = [ramp] + [rng.uniform(0, np.pi / 2, 2 * p) for _ in range(2)]
                else:
                    starts = [solvers.interpolate_angles(previous), ramp]
                r = solvers.solve_qaoa(m, p=p, seed=seed, backend="fast", starts=starts, maxiter=200)
                previous = r.info["params"]
                uniform = r.info["num_optimal"] / 2 ** m.num_vars
                rows.append({"Components": n, "Qubits": m.num_vars, "Seed": seed, "Layers p": p,
                             "Approximation ratio": r.info["approximation_ratio"],
                             "P(optimal)": r.info["p_optimal"], "P(valid)": r.info["p_feasible"],
                             "Amplification": r.info["p_optimal"] / uniform,
                             "Uniform success (2048 shots)": 1 - (1 - uniform) ** 2048,
                             "QAOA success (2048 shots)": 1 - (1 - r.info["p_optimal"]) ** 2048,
                             "Found optimum": float(abs(r.energy - exact.energy) < 1e-9), "Time (s)": r.seconds})
                print(f"  qaoa n={n} seed={seed} p={p} done in {r.seconds:.1f}s", flush=True)
    raw = pd.DataFrame(rows)
    raw.to_csv(OUT / "e2_qaoa_raw.csv", index=False)
    grouped = raw.drop(columns=["Seed", "Components"]).groupby(["Qubits", "Layers p"])
    mean, std = grouped.mean().reset_index(), grouped.std().reset_index()
    save(mean.round(4), "e2_qaoa_summary")
    std.round(4).to_csv(OUT / "e2_qaoa_std.csv", index=False)
    for column, name in (("Approximation ratio", "e2_approximation_ratio"), ("P(optimal)", "e2_p_optimal"),
                         ("P(valid)", "e2_p_valid"), ("Time (s)", "e2_time")):
        plt.figure(figsize=(5, 3.5))
        for p, part in mean.groupby("Layers p"):
            err = std[std["Layers p"] == p][column].to_numpy()
            if column in ("P(optimal)", "Time (s)"):
                plt.plot(part["Qubits"], part[column], marker="o", label=f"p = {p}")
            else:
                plt.errorbar(part["Qubits"], part[column], yerr=err, marker="o", capsize=3, label=f"p = {p}")
        if column == "P(optimal)":
            base = raw.assign(u=raw["P(optimal)"] / raw["Amplification"]).groupby("Qubits")["u"].mean()
            plt.plot(base.index, base.values, "k--", label="uniform sampling")
        if column in ("P(optimal)", "Time (s)"):
            plt.yscale("log")
        plt.xlabel("Qubits (components x 3 phases)")
        plt.ylabel(column)
        plt.legend()
        plt.grid(alpha=0.3)
        fig(name)


def exp_classical(seeds):
    """E3: classical solvers on sizes far beyond the simulator's reach."""
    rows = []
    for n in (5, 10, 20, 30, 40):
        for seed in range(seeds):
            m = random_instance(n, 3, seed=seed, edge_prob=min(0.3, 3 / n))
            greedy, sa = solvers.solve_greedy(m), solvers.solve_sa(m, seed=seed)
            exact = solvers.solve_exact(m) if n <= 10 else None
            rows.append({"Components": n, "Variables": m.num_vars, "Seed": seed,
                         "Exact energy": exact.energy if exact else None, "Exact time (s)": exact.seconds if exact else None,
                         "SA energy": sa.energy, "SA valid": float(sa.feasible), "SA time (s)": sa.seconds,
                         "SA optimal": float(abs(sa.energy - exact.energy) < 1e-9) if exact else None,
                         "Greedy energy": greedy.energy, "Greedy valid": float(greedy.feasible),
                         "Greedy time (s)": greedy.seconds,
                         "Greedy excess over SA (%)": 100 * (greedy.energy - sa.energy) / sa.energy})
            print(f"  classical n={n} seed={seed} done", flush=True)
    raw = pd.DataFrame(rows)
    raw.to_csv(OUT / "e3_classical_raw.csv", index=False)
    grouped = raw.drop(columns="Seed").groupby(["Components", "Variables"])
    mean, std = grouped.mean().reset_index(), grouped.std().reset_index()
    save(mean.round(4), "e3_classical_summary")
    std.round(4).to_csv(OUT / "e3_classical_std.csv", index=False)
    plt.figure(figsize=(5, 3.5))
    plt.errorbar(mean["Components"], mean["Greedy energy"], yerr=std["Greedy energy"], marker="s", capsize=3, label="Greedy")
    plt.errorbar(mean["Components"], mean["SA energy"], yerr=std["SA energy"], marker="o", capsize=3,
                 label="Simulated annealing")
    plt.plot(mean["Components"], mean["Exact energy"], marker="x", linestyle="--", color="k", label="Exact")
    plt.xlabel("Components")
    plt.ylabel("Plan energy (lower is better)")
    plt.legend()
    plt.grid(alpha=0.3)
    fig("e3_classical_energy")


REPOSITORIES = ["Legrandin/pycryptodome", "paramiko/paramiko", "mpdavis/python-jose", "jpadilla/pyjwt",
                "sybrenstuvel/python-rsa"]


def exp_repositories():
    """E5: the pipeline on public open-source Python projects (needs internet)."""
    from qsmf.fetch import FetchError, fetch_github

    rows = []
    for name in REPOSITORIES:
        try:
            root, _ = fetch_github(name)
        except FetchError as exc:
            print(f"  skipped {name}: {exc}")
            continue
        a = pipeline.analyze(root)
        todo = sum(c.risk > 0 for c in a.components)
        row = {"Repository": name, "Files": a.scan.files_scanned,
               "Crypto usages": sum(f.source != "dependency" for f in a.scan.findings),
               "Vulnerable": sum(f.vulnerable for f in a.scan.findings), "Modules": todo,
               "Readiness": a.readiness, "QUBO variables": todo * 3}
        if todo:
            pipeline.plan(a, use=("Exact", "Greedy", "Simulated annealing"))
            for solver, r in a.results.items():
                row[f"{solver} energy"] = round(r.energy, 4) if r.feasible else None
        rows.append(row)
        print(f"  repository {name} done", flush=True)
    save(pd.DataFrame(rows), "e5_repositories")


def exp_benchmarks(repeat):
    """E4: classical versus post-quantum algorithms, and the sample app end to end."""
    algos = pd.DataFrame(benchmark.kem_benchmarks(repeat) + benchmark.signature_benchmarks(repeat))
    save(algos, "e4_algorithms")
    app = pd.DataFrame(benchmark.application_benchmark(repeat=max(5, repeat // 2)))
    save(app, "e4_application")
    for kind, name in (("Key establishment", "e4_kem"), ("Signature", "e4_signature")):
        part = algos[algos["Type"] == kind].set_index("Algorithm")
        colours = ["#27ae60" if s else "#c0392b" for s in part["Quantum-safe"]]
        fig_, axes = plt.subplots(1, 2, figsize=(10, 3.8))
        part[["Keygen (ms)", "Encapsulate / Sign (ms)", "Decapsulate / Verify (ms)"]].plot.bar(ax=axes[0], logy=True)
        axes[0].set_ylabel("Time (ms, log scale)")
        (part["Public key (bytes)"] + part["Ciphertext / Signature (bytes)"]).plot.bar(ax=axes[1], logy=True, color=colours)
        axes[1].set_ylabel("Key + payload size (bytes, log)")
        for ax in axes:
            ax.set_xlabel("")
            ax.tick_params(axis="x", rotation=40)
            plt.setp(ax.get_xticklabels(), ha="right")
        fig(name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--max-components", type=int, default=6)
    parser.add_argument("--only", choices=["sample", "benchmarks", "repos", "classical", "qaoa"],
                        help="run a single experiment")
    parser.add_argument("--no-repos", action="store_true", help="skip the experiment that downloads from GitHub")
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    seeds = 2 if args.quick else 10
    if args.only in (None, "sample"):
        exp_sample_app()
    if args.only in (None, "benchmarks"):
        exp_benchmarks(10 if args.quick else 30)
    if args.only == "repos" or (args.only is None and not args.no_repos):
        exp_repositories()
    if args.only in (None, "classical"):
        exp_classical(seeds)
    if args.only in (None, "qaoa"):
        exp_qaoa(min(args.max_components, 6), seeds)
    print(f"\nAll results written to {OUT}")
