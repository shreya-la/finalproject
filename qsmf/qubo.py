"""QUBO formulation of the migration-planning problem.

Decision: assign each of n components to one of P migration phases.
Binary variable x[i,p] = 1 means "component i is migrated in phase p".
The variable for (i, p) is stored at index i*P + p.

Energy to minimise  E(x) = H_risk + H_onehot + H_dep + H_balance

  H_risk    = (w_risk / n) * sum_i sum_p  r_i * (p / (P-1)) * x[i,p]
              High-risk components should go in early phases.
  H_onehot  = A * sum_i (1 - sum_p x[i,p])^2
              Each component goes in exactly one phase.
  H_dep     = B * sum_{(i,j)} sum_{p<q} x[i,p] * x[j,q]
              If i depends on j, i must not be migrated before j.
  H_balance = C * sum_p (sum_i e_i * x[i,p] - 1/P)^2
              Spread the effort evenly across the phases.

r_i is risk scaled to 0..1 and e_i is effort as a fraction of total effort.
All terms are at most quadratic in x, which is exactly the QUBO form.
"""

from dataclasses import dataclass, field

import numpy as np


@dataclass
class MigrationQubo:
    names: list                  # component names
    risks: np.ndarray            # raw risk per component (0..100)
    efforts: np.ndarray          # raw effort per component (person-days)
    deps: list                   # (i, j): component i depends on component j
    phases: int
    Q: np.ndarray                # upper-triangular QUBO matrix
    offset: float                # constant term of the energy
    weights: dict = field(default_factory=dict)

    @property
    def n(self):
        return len(self.names)

    @property
    def num_vars(self):
        return self.n * self.phases

    def var(self, i, p):
        return i * self.phases + p

    def energy(self, x):
        """Energy of one bit vector, or of every row of a 2-D array of bit vectors."""
        x = np.asarray(x, dtype=float)
        return np.einsum("...i,ij,...j->...", x, self.Q, x) + self.offset

    # ---- reading a bit vector back as a plan ----
    def decode(self, x):
        """Return the phase of each component, or -1 where the one-hot rule is broken."""
        grid = np.asarray(x).reshape(self.n, self.phases)
        return [int(np.argmax(row)) if row.sum() == 1 else -1 for row in grid]

    def encode(self, assignment):
        x = np.zeros(self.num_vars, dtype=int)
        for i, p in enumerate(assignment):
            x[self.var(i, p)] = 1
        return x

    def violations(self, assignment):
        """Number of dependency rules broken by a phase assignment."""
        return sum(1 for i, j in self.deps if assignment[i] < assignment[j])

    def is_feasible(self, x):
        assignment = self.decode(x)
        return -1 not in assignment and self.violations(assignment) == 0

    def objective(self, assignment):
        """The quality terms only (risk + balance), without the penalty terms."""
        n, P, w = self.n, self.phases, self.weights
        r = self.risks / max(self.risks.max(), 1e-9)
        e = self.efforts / max(self.efforts.sum(), 1e-9)
        risk = w["risk"] / n * sum(r[i] * assignment[i] / max(P - 1, 1) for i in range(n))
        load = np.zeros(P)
        for i, p in enumerate(assignment):
            load[p] += e[i]
        return float(risk + w["balance"] * ((load - 1 / P) ** 2).sum())

    def phase_loads(self, assignment):
        load = np.zeros(self.phases)
        for i, p in enumerate(assignment):
            load[p] += self.efforts[i]
        return load


def build_qubo(names, risks, efforts, deps, phases=3, w_risk=1.0, w_balance=1.0, penalty=None):
    """Build the QUBO matrix for a migration-planning instance.

    deps is a list of (i, j) index pairs meaning "component i depends on j".
    penalty is the weight A = B of the two constraint terms. A valid plan has
    energy at most w_risk + w_balance * (1 - 1/P), and any invalid bit string has
    energy at least `penalty`, so a penalty above that bound guarantees that the
    minimum-energy bit string is a valid plan. The default is chosen that way.
    """
    if penalty is None:
        penalty = max(2.0, w_risk + w_balance)
    n, P = len(names), phases
    risks = np.asarray(risks, dtype=float)
    efforts = np.asarray(efforts, dtype=float)
    r = risks / max(risks.max(), 1e-9)
    e = efforts / max(efforts.sum(), 1e-9)
    N = n * P
    Q = np.zeros((N, N))
    offset = 0.0
    v = lambda i, p: i * P + p

    def add(a, b, value):
        if a > b:
            a, b = b, a
        Q[a, b] += value

    # H_risk
    for i in range(n):
        for p in range(P):
            add(v(i, p), v(i, p), w_risk / n * r[i] * p / max(P - 1, 1))

    # H_onehot: A*(1 - sum_p x)^2 = A*(1 - sum_p x + 2*sum_{p<q} x_p x_q), using x^2 = x
    for i in range(n):
        offset += penalty
        for p in range(P):
            add(v(i, p), v(i, p), -penalty)
            for q in range(p + 1, P):
                add(v(i, p), v(i, q), 2 * penalty)

    # H_dep: i depends on j, so "i in phase p, j in a later phase q" is penalised
    for i, j in deps:
        for p in range(P):
            for q in range(p + 1, P):
                add(v(i, p), v(j, q), penalty)

    # H_balance: C * sum_p (sum_i e_i x_ip - 1/P)^2
    for p in range(P):
        offset += w_balance / P**2
        for i in range(n):
            add(v(i, p), v(i, p), w_balance * (e[i] ** 2 - 2 * e[i] / P))
            for k in range(i + 1, n):
                add(v(i, p), v(k, p), 2 * w_balance * e[i] * e[k])

    return MigrationQubo(
        names=list(names), risks=risks, efforts=efforts, deps=list(deps), phases=P, Q=Q, offset=offset,
        weights={"risk": w_risk, "balance": w_balance, "penalty": penalty},
    )


def qubo_from_components(components, phases=3, **weights):
    """Build the QUBO from the Component records. Only vulnerable components are planned."""
    todo = [c for c in components if c.risk > 0]
    index = {c.name: i for i, c in enumerate(todo)}
    deps = [(index[c.name], index[d]) for c in todo for d in c.depends_on if d in index]
    return build_qubo([c.name for c in todo], [c.risk for c in todo], [c.effort for c in todo], deps, phases, **weights)


def random_instance(n, phases=3, edge_prob=0.3, seed=0, **weights):
    """A synthetic instance with n components, for the scaling experiments."""
    rng = np.random.default_rng(seed)
    risks = rng.uniform(20, 100, n).round(1)
    efforts = rng.uniform(1, 8, n).round(1)
    # edges only from higher to lower index, so the dependency graph has no cycles
    deps = [(i, j) for i in range(n) for j in range(i) if rng.random() < edge_prob]
    return build_qubo([f"C{i}" for i in range(n)], risks, efforts, deps, phases, **weights)
