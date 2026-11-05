"""Pipeline: runs the whole analysis in order and returns everything the dashboard shows.

scan -> components + risk -> recommendations -> QUBO -> migration plan
"""

from dataclasses import dataclass, field

from . import solvers
from .qubo import qubo_from_components
from .recommender import recommend, recommend_loose
from .risk import build_components, readiness_score
from .scanner import scan


@dataclass
class Analysis:
    scan: object
    components: list
    recommendations: list
    other_recommendations: list      # certificates and key files
    readiness: float
    model: object = None             # the QUBO (None when nothing needs migrating)
    results: dict = field(default_factory=dict)   # solver name -> SolveResult
    notices: list = field(default_factory=list)


def analyze(path, overrides=None):
    """Scan a project and score it. Planning is a separate step (see plan)."""
    result = scan(path)
    components = build_components(result, overrides)
    loose = [f for f in result.findings if f.source == "certificate"]
    return Analysis(
        scan=result,
        components=components,
        recommendations=recommend(components),
        other_recommendations=recommend_loose(loose),
        readiness=readiness_score(components),
    )


def plan(analysis, phases=3, use=("Exact", "Greedy", "Simulated annealing", "QAOA"),
         w_risk=1.0, w_balance=1.0, qaoa_layers=2, seed=0):
    """Build the QUBO and solve it with each requested solver."""
    analysis.results, analysis.notices = {}, []
    if not any(c.risk > 0 for c in analysis.components):
        analysis.model = None
        analysis.notices.append("No vulnerable components: nothing to migrate.")
        return analysis
    analysis.model = qubo_from_components(analysis.components, phases, w_risk=w_risk, w_balance=w_balance)
    for name in use:
        run_solver(analysis, name, qaoa_layers=qaoa_layers, seed=seed)
    return analysis


def run_solver(analysis, name, qaoa_layers=2, seed=0):
    """Run one solver on the current QUBO and store its result. Returns the result or None if skipped."""
    model = analysis.model
    try:
        if name == "QAOA":
            big = model.num_vars > 15      # fewer optimiser starts keep large runs under a minute
            r = solvers.solve_qaoa(model, p=qaoa_layers, seed=seed, restarts=2 if big else 4,
                                   maxiter=100 if big else 150)
        elif name == "Simulated annealing":
            r = solvers.solve_sa(model, seed=seed)
        else:
            r = solvers.SOLVERS[name](model)
    except solvers.TooLargeForSimulator as exc:
        note = f"{name} skipped: {exc}. The other solvers were used instead."
        if note not in analysis.notices:
            analysis.notices.append(note)
        return None
    analysis.results[name] = r
    return r


def best_result(analysis):
    """The lowest-energy valid plan among the solvers that ran."""
    valid = [r for r in analysis.results.values() if r.feasible]
    return min(valid, key=lambda r: r.energy) if valid else None


def plan_table(model, result):
    """Rows describing a plan: one per component, ordered by phase."""
    rows = []
    for i, phase in enumerate(result.assignment):
        rows.append({
            "Phase": phase + 1 if phase >= 0 else "invalid",
            "Component": model.names[i],
            "Risk": float(model.risks[i]),
            "Effort (days)": float(model.efforts[i]),
            "Depends on": ", ".join(model.names[j] for a, j in model.deps if a == i) or "-",
        })
    return sorted(rows, key=lambda r: (str(r["Phase"]), -r["Risk"]))
