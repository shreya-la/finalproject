"""Draws the diagrams used in the project report and collects the experiment plots.

Run from the project folder:   python report/make_figures.py
Output: report/figures/*.png
"""

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
from matplotlib.patches import Ellipse, FancyBboxPatch, Polygon, Rectangle

from qsmf import pipeline, solvers
from qsmf.qubo import build_qubo
from qsmf.risk import level

OUT = Path(__file__).resolve().parent / "figures"
OUT.mkdir(exist_ok=True)
INK, LINE, FILL, ACCENT = "#1B2340", "#5C6585", "#EEF0F8", "#4B3FD6"
LEVELS = {"Critical": "#D6334A", "High": "#E0702B", "Medium": "#D99A06", "Low": "#7B86A8", "Safe": "#0E9F8A"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9})


def canvas(w, h):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, w * 10)
    ax.set_ylim(0, h * 10)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text, fill=FILL, bold=False, size=9, rounded=True):
    style = "round,pad=0.2,rounding_size=1.2" if rounded else "square,pad=0.2"
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=style, fc=fill, ec=INK, lw=1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=INK,
            fontweight="bold" if bold else "normal")
    return (x, y, w, h)


def arrow(ax, a, b, text="", dashed=False, offset=(0, 1.2), size=7.5):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", color=INK, lw=1,
                                                    linestyle="--" if dashed else "-"))
    if text:
        ax.text((a[0] + b[0]) / 2 + offset[0], (a[1] + b[1]) / 2 + offset[1], text, ha="center", va="center",
                fontsize=size, color=LINE)


def mid(b, side):
    x, y, w, h = b
    return {"l": (x, y + h / 2), "r": (x + w, y + h / 2), "t": (x + w / 2, y + h), "b": (x + w / 2, y)}[side]


