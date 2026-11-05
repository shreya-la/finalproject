"""Solvers for the migration QUBO: exact, greedy, simulated annealing, and QAOA.

Every solver takes a MigrationQubo and returns a SolveResult, so they can be
compared on the same instance.
"""

import itertools
import time
from dataclasses import dataclass, field

import numpy as np

MAX_QAOA_QUBITS = 20        # 2^20 amplitudes is the practical laptop limit
QISKIT_BACKEND_QUBITS = 12  # above this the Qiskit statevector run is slow, so "auto" uses the fast simulator


class TooLargeForSimulator(Exception):
    """Raised when an instance needs more qubits than the simulator can handle."""


@dataclass
class SolveResult:
    solver: str
    x: np.ndarray                 # best bit vector found
    assignment: list              # phase per component (-1 = invalid)
    energy: float
    feasible: bool
    seconds: float
    info: dict = field(default_factory=dict)


def _result(model, solver, x, start, **info):
    x = np.asarray(x, dtype=int)
    return SolveResult(solver, x, model.decode(x), float(model.energy(x)), model.is_feasible(x),
                       time.perf_counter() - start, info)


# --------------------------------------------------------------------------
# Exact: try every way of giving each component one phase
# --------------------------------------------------------------------------
def solve_exact(model, limit=5_000_000, chunk=20_000):
    """Guaranteed optimum by enumerating all P^n one-phase-per-component assignments."""
    start = time.perf_counter()
    n, P = model.n, model.phases
    if P**n > limit:
        raise TooLargeForSimulator(f"{P}^{n} assignments is too many to enumerate")
    best_e, best_x = np.inf, None
    it = itertools.product(range(P), repeat=n)
    rows = np.arange(n) * P
    while True:
        block = list(itertools.islice(it, chunk))
        if not block:
            break
        idx = np.asarray(block) + rows
        X = np.zeros((len(block), model.num_vars))
        np.put_along_axis(X, idx, 1.0, axis=1)
        e = model.energy(X)
        k = int(np.argmin(e))
        if e[k] < best_e:
            best_e, best_x = float(e[k]), X[k].copy()
    return _result(model, "Exact", best_x, start, evaluated=P**n)


# --------------------------------------------------------------------------
# Greedy baseline: what a planner would do by hand
# --------------------------------------------------------------------------
def solve_greedy(model):
    """Take components in risk order (dependencies first) and fill phases up to an equal share of effort."""
    start = time.perf_counter()
    n, P = model.n, model.phases
    needs = {i: {j for a, j in model.deps if a == i} for i in range(n)}
    capacity = model.efforts.sum() / P
    assignment, done, phase, load = [0] * n, set(), 0, 0.0
    while len(done) < n:
        ready = [i for i in range(n) if i not in done and needs[i] <= done]
        if not ready:  # dependency cycle: fall back to plain risk order
            ready = [i for i in range(n) if i not in done]
        i = max(ready, key=lambda k: model.risks[k])
        if load > 0 and load + model.efforts[i] > capacity + 1e-9 and phase < P - 1:
            phase, load = phase + 1, 0.0
        assignment[i] = phase
        load += model.efforts[i]
        done.add(i)
    # Modules that import each other in a circle must share a phase: push the
    # earlier one back until no dependency rule is broken.
    changed = True
    while changed:
        changed = False
        for i, j in model.deps:
            if assignment[i] < assignment[j]:
                assignment[i], changed = assignment[j], True
    return _result(model, "Greedy", model.encode(assignment), start)


