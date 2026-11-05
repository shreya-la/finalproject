"""Risk scoring: turns the crypto inventory into components with a risk and effort value.

A component is one Python module that uses cryptography. Its risk (0..100)
combines how broken its algorithms are with how sensitive and exposed it is.
"""

import json
from pathlib import Path

import networkx as nx

from . import knowledge
from .models import Component

# File-name hints used to guess a component's context when the project does not
# supply a qsmf.json file. The dashboard lets the user override these guesses.
EXPOSED_HINTS = ("net", "api", "transfer", "server", "client", "exchange", "tls", "http", "token", "auth", "socket")
SENSITIVE_HINTS = ("key", "vault", "secret", "token", "auth", "envelope", "encrypt", "password", "wallet")

LEVELS = [(70, "Critical"), (50, "High"), (25, "Medium"), (0.01, "Low"), (0, "Safe")]


def level(risk):
    for threshold, name in LEVELS:
        if risk >= threshold:
            return name
    return "Safe"


def finding_severity(finding):
    """0..1: how bad one finding is (algorithm weakness x how it is used)."""
    return knowledge.vulnerability(finding.algorithm) * knowledge.USAGE_WEIGHT.get(finding.usage, 0.5)


def component_risk(component):
    """0..100 risk score for a component.

    base    = 0.7 * worst finding + 0.3 * average finding   (0..1)
    context = 0.5 + 0.25 * sensitivity + 0.25 * exposure    (0.5..1, both scaled to 0..1)
    risk    = 100 * base * context
    """
    severities = [finding_severity(f) for f in component.findings]
    if not severities or max(severities) == 0:
        return 0.0
    base = 0.7 * max(severities) + 0.3 * (sum(severities) / len(severities))
    context = 0.5 + 0.25 * (component.sensitivity - 1) / 2 + 0.25 * (component.exposure - 1) / 2
    return round(100 * base * context, 1)


def component_effort(component, dependents=0):
    """Estimated person-days: 1 day base + per-finding work + retesting each dependent module."""
    work = sum(knowledge.USAGE_EFFORT.get(f.usage, 1.0) for f in component.vulnerable_findings)
    return round(1.0 + work + 0.5 * dependents, 1)


def _guess(name, hints):
    stem = Path(name).stem.lower()
    return 3 if any(h in stem for h in hints) else 2


def _load_overrides(root):
    """Optional qsmf.json: {"module.py": {"sensitivity": 3, "exposure": 1}}"""
    path = Path(root) / "qsmf.json"
    if path.is_file():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            return {}
    return {}


def build_components(scan_result, overrides=None):
    """Group code findings by module, attach dependencies, and score risk and effort."""
    settings = _load_overrides(scan_result.root)
    settings.update(overrides or {})

    by_file = {}
    for f in scan_result.findings:
        if f.source == "code":
            by_file.setdefault(f.file, []).append(f)

    # Import graph over every module, so a dependency that passes through a
    # module without crypto (A imports helper, helper imports B) is still seen.
    graph = nx.DiGraph()
    graph.add_nodes_from(scan_result.imports)
    for src, targets in scan_result.imports.items():
        graph.add_edges_from((src, t) for t in targets)

    names = sorted(by_file)
    reach = nx.DiGraph()
    reach.add_nodes_from(names)
    for a in names:
        if a in graph:
            for b in nx.descendants(graph, a):
                if b in by_file:
                    reach.add_edge(a, b)
    # Keep only direct dependencies (drop edges implied by a longer chain).
    if nx.is_directed_acyclic_graph(reach):
        reach = nx.transitive_reduction(reach)

    components = []
    for name in names:
        cfg = settings.get(name, {})
        c = Component(
            name=name,
            findings=by_file[name],
            depends_on=sorted(reach.successors(name)),
            sensitivity=int(cfg.get("sensitivity", _guess(name, SENSITIVE_HINTS))),
            exposure=int(cfg.get("exposure", _guess(name, EXPOSED_HINTS))),
        )
        c.risk = component_risk(c)
        c.effort = component_effort(c, dependents=reach.in_degree(name))
        components.append(c)
    return components


def readiness_score(components):
    """Quantum-readiness of the whole project: 100 means no vulnerable crypto remains."""
    if not components:
        return 100.0
    return round(100 - sum(c.risk for c in components) / len(components), 1)
