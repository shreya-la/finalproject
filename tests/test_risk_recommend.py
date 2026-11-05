from qsmf import pipeline
from qsmf.models import Component, Finding
from qsmf.recommender import recommend_finding
from qsmf.risk import build_components, component_risk, readiness_score
from qsmf.scanner import scan


def comp(algorithm, usage, sensitivity=2, exposure=2):
    return Component("m.py", [Finding("m.py", 1, algorithm, usage)], sensitivity=sensitivity, exposure=exposure)


def test_risk_ordering():
    assert component_risk(comp("ECDH", "key_exchange")) > component_risk(comp("ECDSA", "signature"))
    assert component_risk(comp("ECDSA", "signature")) > component_risk(comp("MD5", "hash"))
    assert component_risk(comp("ML-KEM-768", "key_exchange")) == 0
    assert component_risk(comp("RSA", "encryption", 3, 3)) == 100
    assert component_risk(comp("RSA", "encryption", 3, 3)) > component_risk(comp("RSA", "encryption", 1, 1))


def test_transitive_dependency_through_non_crypto_module(tmp_path):
    (tmp_path / "low.py").write_text("import hashlib\nhashlib.md5(b'')\n")
    (tmp_path / "mid.py").write_text("import low\n")
    (tmp_path / "top.py").write_text("import mid\nimport hashlib\nhashlib.sha1(b'')\n")
    comps = {c.name: c for c in build_components(scan(tmp_path))}
    assert set(comps) == {"low.py", "top.py"}
    assert comps["top.py"].depends_on == ["low.py"]


def test_recommendations():
    c = comp("ECDH", "key_exchange")
    assert recommend_finding(c.findings[0], c).replacement == "ML-KEM-768"
    c = comp("RSA-OAEP", "encryption", sensitivity=3)
    assert recommend_finding(c.findings[0], c).replacement == "ML-KEM-1024"
    c = comp("ECDSA", "signature")
    assert recommend_finding(c.findings[0], c).replacement == "ML-DSA-65"
    c = comp("MD5", "hash")
    assert "SHA-256" in recommend_finding(c.findings[0], c).replacement
    c = comp("AES-128", "symmetric")
    assert recommend_finding(c.findings[0], c).replacement == "AES-256-GCM"
    c = comp("ML-DSA-65", "signature")
    assert recommend_finding(c.findings[0], c) is None


def test_sample_app_before_and_after():
    before, after = pipeline.analyze("sample_app/legacy"), pipeline.analyze("sample_app/migrated")
    assert {c.name for c in before.components} == {"envelope.py", "integrity.py", "key_exchange.py", "keystore.py",
                                                   "signing.py"}
    assert before.readiness < 60
    assert after.readiness == 100 and after.recommendations == []
    assert readiness_score([]) == 100