# --------------------------------------------------------------------------
# Simulated annealing on the QUBO
# --------------------------------------------------------------------------
def solve_sa(model, sweeps=400, restarts=8, t_start=2.0, t_end=0.02, seed=0):
    """Classical simulated annealing: flip one bit at a time, accept worse moves with falling probability."""
    start = time.perf_counter()
    rng = np.random.default_rng(seed)
    N = model.num_vars
    S = model.Q + model.Q.T            # symmetric couplings
    diag = np.diag(model.Q).copy()
    np.fill_diagonal(S, 0.0)
    temps = np.geomspace(t_start, t_end, sweeps)
    best_e, best_x = np.inf, None
    for _ in range(restarts):
        x = model.encode(rng.integers(0, model.phases, model.n)).astype(float)
        field_ = S @ x                 # field_[k] = sum_j S[k,j] x[j]
        e = float(model.energy(x))
        for T in temps:
            for k in rng.permutation(N):
                delta = (1 - 2 * x[k]) * (diag[k] + field_[k])   # energy change if bit k flips
                if delta <= 0 or rng.random() < np.exp(-delta / T):
                    step = 1 - 2 * x[k]
                    x[k] += step
                    field_ += S[:, k] * step
                    e += delta
                    if e < best_e - 1e-12:
                        best_e, best_x = e, x.copy()
    return _result(model, "Simulated annealing", best_x, start, sweeps=sweeps, restarts=restarts)


# --------------------------------------------------------------------------
# QAOA
# --------------------------------------------------------------------------
def all_energies(model, chunk_bits=16):
    """Energy of every one of the 2^N bit strings. Bit k of the index is variable k (Qiskit ordering)."""
    N = model.num_vars
    out = np.empty(2**N)
    size = 2 ** min(chunk_bits, N)
    bits = np.arange(N)
    for lo in range(0, 2**N, size):
        idx = np.arange(lo, lo + size)
        X = ((idx[:, None] >> bits) & 1).astype(float)
        out[lo:lo + size] = model.energy(X)
    return out


def to_ising(model):
    """Rewrite the QUBO with spins z = 1 - 2x: E = const + sum h_i z_i + sum J_ij z_i z_j."""
    Q, N = model.Q, model.num_vars
    h = np.zeros(N)
    J = np.zeros((N, N))
    const = model.offset
    for i in range(N):
        h[i] -= Q[i, i] / 2
        const += Q[i, i] / 2
        for j in range(i + 1, N):
            if Q[i, j]:
                J[i, j] = Q[i, j] / 4
                h[i] -= Q[i, j] / 4
                h[j] -= Q[i, j] / 4
                const += Q[i, j] / 4
    return h, J, const


def qaoa_circuit(model, p=1, scale=1.0):
    """The QAOA circuit as a Qiskit QuantumCircuit with parameters gamma[0..p-1], beta[0..p-1]."""
    from qiskit import QuantumCircuit
    from qiskit.circuit import ParameterVector

    h, J, _ = to_ising(model)
    h, J = h / scale, J / scale
    N = model.num_vars
    gamma, beta = ParameterVector("gamma", p), ParameterVector("beta", p)
    qc = QuantumCircuit(N)
    qc.h(range(N))                               # equal superposition of all plans
    for layer in range(p):
        for i in range(N):                       # cost layer: phase each state by its energy
            for j in range(i + 1, N):
                if J[i, j]:
                    qc.rzz(2 * gamma[layer] * J[i, j], i, j)
        for i in range(N):
            if h[i]:
                qc.rz(2 * gamma[layer] * h[i], i)
        qc.rx(2 * beta[layer], range(N))         # mixer layer: move amplitude between plans
    return qc, gamma, beta


def _fast_state(cost, N, gammas, betas):
    """QAOA state by direct linear algebra; equal to the circuit's state up to a global phase."""
    psi = np.full(2**N, 2 ** (-N / 2), dtype=complex)
    for g, b in zip(gammas, betas):
        psi *= np.exp(-1j * g * cost)            # cost layer is diagonal
        c, s = np.cos(b), -1j * np.sin(b)
        psi = psi.reshape([2] * N)
        for axis in range(N):                    # RX(2b) on every qubit
            psi = c * psi + s * np.flip(psi, axis=axis)
        psi = psi.reshape(-1)
    return psi


