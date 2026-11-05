import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "dashboard"))

import explain
import ui
from qsmf import pipeline


def test_meanings_describe_the_sample_app():
    a = pipeline.analyze("sample_app/legacy")
    pipeline.plan(a, use=("Exact", "Greedy", "Simulated annealing"))
    best = pipeline.best_result(a)
    scan = " ".join(explain.scan_meaning(a))
    assert "14 places" in scan and "Shor" in scan and "MD5" in scan
    risk = " ".join(explain.risk_meaning(a.components))
    assert "`key_exchange.py`" in risk and "ECDH for key exchange" in risk
    assert "ML-KEM" in " ".join(explain.replace_meaning(a.recommendations))
    plan = " ".join(explain.plan_meaning(a.model, best))
    assert "All 4 dependency rules are respected" in plan
    solver = " ".join(explain.solver_meaning(a.results))
    assert "Exact, Simulated annealing found the best plan" in solver and "% worse" in solver


def test_meanings_for_safe_and_empty_projects(tmp_path):
    safe = pipeline.analyze("sample_app/migrated")
    assert "Nothing here needs migrating." in explain.scan_meaning(safe)
    assert explain.replace_meaning([]) == ["Every algorithm found is already quantum-safe, so nothing needs replacing."]
    (tmp_path / "readme.txt").write_text("hello")
    assert "no Python files" in explain.scan_meaning(pipeline.analyze(tmp_path))[0]
    (tmp_path / "a.py").write_text("x = 1")
    assert "No cryptography" in explain.scan_meaning(pipeline.analyze(tmp_path))[0]


def test_project_text_is_escaped_in_html():
    assert ui.rich("<script>`a<b`") == "&lt;script&gt;<code>a&lt;b</code>"
    a = pipeline.analyze("sample_app/legacy")
    report = explain.build_report("<b>x</b>", a, None, None, {})
    assert "<b>x</b>" not in report and "&lt;b&gt;x&lt;/b&gt;" in report


def test_every_glossary_entry_is_complete():
    for term, (group, short, more) in explain.GLOSSARY.items():
        assert group and short.endswith(".") and more.endswith("."), term
