import importlib

import pytest

from qsmf import benchmark


@pytest.mark.parametrize("package", ["sample_app.legacy", "sample_app.migrated"])
def test_file_transfer_round_trip_and_tamper_detection(package):
    keystore = importlib.import_module(package + ".keystore")
    transfer = importlib.import_module(package + ".transfer")
    alice, bob = keystore.generate_identity(), keystore.generate_identity()
    package_ = transfer.send_file(alice, bob.public(), "a.txt", b"secret data")
    assert transfer.receive_file(bob, alice.public(), package_) == ("a.txt", b"secret data")
    package_["signature"] = package_["signature"][:-1] + bytes([package_["signature"][-1] ^ 1])
    with pytest.raises(ValueError):
        transfer.receive_file(bob, alice.public(), package_)


def test_benchmarks_produce_expected_sizes():
    rows = {r["Algorithm"]: r for r in benchmark.kem_benchmarks(2) + benchmark.signature_benchmarks(2)}
    assert rows["ML-KEM-768"]["Public key (bytes)"] == 1184
    assert rows["ML-KEM-768"]["Ciphertext / Signature (bytes)"] == 1088
    assert rows["ML-DSA-65"]["Ciphertext / Signature (bytes)"] == 3309
    assert rows["RSA-2048 (OAEP)"]["Ciphertext / Signature (bytes)"] == 256
    app = benchmark.application_benchmark(size_kb=8, repeat=2)
    assert app[1]["Crypto overhead (bytes)"] > app[0]["Crypto overhead (bytes)"]


def _app():
    from streamlit.testing.v1 import AppTest

    return AppTest.from_file("../dashboard/app.py", default_timeout=180).run()


def _click(at, label):
    next(b for b in at.button if b.label.startswith(label)).click().run()
    assert not at.exception
    return at


def _text(at):
    return " ".join(m.value for m in at.markdown)


def test_dashboard_guided_flow_end_to_end():
    at = _app()
    assert not at.exception
    assert "Choose a project" in [s.value for s in at.subheader]
    _click(at, "Next: Scan")
    assert "Step 1 of 6" in _text(at) and "What this means" in _text(at)
    _click(at, "Next: Risk")
    assert "most urgent module" in _text(at)
    _click(at, "Next: Replace")
    assert "ML-KEM" in _text(at)
    _click(at, "Next: Plan")
    assert "Phase 1" in _text(at) and "dependency rules are respected" in _text(at)
    _click(at, "Next: Solvers")
    assert "found the best plan" in _text(at)
    _click(at, "Next: Before and after")
    _click(at, "Measure speed and size")
    assert "bytes of cryptographic data" in _text(at)
    _click(at, "Next: Summary")
    assert "The migration plan" in _text(at)
    _click(at, "Back")
    assert "Step 6 of 6" in _text(at)


def test_dashboard_qaoa_step_and_glossary():
    at = _app()
    at.button_group[0].set_value("5 Solvers").run()
    assert not at.exception
    _click(at, "Run QAOA on the quantum simulator")
    assert "Qubits" in [m.label for m in at.metric]
    assert "QAOA" in _text(at)
    _click(at, "Glossary")
    assert "Shor" in _text(at)


def test_dashboard_migrated_sample_has_nothing_to_plan():
    at = _app()
    at.radio[0].set_value("After migration (post-quantum)").run()
    for step in ("4 Plan", "5 Solvers", "Summary"):
        at.button_group[0].set_value(step).run()
        assert not at.exception
    assert any("Nothing" in s.value for s in at.success) or "Nothing here needs migrating" in _text(at)


def test_dashboard_github_link_flow(monkeypatch):
    from pathlib import Path

    import qsmf.fetch

    def fake_fetch(url):
        if "missing" in url:
            raise qsmf.fetch.FetchError("owner/missing was not found.")
        return Path("sample_app/legacy").resolve(), "owner/repo"

    monkeypatch.setattr(qsmf.fetch, "fetch_github", fake_fetch)
    at = _app()
    at.button_group[1].set_value("GitHub link").run()
    assert next(b for b in at.button if b.label.startswith("Next")).disabled
    at.text_input[0].set_value("https://github.com/owner/missing")
    _click(at, "Download")
    assert any("was not found" in e.value for e in at.error)
    at.text_input[0].set_value("https://github.com/owner/repo")
    _click(at, "Download")
    assert any("owner/repo" in s.value for s in at.success)
    _click(at, "Next: Scan")
    assert "owner/repo" in [s.value for s in at.subheader]