def solve_qaoa(model, p=2, restarts=4, maxiter=150, shots=2048, seed=0, backend="auto", starts=None):
    """QAOA on a simulator.

    backend "qiskit" builds the gate circuit and simulates it with Qiskit's
    Statevector; "fast" computes the same state with NumPy; "auto" uses Qiskit
    for small instances and the fast simulator for larger ones.
    The answer is the lowest-energy bit string among `shots` measurements.
    `starts` optionally gives the optimiser's starting angles (each: p gammas then p betas).
    """
    from scipy.optimize import minimize

    start = time.perf_counter()
    N = model.num_vars
    if N > MAX_QAOA_QUBITS:
        raise TooLargeForSimulator(
            f"{N} qubits needed ({model.n} components x {model.phases} phases); "
            f"the simulator limit is {MAX_QAOA_QUBITS}"
        )
    if backend == "auto":
        backend = "qiskit" if N <= QISKIT_BACKEND_QUBITS else "fast"
    rng = np.random.default_rng(seed)

    energies = all_energies(model)
    h, J, _ = to_ising(model)
    scale = max(np.abs(h).max(), np.abs(J).max(), 1e-9)   # keeps the angles in a sensible range
    cost = (energies - model.offset) / scale

    if backend == "qiskit":
        from qiskit.quantum_info import Statevector

        qc, gamma, beta = qaoa_circuit(model, p, scale)

        def probabilities(params):
            bound = qc.assign_parameters({gamma: params[:p], beta: params[p:]})
            return Statevector(bound).probabilities()
    else:
        def probabilities(params):
            return np.abs(_fast_state(cost, N, params[:p], params[p:])) ** 2

    evaluations = 0

    def expectation(params):
        nonlocal evaluations
        evaluations += 1
        return float(probabilities(params) @ cost)

    # First start: a linear ramp (gamma rising, beta falling), then random starts.
    ramp = np.concatenate([np.linspace(0.1, 0.5, p), np.linspace(0.5, 0.1, p)])
    if starts is None:
        starts = [ramp] + [rng.uniform(0, np.pi / 2, 2 * p) for _ in range(restarts - 1)]
    best = None
    for x0 in starts:
        res = minimize(expectation, x0, method="COBYLA", options={"maxiter": maxiter, "rhobeg": 0.3})
        if best is None or res.fun < best.fun:
            best = res

    probs = probabilities(best.x)
    probs = probs / probs.sum()
    samples = rng.choice(2**N, size=shots, p=probs)
    winner = int(samples[np.argmin(energies[samples])])
    x = (winner >> np.arange(N)) & 1

    e_min, e_max = energies.min(), energies.max()
    expected = float(probs @ energies)
    feasible_mask = _feasible_mask(model, energies)
    return _result(
        model, f"QAOA (p={p})", x, start,
        backend=backend, qubits=N, layers=p, evaluations=evaluations,
        expected_energy=expected,
        approximation_ratio=float((e_max - expected) / (e_max - e_min)),
        p_optimal=float(probs[np.isclose(energies, e_min)].sum()),
        p_feasible=float(probs[feasible_mask].sum()),
        num_optimal=int(np.isclose(energies, e_min).sum()),
        optimal_energy=float(e_min),
        params=[float(v) for v in best.x],
    )


def interpolate_angles(params):
    """Starting angles for p+1 layers from the best angles for p layers (Zhou et al., 2020)."""
    p = len(params) // 2

    def stretch(v):
        v = np.concatenate([[0.0], np.asarray(v, dtype=float), [0.0]])
        return np.array([(i / p) * v[i] + ((p - i) / p) * v[i + 1] for i in range(p + 1)])

    return np.concatenate([stretch(params[:p]), stretch(params[p:])])


def _feasible_mask(model, energies):
    """Boolean array over all 2^N bit strings: True where the string is a valid plan."""
    N, n, P = model.num_vars, model.n, model.phases
    idx = np.arange(2**N)
    mask = np.ones(2**N, dtype=bool)
    phase = np.zeros((n, 2**N), dtype=np.int8)
    for i in range(n):
        bits = (idx >> (i * P)) & (2**P - 1)
        onehot = (bits & (bits - 1)) == 0
        mask &= onehot & (bits > 0)
        phase[i] = np.log2(np.maximum(bits, 1)).astype(np.int8)
    for i, j in model.deps:
        mask &= phase[i] >= phase[j]
    return mask


SOLVERS = {
    "Exact": solve_exact,
    "Greedy": solve_greedy,
    "Simulated annealing": solve_sa,
    "QAOA": solve_qaoa,
}