def save(fig, name):
    fig.savefig(OUT / f"{name}.png", dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- diagrams
def architecture():
    fig, ax = canvas(7.4, 5.4)
    box(ax, 2, 47, 70, 5, "Presentation layer: Streamlit dashboard (guided steps, glossary, report export)", "#E3E0FA", True, size=8.5)
    src = [box(ax, 2 + i * 18, 38, 16, 4.6, t) for i, t in enumerate(["Sample app", "GitHub link", "Zip file", "Local folder"])]
    scan = box(ax, 2, 25, 20, 7, "Scanner\nAST, certificates,\nrequirements")
    risk = box(ax, 27, 25, 20, 7, "Risk scorer\ncomponents,\ndependency graph")
    rec = box(ax, 52, 25, 20, 7, "Recommender\nFIPS 203 / 204 / 205\nrules")
    qubo = box(ax, 2, 12, 20, 7, "QUBO builder\nphase assignment")
    sol = box(ax, 27, 12, 20, 7, "Solvers\nExact, Greedy,\nSA, QAOA")
    plan = box(ax, 52, 12, 20, 7, "Migration plan\nand explanations")
    box(ax, 2, 1, 20, 6, "Knowledge base\n(used by scanner, risk\nscorer, recommender)", "#FFFFFF", size=7.6)
    bench = box(ax, 27, 1, 20, 6, "Benchmark\nclassical vs PQC", "#FFFFFF")
    app = box(ax, 52, 1, 20, 6, "Sample application\nlegacy and migrated", "#FFFFFF")
    ax.plot([10, 64], [35.5, 35.5], color=INK, lw=1)
    for b in src:
        ax.plot([b[0] + 8, b[0] + 8], [38, 35.5], color=INK, lw=1)
    arrow(ax, (12, 35.5), mid(scan, "t"), "project files", offset=(8, 0.2))
    arrow(ax, mid(scan, "r"), mid(risk, "l"), "inventory", offset=(0, 1.3), size=7)
    arrow(ax, mid(risk, "r"), mid(rec, "l"), "components", offset=(0, 1.3), size=7)
    arrow(ax, (30, 25), (16, 19), "risk, effort, dependencies", offset=(-9, 0.6), size=7)
    arrow(ax, mid(qubo, "r"), mid(sol, "l"), "Q", offset=(0, 1.3), size=7)
    arrow(ax, mid(sol, "r"), mid(plan, "l"), "plans", offset=(0, 1.3), size=7)
    arrow(ax, mid(rec, "b"), mid(plan, "t"), "replacements", offset=(7.5, 0), size=7)
    arrow(ax, mid(app, "l"), mid(bench, "r"), dashed=True)
    save(fig, "architecture")


def dfd0():
    fig, ax = canvas(7, 3.2)
    user = box(ax, 2, 12, 14, 7, "User\n(analyst)", "#FFFFFF", rounded=False)
    gh = box(ax, 54, 22, 14, 7, "GitHub", "#FFFFFF", rounded=False)
    ax.add_patch(Ellipse((35, 15.5), 22, 15, fc=FILL, ec=INK))
    ax.text(35, 15.5, "0\nQuantum-Safe\nMigration\nFramework", ha="center", va="center", fontsize=9, fontweight="bold")
    files = box(ax, 54, 3, 14, 7, "Project files", "#FFFFFF", rounded=False)
    arrow(ax, (16, 17.5), (24.5, 17.5), "project choice, settings", offset=(0, 1.5))
    arrow(ax, (24.5, 13), (16, 13), "inventory, risk, plan, report", offset=(0, -1.6))
    arrow(ax, (45, 19), (54, 24.5), "repository URL", offset=(-3, 2))
    arrow(ax, (54, 26.5), (44, 20.5), "source archive", offset=(4, 2.2))
    arrow(ax, (54, 6.5), (45, 12), "source code, certificates", offset=(5, -2.4))
    save(fig, "dfd0")


def dfd1():
    fig, ax = canvas(7.6, 5.4)

    def proc(x, y, n, t):
        ax.add_patch(Ellipse((x, y), 15, 8.5, fc=FILL, ec=INK))
        ax.text(x, y, f"{n}\n{t}", ha="center", va="center", fontsize=8)

    def store(x, y, t):
        ax.plot([x, x + 17], [y + 4, y + 4], color=INK, lw=1)
        ax.plot([x, x + 17], [y, y], color=INK, lw=1)
        ax.text(x + 8.5, y + 2, t, ha="center", va="center", fontsize=8)

    box(ax, 1, 44, 12, 6, "User", "#FFFFFF", rounded=False)
    proc(26, 47, "1.0", "Scan project")
    proc(48, 47, "2.0", "Score risk")
    proc(68, 47, "3.0", "Recommend\nreplacements")
    proc(48, 20, "4.0", "Build QUBO")
    proc(30, 19, "5.0", "Solve and\nselect plan")
    proc(10, 5.5, "6.0", "Benchmark")
    proc(8, 30, "7.0", "Explain and\nreport")
    store(20, 32, "D1 Crypto inventory")
    store(40, 3, "D3 Results")
    arrow(ax, (13, 47), (18.5, 47), "source")
    arrow(ax, (33.5, 47), (40.5, 47), "findings")
    arrow(ax, (55.5, 47), (60.5, 47), "components", offset=(0, 1.6), size=7)
    arrow(ax, (26, 42.7), (28, 36.2))
    arrow(ax, (48, 42.7), (48, 24.3), "risk, effort,\ndependencies", offset=(7.5, 0))
    arrow(ax, (40.5, 20), (37.5, 19.5), "Q", offset=(0, 1.6))
    arrow(ax, (32, 14.8), (42, 7.2), "plans", offset=(3, 1))
    arrow(ax, (68, 42.7), (56, 7.2), "replacements", offset=(7, 0))
    arrow(ax, (17.5, 5.5), (40, 5), "timings", offset=(0, 1.3))
    arrow(ax, (40, 6.5), (12, 26), "results", offset=(-5, -1))
    arrow(ax, (20, 33.5), (14.5, 32), "")
    arrow(ax, (8, 34.3), (7, 44), "report", offset=(-4, 0))
    save(fig, "dfd1")


def usecase():
    fig, ax = canvas(7, 5)
    ax.add_patch(Rectangle((18, 2), 44, 46, fc="white", ec=INK))
    ax.text(40, 46, "Quantum-Safe Migration Framework", ha="center", fontsize=9, fontweight="bold")
    # actor
    for x, name in ((7, "Analyst /\nstudent"), (66.5, "GitHub")):
        if name == "GitHub":
            box(ax, 63.5, 22, 6, 6, "GitHub", "#FFFFFF", rounded=False, size=7.5)
            continue
        ax.add_patch(plt.Circle((x, 31), 1.6, fc="white", ec=INK))
        ax.plot([x, x], [29.4, 24], color=INK)
        ax.plot([x - 3, x + 3], [27.5, 27.5], color=INK)
        ax.plot([x, x - 2.5], [24, 20], color=INK)
        ax.plot([x, x + 2.5], [24, 20], color=INK)
        ax.text(x, 16.5, name, ha="center", fontsize=8)
    cases = ["Choose project", "Scan cryptography", "Review risk scores", "Edit sensitivity / exposure",
             "View replacements", "Generate migration plan", "Run QAOA on simulator",
             "Compare before and after", "Download report"]
    ys = np.linspace(42, 5, len(cases))
    for i, (c, y) in enumerate(zip(cases, ys)):
        x = 32 if i % 2 == 0 else 48
        ax.add_patch(Ellipse((x, y), 23, 3.9, fc=FILL, ec=INK, zorder=3))
        ax.text(x, y, c, ha="center", va="center", fontsize=7.8, zorder=4)
        ax.plot([9.5, x - 11.5], [26, y], color=LINE, lw=0.6, zorder=1)
    ax.plot([43.5, 63.5], [42, 25], color=LINE, lw=0.6, linestyle="--", zorder=1)
    save(fig, "usecase")


def classdiagram():
    fig, ax = canvas(7.4, 6.8)

    def cls(x, y, w, name, attrs, ops=()):
        h = 3 + 2.1 * (len(attrs) + len(ops)) + 1
        ax.add_patch(Rectangle((x, y - h), w, h, fc="white", ec=INK))
        ax.add_patch(Rectangle((x, y - 3), w, 3, fc=FILL, ec=INK))
        ax.text(x + w / 2, y - 1.5, name, ha="center", va="center", fontweight="bold", fontsize=8.5)
        yy = y - 4.4
        for a in attrs:
            ax.text(x + 0.8, yy, a, fontsize=7.2, va="center")
            yy -= 2.1
        if ops:
            ax.plot([x, x + w], [yy + 1.1, yy + 1.1], color=INK, lw=0.7)
            for o in ops:
                ax.text(x + 0.8, yy - 0.2, o, fontsize=7.2, va="center")
                yy -= 2.1
        return (x, y - h, w, h)

    cls(1, 66, 19, "Finding", ["file: str", "line: int", "algorithm: str", "usage: str", "key_size: int", "source: str"],
        ["vulnerable(): bool", "threat(): str"])
    cls(27, 66, 20, "Component", ["name: str", "findings: list", "depends_on: list", "sensitivity: int",
                                  "exposure: int", "risk: float", "effort: float"], ["vulnerable_findings()"])
    cls(54, 66, 19, "Recommendation", ["finding: Finding", "replacement: str", "standard: str", "reason: str"])
    cls(1, 39, 19, "ScanResult", ["root: str", "findings: list", "files_scanned: int", "skipped: list", "imports: dict"])
    cls(27, 41, 20, "MigrationQubo", ["names, risks, efforts", "deps: list", "phases: int", "Q: ndarray", "offset: float"],
        ["energy(x)", "decode(x)", "violations(a)", "is_feasible(x)"])
    cls(54, 47, 19, "SolveResult", ["solver: str", "x: ndarray", "assignment: list", "energy: float",
                                    "feasible: bool", "seconds: float", "info: dict"])
    cls(22, 17, 30, "Analysis", ["scan: ScanResult", "components: list of Component", "recommendations: list",
                                 "readiness: float", "model: MigrationQubo", "results: dict of SolveResult"])
    arrow(ax, (27, 56), (20, 56), "1..*", offset=(0, 1.2))
    arrow(ax, (54, 60), (47, 60), "refers to", offset=(0, 1.2))
    arrow(ax, (10, 39), (10, 45), "contains", offset=(5, 0))
    arrow(ax, (37, 46), (37, 41), "builds", offset=(4, 0))
    arrow(ax, (47, 34), (54, 37), "solved to", offset=(-1, 2.6))
    arrow(ax, (24, 17), (12, 24.4), "has", offset=(-3, 0))
    arrow(ax, (37, 17), (37, 19.5), "has", offset=(2.5, 0))
    arrow(ax, (50, 17), (60, 28), "has", offset=(3, 0))
    save(fig, "classdiagram")


def sequence():
    fig, ax = canvas(7.4, 5.6)
    names = ["User", "Dashboard", "Pipeline", "Scanner", "Risk", "Recommender", "QUBO", "Solvers"]
    xs = np.linspace(5, 69, len(names))
    for x, n in zip(xs, names):
        box(ax, x - 4.2, 51, 8.4, 3.4, n, size=6.8)
        ax.plot([x, x], [2, 51], color=LINE, lw=0.7, linestyle="--")
    msgs = [(0, 1, "choose project"), (1, 2, "analyze(path)"), (2, 3, "scan(path)"), (3, 2, "ScanResult", True),
            (2, 4, "build_components()"), (4, 2, "components, risk", True), (2, 5, "recommend()"),
            (5, 2, "replacements", True), (2, 1, "Analysis", True), (1, 0, "inventory, risk, replacements", True),
            (0, 1, "open Plan step"), (1, 2, "plan(analysis)"), (2, 6, "qubo_from_components()"), (6, 2, "Q, offset", True),
            (2, 7, "exact / greedy / SA"), (7, 2, "SolveResult", True), (1, 0, "phased plan", True),
            (0, 1, "run QAOA"), (1, 7, "solve_qaoa(model, p)"), (7, 1, "plan, probabilities", True)]
    y = 48.5
    for m in msgs:
        a, b, t = m[0], m[1], m[2]
        dashed = len(m) > 3
        ax.annotate("", xy=(xs[b], y), xytext=(xs[a], y),
                    arrowprops=dict(arrowstyle="-|>", color=INK, lw=0.9, linestyle="--" if dashed else "-"))
        ax.text((xs[a] + xs[b]) / 2, y + 0.75, t, ha="center", fontsize=6.6, color=INK)
        y -= 2.35
    save(fig, "sequence")


def activity():
    fig, ax = canvas(6, 8.6)
    steps = ["Choose project source", "Scan files and build crypto inventory", "Group findings into components",
             "Score risk and estimate effort", "Recommend PQC replacements", "Build QUBO for phase assignment",
             "Solve with exact, greedy and SA"]
    ax.add_patch(plt.Circle((30, 84), 1.2, fc=INK))
    prev, y = (30, 82.8), 80
    for s in steps:
        b = box(ax, 13, y - 5, 34, 4.4, s, size=8.2)
        arrow(ax, prev, mid(b, "t"))
        prev = mid(b, "b")
        y -= 7.4
    top = y - 0.5
    ax.add_patch(Polygon([(30, top), (43, top - 5), (30, top - 10), (17, top - 5)], fc="white", ec=INK))
    ax.text(30, top - 5, "Qubits \u2264 20\nand QAOA\nrequested?", ha="center", va="center", fontsize=7.6)
    arrow(ax, prev, (30, top))
    box(ax, 46, top - 7.2, 13, 4.4, "Run QAOA\non simulator", size=8)
    arrow(ax, (43, top - 5), (46, top - 5), "yes", offset=(0, 1.2))
    b = box(ax, 13, top - 19, 34, 4.4, "Select lowest-energy valid plan", size=8.2)
    arrow(ax, (30, top - 10), mid(b, "t"), "no", offset=(2.5, 0))
    ax.plot([52.5, 52.5], [top - 7.2, top - 16.8], color=INK, lw=1)
    arrow(ax, (52.5, top - 16.8), (47.4, top - 16.8))
    e = box(ax, 13, top - 26.4, 34, 4.4, "Explain results and export report", size=8.2)
    arrow(ax, mid(b, "b"), mid(e, "t"))
    ax.add_patch(plt.Circle((30, top - 30.5), 1.5, fc="white", ec=INK))
    ax.add_patch(plt.Circle((30, top - 30.5), 0.9, fc=INK))
    arrow(ax, mid(e, "b"), (30, top - 29))
    save(fig, "activity")


def mosca():
    fig, ax = plt.subplots(figsize=(6.6, 2.4))
    ax.barh(1, 7, left=0, color="#7B86A8", height=0.5)
    ax.barh(1, 5, left=7, color="#E0702B", height=0.5)
    ax.barh(0, 10, left=0, color="#4B3FD6", height=0.5)
    ax.text(3.5, 1, "y: time to migrate", ha="center", va="center", color="white", fontsize=9)
    ax.text(9.5, 1, "x: data must stay secret", ha="center", va="center", color="white", fontsize=9)
    ax.text(5, 0, "z: time until a large quantum computer", ha="center", va="center", color="white", fontsize=9)
    ax.axvline(10, color="#D6334A", linestyle="--")
    ax.text(11, 0, "exposed if x + y > z", color="#D6334A", va="center", fontsize=9)
    ax.set_yticks([])
    ax.set_xlabel("Years from today (illustrative)")
    ax.set_xlim(0, 15)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    save(fig, "mosca")


def qaoa_circuit():
    model = build_qubo(["A", "B"], [90, 40], [3, 2], [(1, 0)], phases=2)
    qc, _, _ = solvers.qaoa_circuit(model, p=1)
    fig = qc.draw(output="mpl", fold=-1, scale=0.75)
    fig.savefig(OUT / "qaoa_circuit.png", dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def sample_figures():
    a = pipeline.analyze(ROOT / "sample_app" / "legacy")
    pipeline.plan(a, use=("Exact", "Greedy", "Simulated annealing"))
    m, best = a.model, pipeline.best_result(a)
    short = [n.replace(".py", "") for n in m.names]

    fig, ax = plt.subplots(figsize=(6.4, 5.2))
    labels = [f"{s}|P{p + 1}" for s in short for p in range(m.phases)]
    lim = np.abs(m.Q).max()
    im = ax.imshow(m.Q, cmap="RdBu_r", vmin=-lim, vmax=lim)
    ax.set_xticks(range(len(labels)), labels, rotation=90, fontsize=6.5)
    ax.set_yticks(range(len(labels)), labels, fontsize=6.5)
    fig.colorbar(im, shrink=0.8, label="coefficient")
    save(fig, "qubo_heatmap")

    fig, ax = plt.subplots(figsize=(5.6, 3.4))
    g = nx.DiGraph()
    g.add_nodes_from(c.name for c in a.components)
    g.add_edges_from((c.name, d) for c in a.components for d in c.depends_on)
    pos = {"keystore.py": (0, 0), "integrity.py": (2.2, 0), "key_exchange.py": (-1.6, 1), "signing.py": (0, 1), "envelope.py": (1.6, 1)}
    risk = {c.name: c.risk for c in a.components}
    nx.draw_networkx_nodes(g, pos, node_color=[LEVELS[level(risk[n])] for n in g], node_size=1500, ax=ax)
    nx.draw_networkx_edges(g, pos, ax=ax, arrowsize=16, node_size=1500, edge_color=LINE)
    nx.draw_networkx_labels(g, pos, {n: f"{n[:-3]}\n{risk[n]:.0f}" for n in g}, font_size=7.5, font_color="white", ax=ax)
    ax.axis("off")
    ax.margins(0.18)
    save(fig, "sample_deps")

    fig, ax = plt.subplots(figsize=(6, 2.8))
    order = np.argsort(m.risks)
    ax.barh([short[i] for i in order], m.risks[order], color=[LEVELS[level(m.risks[i])] for i in order])
    ax.set_xlim(0, 100)
    ax.set_xlabel("Risk score (0 to 100)")
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    save(fig, "risk_bars")

    fig, ax = plt.subplots(figsize=(5.2, 2.6))
    grid = np.array(best.x).reshape(m.n, m.phases)
    ax.imshow(grid, cmap="Purples", vmin=0, vmax=1.6)
    for i in range(m.n):
        for p in range(m.phases):
            ax.text(p, i, int(grid[i, p]), ha="center", va="center", fontsize=11,
                    color="white" if grid[i, p] else INK)
    ax.set_xticks(range(m.phases), [f"Phase {p + 1}" for p in range(m.phases)])
    ax.set_yticks(range(m.n), short)
    save(fig, "plan_grid")

    fig, ax = plt.subplots(figsize=(6.2, 2.8))
    energies = solvers.all_energies(m)
    mask = solvers._feasible_mask(m, energies)
    bins = np.linspace(0, energies.max(), 70)
    ax.hist(energies[~mask], bins=bins, color="#B9BFD6", label=f"invalid bit strings ({(~mask).sum():,})")
    ax.hist(energies[mask], bins=bins, color=ACCENT, label=f"valid plans ({mask.sum():,})")
    ax.axvline(m.weights["penalty"], color="#D6334A", linestyle="--", label="penalty A = 2")
    ax.set_yscale("log")
    ax.set_xlabel("Energy")
    ax.set_ylabel("Number of bit strings")
    ax.legend(fontsize=8)
    save(fig, "energy_hist")

    fig, ax = plt.subplots(figsize=(6.2, 2.6))
    for name, r in a.results.items():
        loads = m.phase_loads(r.assignment)
        ax.plot(range(1, m.phases + 1), loads, marker="o", label=f"{name} (energy {r.energy:.3f})")
    ax.axhline(m.efforts.sum() / m.phases, color=LINE, linestyle=":", label="equal share")
    ax.set_xticks(range(1, m.phases + 1), [f"Phase {p}" for p in range(1, m.phases + 1)])
    ax.set_ylabel("Effort (person-days)")
    ax.legend(fontsize=7.5)
    save(fig, "plan_loads")


def er():
    fig, ax = canvas(7.4, 5.2)

    def entity(x, y, name, attrs, w=17):
        h = 3.2 + 2.0 * len(attrs)
        ax.add_patch(Rectangle((x, y - h), w, h, fc="white", ec=INK))
        ax.add_patch(Rectangle((x, y - 3.2), w, 3.2, fc=FILL, ec=INK))
        ax.text(x + w / 2, y - 1.6, name, ha="center", va="center", fontweight="bold", fontsize=8.5)
        for i, t in enumerate(attrs):
            ax.text(x + 0.8, y - 4.4 - 2.0 * i, t, fontsize=7.2, va="center")
        return (x, y - h, w, h)

    def rel(a, b, text, la, lb, offset=(0, 1.1)):
        ax.plot([a[0], b[0]], [a[1], b[1]], color=INK, lw=1)
        ax.text((a[0] + b[0]) / 2 + offset[0], (a[1] + b[1]) / 2 + offset[1], text, ha="center", fontsize=7.2, color=LINE)
        ax.text(a[0] + (b[0] - a[0]) * 0.1, a[1] + (b[1] - a[1]) * 0.1 - 1.2, la, fontsize=7.5, ha="center")
        ax.text(a[0] + (b[0] - a[0]) * 0.9, a[1] + (b[1] - a[1]) * 0.9 - 1.2, lb, fontsize=7.5, ha="center")

    entity(1, 50, "Project", ["path / URL", "files scanned", "readiness score"])
    entity(28, 50, "Source File", ["file name", "imports"])
    entity(55, 50, "Finding", ["line", "usage", "key size", "source"])
    entity(55, 31, "Recommendation", ["replacement", "standard", "reason"])
    entity(28, 33, "Component", ["sensitivity", "exposure", "risk", "effort"])
    entity(55, 14, "Algorithm", ["name", "family", "threat", "vulnerability"])
    entity(1, 31, "Migration Plan", ["energy", "valid"])
    entity(1, 14, "Solver", ["name", "time"])
    entity(28, 14, "Phase", ["number", "workload"])
    rel((18, 45), (28, 45), "contains", "1", "N")
    rel((45, 45), (55, 45), "contains", "1", "N")
    rel((63.5, 38.8), (63.5, 31), "receives", "1", "0..1", offset=(4.5, 0))
    rel((36.5, 42.8), (36.5, 33), "becomes", "1", "0..1", offset=(4.5, 0))
    ax.plot([72, 73.3, 73.3, 72], [44, 44, 8, 8], color=INK, lw=1)
    ax.text(71.2, 26.2, "uses (N:1)", fontsize=7.2, color=LINE, ha="right", rotation=90, va="center")
    rel((28, 26), (18, 26), "assigned by", "N", "1")
    rel((36.5, 21.8), (36.5, 14), "placed in", "N", "1", offset=(4.5, 0))
    rel((9.5, 23.8), (9.5, 14), "produced by", "N", "1", offset=(5.2, 0))
    ax.plot([45, 47, 47, 45], [27.5, 27.5, 24.5, 24.5], color=INK, lw=1)
    ax.text(47.6, 26, "depends on\n(N:M)", fontsize=7.2, color=LINE, ha="left", va="center")
    save(fig, "er")


def collect():
    results = ROOT / "experiments" / "results"
    for f in results.glob("*.png"):
        shutil.copy(f, OUT / f.name)
    shots = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if shots and shots.is_dir():
        for src, dst in (("g0", "ui_start"), ("g1", "ui_scan"), ("h2", "ui_risk"), ("g3", "ui_replace"), ("g4", "ui_plan"),
                         ("g5b", "ui_solvers"), ("g6b", "ui_after"), ("h7", "ui_summary"), ("g8", "ui_glossary"),
                         ("gh_plan", "ui_github"), ("h_report", "ui_report")):
            if (shots / f"{src}.png").exists():
                shutil.copy(shots / f"{src}.png", OUT / f"{dst}.png")


if __name__ == "__main__":
    for f in (er, architecture, dfd0, dfd1, usecase, classdiagram, sequence, activity, mosca, qaoa_circuit, sample_figures, collect):
        f()
        print("done", f.__name__)
