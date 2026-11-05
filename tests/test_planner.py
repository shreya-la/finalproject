import numpy as np
import pytest

from qsmf import pipeline, solvers
from qsmf.qubo import build_qubo, random_instance


def test_energy_matches_hand_computed_terms():
    m = build_qubo(["a", "b"], [100, 50], [1, 1], [(1, 0)], phases=2)
    # a in phase 1, b in phase 2: valid, perfectly balanced, risk = (1/2) * 0.5 * 1
    assert m.energy(m.encode([0, 1])) == pytest.approx(0.25)
    # b before a breaks the dependency: penalty 2, risk = (1/2) * 1.0 * 1
    assert m.energy(m.encode([1, 0])) == pytest.approx(2.5)
    assert m.violations([1, 0]) == 1 and m.violations([0, 1]) == 0
    # a not assigned at all: one-hot penalty
    x = m.encode([0, 1]); x[0] = 0
    assert not m.is_feasible(x) and m.energy(x) > 2


def test_objective_equals_energy_for_valid_plans():
    m = random_instance(4, 3, seed=5)
    exact = solvers.solve_exact(m)
    assert exact.feasible
    assert m.objective(exact.assignment) == pytest.approx(exact.energy)


@pytest.mark.parametrize("seed", range(4))
def test_exact_is_true_minimum_of_the_qubo(seed):
    m = random_instance(4, 3, seed=seed)          # 12 variables: all 4096 bit strings can be checked
    assert solvers.solve_exact(m).energy == pytest.approx(solvers.all_energies(m).min())


def test_ising_form_equals_qubo():
    m = random_instance(3, 3, seed=1)
    h, J, const = solvers.to_ising(m)
    for x in np.random.default_rng(0).integers(0, 2, (20, m.num_vars)):
        z = 1 - 2 * x
        assert const + h @ z + z @ J @ z == pytest.approx(m.energy(x))


@pytest.mark.parametrize("seed", range(3))
def test_solvers_agree_on_small_instances(seed):
    m = random_instance(4, 3, seed=seed)
    exact = solvers.solve_exact(m)
    sa = solvers.solve_sa(m, seed=seed)
    qaoa = solvers.solve_qaoa(m, p=2, seed=seed, backend="fast", restarts=2)
    greedy = solvers.solve_greedy(m)
    assert sa.energy == pytest.approx(exact.energy)
    assert qaoa.feasible and qaoa.energy <= exact.energy * 1.5 + 0.05
    assert greedy.feasible and greedy.energy >= exact.energy - 1e-9
    assert 0 < qaoa.info["approximation_ratio"] <= 1


def test_qiskit_circuit_matches_fast_simulator():
    from qiskit.quantum_info import Statevector

    m = random_instance(3, 2, seed=2)
    params = [0.3, 0.7, 0.4, 0.2]
    qc, gamma, beta = solvers.qaoa_circuit(m, p=2)
    from_circuit = Statevector(qc.assign_parameters({gamma: params[:2], beta: params[2:]})).probabilities()
    cost = solvers.all_energies(m) - m.offset
    direct = np.abs(solvers._fast_state(cost, m.num_vars, params[:2], params[2:])) ** 2
    assert np.allclose(from_circuit, direct, atol=1e-10)


def test_qaoa_refuses_oversized_problem_and_pipeline_falls_back():
    with pytest.raises(solvers.TooLargeForSimulator):
        solvers.solve_qaoa(random_instance(8, 3))
    analysis = pipeline.analyze("sample_app/legacy")
    pipeline.plan(analysis, phases=3, use=("Greedy", "Simulated annealing"))
    best = pipeline.best_result(analysis)
    assert best.feasible and len(pipeline.plan_table(analysis.model, best)) == 5


def test_sample_plan_respects_dependencies():
    analysis = pipeline.analyze("sample_app/legacy")
    pipeline.plan(analysis, use=("Exact",))
    phase = dict(zip(analysis.model.names, analysis.results["Exact"].assignment))
    for c in analysis.components:
        for d in c.depends_on:
            assert phase[d] <= phase[c.name]


@pytest.mark.parametrize("w_risk, w_balance", [(1.0, 1.0), (3.0, 0.0), (0.0, 3.0), (3.0, 3.0)])
def test_penalty_bound_makes_the_qubo_minimum_a_valid_plan(w_risk, w_balance):
    for seed in range(3):
        m = random_instance(4, 3, seed=seed, w_risk=w_risk, w_balance=w_balance)
        energies = solvers.all_energies(m)
        mask = solvers._feasible_mask(m, energies)
        bound = w_risk + w_balance * (1 - 1 / m.phases)
        assert energies[mask].max() <= bound + 1e-9          # every valid plan is below the bound
        assert energies[~mask].min() >= m.weights["penalty"] - 1e-9   # every invalid string pays the penalty
        assert mask[int(np.argmin(energies))]
