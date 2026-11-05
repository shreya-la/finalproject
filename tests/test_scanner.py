import textwrap

from qsmf.scanner import scan


def write(tmp_path, name, code):
    path = tmp_path / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(code))


def algorithms(tmp_path):
    return sorted((f.algorithm, f.usage, f.key_size) for f in scan(tmp_path).findings)


def test_detects_rsa_and_ecc_with_key_sizes(tmp_path):
    write(tmp_path, "a.py", """
        from cryptography.hazmat.primitives.asymmetric import rsa, ec
        k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        e = ec.generate_private_key(ec.SECP384R1())
    """)
    assert algorithms(tmp_path) == [("ECC", "keygen", 384), ("RSA", "keygen", 2048)]


def test_follows_import_aliases(tmp_path):
    write(tmp_path, "a.py", """
        import hashlib as h
        from hashlib import sha1 as weak
        h.md5(b"x")
        weak(b"x")
        h.new("sha1")
        h.sha256(b"x")
    """)
    assert [a for a, _, _ in algorithms(tmp_path)] == ["MD5", "SHA-1", "SHA-1"]


def test_ignores_comments_and_strings(tmp_path):
    write(tmp_path, "a.py", """
        # rsa.generate_private_key(key_size=1024)
        text = "hashlib.md5 is weak"
    """)
    assert algorithms(tmp_path) == []


def test_detects_pycryptodome_jwt_and_tls(tmp_path):
    write(tmp_path, "a.py", """
        import ssl, jwt
        from Crypto.PublicKey import RSA
        from Crypto.Cipher import DES3
        key = RSA.generate(1024)
        c = DES3.new(b"k" * 24, DES3.MODE_ECB)
        t = jwt.encode({}, key, algorithm="RS256")
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLSv1)
    """)
    assert algorithms(tmp_path) == [("3DES", "symmetric", None), ("RSA", "keygen", 1024),
                                    ("RSA-PKCS1v15", "signature", None), ("TLS-legacy", "protocol", None)]


def test_pqc_is_recognised_as_safe(tmp_path):
    write(tmp_path, "a.py", """
        from cryptography.hazmat.primitives.asymmetric.mlkem import MLKEM768PrivateKey
        k = MLKEM768PrivateKey.generate()
    """)
    (f,) = scan(tmp_path).findings
    assert f.algorithm == "ML-KEM-768" and not f.vulnerable


def test_broken_file_is_skipped_not_fatal(tmp_path):
    write(tmp_path, "bad.py", "def broken(:\n")
    write(tmp_path, "ok.py", "import hashlib\nhashlib.md5(b'')\n")
    result = scan(tmp_path)
    assert [s[0] for s in result.skipped] == ["bad.py"]
    assert len(result.findings) == 1


def test_requirements_flag_old_crypto_library(tmp_path):
    write(tmp_path, "requirements.txt", "cryptography==41.0.7\nrequests==2.0\n")
    assert [f.usage for f in scan(tmp_path).findings] == ["dependency"]
    write(tmp_path, "requirements.txt", "cryptography>=48.0\n")
    assert scan(tmp_path).findings == []


def test_internal_imports_resolved(tmp_path):
    write(tmp_path, "pkg/__init__.py", "")
    write(tmp_path, "pkg/low.py", "import hashlib\nhashlib.md5(b'')\n")
    write(tmp_path, "pkg/mid.py", "from . import low\n")
    write(tmp_path, "pkg/top.py", "from .mid import x\nimport hashlib\nhashlib.sha1(b'')\n")
    result = scan(tmp_path)
    assert result.imports["pkg/mid.py"] == {"pkg/low.py"}
    assert result.imports["pkg/top.py"] == {"pkg/mid.py"}


def test_test_code_is_left_out(tmp_path):
    write(tmp_path, "app.py", "import hashlib\nhashlib.md5(b'')\n")
    write(tmp_path, "tests/helpers.py", "import hashlib\nhashlib.md5(b'')\n")
    write(tmp_path, "test_app.py", "import hashlib\nhashlib.md5(b'')\n")
    assert [f.file for f in scan(tmp_path).findings] == ["app.py"]


def test_sample_certificates():
    legacy = [f for f in scan("sample_app/legacy").findings if f.source == "certificate"]
    migrated = [f for f in scan("sample_app/migrated").findings if f.source == "certificate"]
    assert [(f.algorithm, f.key_size) for f in legacy] == [("RSA", 2048)]
    assert [f.algorithm for f in migrated] == ["ML-DSA-65"]
