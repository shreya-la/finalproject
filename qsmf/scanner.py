"""Scanner: finds where cryptography is used in a Python project.

Three sources are inspected:
  1. Python source files, parsed into a syntax tree with the standard `ast`
     module (so comments and strings are never mistaken for code).
  2. Certificate and key files (.pem, .crt, .cer, .key, .pub).
  3. requirements.txt, for crypto libraries too old to offer PQC.

The result is a crypto inventory: a list of Finding records.
"""

import ast
import re
from pathlib import Path

from .models import Finding, ScanResult

HAZ = "cryptography.hazmat.primitives."
ASYM = HAZ + "asymmetric."

# Fully-qualified call name -> (algorithm, usage)
CALL_RULES = {
    # --- pyca/cryptography: classical public-key ---
    ASYM + "rsa.generate_private_key": ("RSA", "keygen"),
    ASYM + "ec.generate_private_key": ("ECC", "keygen"),
    ASYM + "ec.derive_private_key": ("ECC", "keygen"),
    ASYM + "ec.ECDH": ("ECDH", "key_exchange"),
    ASYM + "ec.ECDSA": ("ECDSA", "signature"),
    ASYM + "dsa.generate_private_key": ("DSA", "signature"),
    ASYM + "dh.generate_parameters": ("DH", "key_exchange"),
    ASYM + "x25519.X25519PrivateKey.generate": ("X25519", "key_exchange"),
    ASYM + "x448.X448PrivateKey.generate": ("X448", "key_exchange"),
    ASYM + "ed25519.Ed25519PrivateKey.generate": ("Ed25519", "signature"),
    ASYM + "ed448.Ed448PrivateKey.generate": ("Ed448", "signature"),
    ASYM + "padding.OAEP": ("RSA-OAEP", "encryption"),
    ASYM + "padding.PKCS1v15": ("RSA-PKCS1v15", "encryption"),
    ASYM + "padding.PSS": ("RSA-PSS", "signature"),
    # --- pyca/cryptography: hashes and ciphers ---
    HAZ + "hashes.MD5": ("MD5", "hash"),
    HAZ + "hashes.SHA1": ("SHA-1", "hash"),
    HAZ + "ciphers.algorithms.TripleDES": ("3DES", "symmetric"),
    HAZ + "ciphers.algorithms.ARC4": ("RC4", "symmetric"),
    HAZ + "ciphers.algorithms.Blowfish": ("Blowfish", "symmetric"),
    HAZ + "ciphers.algorithms.AES": ("AES", "symmetric"),
    HAZ + "ciphers.algorithms.AES128": ("AES-128", "symmetric"),
    HAZ + "ciphers.algorithms.AES256": ("AES-256", "symmetric"),
    HAZ + "ciphers.aead.AESGCM.generate_key": ("AES", "symmetric"),
    HAZ + "ciphers.aead.AESCCM.generate_key": ("AES", "symmetric"),
    # --- pyca/cryptography: post-quantum ---
    ASYM + "mlkem.MLKEM768PrivateKey.generate": ("ML-KEM-768", "key_exchange"),
    ASYM + "mlkem.MLKEM1024PrivateKey.generate": ("ML-KEM-1024", "key_exchange"),
    ASYM + "mldsa.MLDSA44PrivateKey.generate": ("ML-DSA-44", "signature"),
    ASYM + "mldsa.MLDSA65PrivateKey.generate": ("ML-DSA-65", "signature"),
    ASYM + "mldsa.MLDSA87PrivateKey.generate": ("ML-DSA-87", "signature"),
    "slhdsa.KeyPair.gen": ("SLH-DSA", "signature"),
    # --- standard library ---
    "hashlib.md5": ("MD5", "hash"),
    "hashlib.sha1": ("SHA-1", "hash"),
    # --- PyCryptodome ---
    "Crypto.PublicKey.RSA.generate": ("RSA", "keygen"),
    "Crypto.PublicKey.ECC.generate": ("ECC", "keygen"),
    "Crypto.PublicKey.DSA.generate": ("DSA", "signature"),
    "Crypto.Cipher.PKCS1_OAEP.new": ("RSA-OAEP", "encryption"),
    "Crypto.Cipher.PKCS1_v1_5.new": ("RSA-PKCS1v15", "encryption"),
    "Crypto.Cipher.DES.new": ("DES", "symmetric"),
    "Crypto.Cipher.DES3.new": ("3DES", "symmetric"),
    "Crypto.Cipher.ARC4.new": ("RC4", "symmetric"),
    "Crypto.Cipher.Blowfish.new": ("Blowfish", "symmetric"),
    "Crypto.Hash.MD5.new": ("MD5", "hash"),
    "Crypto.Hash.SHA1.new": ("SHA-1", "hash"),
    "Crypto.Hash.SHA.new": ("SHA-1", "hash"),
    "Crypto.Signature.pkcs1_15.new": ("RSA-PKCS1v15", "signature"),
    "Crypto.Signature.pss.new": ("RSA-PSS", "signature"),
    "Crypto.Signature.DSS.new": ("ECDSA", "signature"),
    # --- other common libraries ---
    "rsa.newkeys": ("RSA", "keygen"),
    "rsa.encrypt": ("RSA-PKCS1v15", "encryption"),
    "rsa.sign": ("RSA-PKCS1v15", "signature"),
    "ecdsa.SigningKey.generate": ("ECDSA", "signature"),
    "paramiko.RSAKey.generate": ("RSA", "keygen"),
    "paramiko.ECDSAKey.generate": ("ECC", "keygen"),
    "paramiko.DSSKey.generate": ("DSA", "signature"),
}

# Attribute references (not calls) that indicate a legacy protocol version.
ATTRIBUTE_RULES = {
    "ssl.PROTOCOL_SSLv2": ("TLS-legacy", "protocol"),
    "ssl.PROTOCOL_SSLv3": ("TLS-legacy", "protocol"),
    "ssl.PROTOCOL_TLSv1": ("TLS-legacy", "protocol"),
    "ssl.PROTOCOL_TLSv1_1": ("TLS-legacy", "protocol"),
}

# JSON Web Token algorithm names -> (algorithm, usage)
JWT_ALGORITHMS = {"RS": "RSA-PKCS1v15", "PS": "RSA-PSS", "ES": "ECDSA"}

# requirements.txt: library -> (first version with PQC support or None, note)
DEPENDENCY_RULES = {
    "cryptography": ((48, 0), "ML-KEM and ML-DSA are available from cryptography 48."),
    "pycryptodome": (None, "PyCryptodome has no ML-KEM/ML-DSA; classical algorithms only."),
    "pycrypto": (None, "PyCrypto is unmaintained and classical-only."),
    "rsa": (None, "The 'rsa' package implements RSA only."),
    "ecdsa": (None, "The 'ecdsa' package implements elliptic-curve signatures only."),
    "pyjwt": (None, "JWTs signed with RS*/ES*/PS* algorithms are quantum-vulnerable."),
    "paramiko": (None, "SSH keys and key exchange in Paramiko are classical."),
}

CERT_SUFFIXES = {".pem", ".crt", ".cer", ".key", ".pub"}
SKIP_DIRS = {".venv", "venv", "env", "__pycache__", ".git", "node_modules", "site-packages", "build", "dist"}
TEST_DIRS = {"tests", "test", "testing"}


def _is_test_file(relative_path):
    """Test code is not part of the shipped system, so it is left out of the inventory."""
    name = relative_path.name
    return (bool(TEST_DIRS.intersection(relative_path.parts[:-1])) or name.startswith("test_")
            or name.endswith("_test.py") or name == "conftest.py")


def _dotted(node):
    """Turn an expression like `a.b.c` into the list ['a', 'b', 'c'] (or None)."""
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return parts[::-1]
    return None


class _Visitor(ast.NodeVisitor):
    """Walks one file's syntax tree and records crypto usage and imports."""

    def __init__(self, relpath, lines):
        self.relpath = relpath
        self.lines = lines
        self.aliases = {}         # local name -> fully qualified name
        self.findings = []
        self._seen = set()
        self.raw_imports = []     # (level, module, name) for the dependency graph

    # --- imports: remember what each local name really refers to ---
    def visit_Import(self, node):
        for a in node.names:
            if a.asname:
                self.aliases[a.asname] = a.name
            else:
                top = a.name.split(".")[0]
                self.aliases[top] = top
            self.raw_imports.append((0, a.name, None))

    def visit_ImportFrom(self, node):
        module = node.module or ""
        for a in node.names:
            self.aliases[a.asname or a.name] = f"{module}.{a.name}" if module else a.name
            self.raw_imports.append((node.level, module, a.name))

    def _qualified(self, node):
        parts = _dotted(node)
        if not parts:
            return None
        head = self.aliases.get(parts[0])
        if head is None:
            return None
        return ".".join([head] + parts[1:])

    def _add(self, node, algorithm, usage, key_size=None):
        line = getattr(node, "lineno", 0)
        text = self.lines[line - 1].strip() if 0 < line <= len(self.lines) else ""
        key = (line, algorithm, usage)
        if key not in self._seen:   # the same call written twice on one line counts once
            self._seen.add(key)
            self.findings.append(Finding(self.relpath, line, algorithm, usage, key_size, text))

    # --- calls ---
    def visit_Call(self, node):
        name = self._qualified(node.func)
        if name in CALL_RULES:
            algorithm, usage = CALL_RULES[name]
            key_size = self._key_size(node, name)
            if algorithm == "AES" and key_size in (128, 192, 256):
                algorithm = f"AES-{key_size}"
            self._add(node, algorithm, usage, key_size)
        elif name == "hashlib.new" and node.args:
            arg = node.args[0]
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                h = arg.value.lower().replace("-", "")
                if h == "md5":
                    self._add(node, "MD5", "hash")
                elif h == "sha1":
                    self._add(node, "SHA-1", "hash")
        elif name in ("jwt.encode", "jwt.decode"):
            self._jwt(node)
        self.generic_visit(node)

    def visit_Attribute(self, node):
        name = self._qualified(node)
        if name in ATTRIBUTE_RULES:
            self._add(node, *ATTRIBUTE_RULES[name])
        self.generic_visit(node)

    def _jwt(self, node):
        for kw in node.keywords:
            if kw.arg not in ("algorithm", "algorithms"):
                continue
            values = kw.value.elts if isinstance(kw.value, (ast.List, ast.Tuple)) else [kw.value]
            for v in values:
                if isinstance(v, ast.Constant) and isinstance(v.value, str):
                    algorithm = JWT_ALGORITHMS.get(v.value[:2])
                    if algorithm:
                        self._add(node, algorithm, "signature")

    def _key_size(self, node, name):
        """Read the key size from the call's arguments when it is written literally."""
        for kw in node.keywords:
            if kw.arg in ("key_size", "bits", "bit_length") and isinstance(kw.value, ast.Constant):
                return kw.value.value
        if name.endswith(("rsa.generate_private_key", "dsa.generate_private_key")) and len(node.args) >= 2:
            if isinstance(node.args[1], ast.Constant):
                return node.args[1].value
        if name.endswith((".RSA.generate", ".DSA.generate", "rsa.newkeys", ".RSAKey.generate")) and node.args:
            if isinstance(node.args[0], ast.Constant):
                return node.args[0].value
        if name.endswith("ec.generate_private_key") and node.args:
            # curve is written as ec.SECP256R1(); take the digits from its name
            curve = node.args[0].func if isinstance(node.args[0], ast.Call) else node.args[0]
            parts = _dotted(curve)
            if parts:
                m = re.search(r"(\d{3})", parts[-1])
                if m:
                    return int(m.group(1))
        return None


def _python_files(root):
    for path in sorted(root.rglob("*.py")):
        relative = path.relative_to(root)
        if not SKIP_DIRS.intersection(relative.parts) and not _is_test_file(relative):
            yield path


def _resolve_imports(root, relpath, raw_imports, known):
    """Map one file's import statements onto other files inside the project."""
    pkg_parts = list(Path(relpath).parts[:-1])
    targets = set()
    for level, module, name in raw_imports:
        if level:
            base = pkg_parts[: len(pkg_parts) - (level - 1)] if level > 1 else pkg_parts
        else:
            base = []
        mod_parts = base + (module.split(".") if module else [])
        candidates = [mod_parts + [name]] if name else []
        candidates.append(mod_parts)
        for parts in candidates:
            if not parts:
                continue
            for cand in ("/".join(parts) + ".py", "/".join(parts) + "/__init__.py"):
                if cand in known and cand != relpath:
                    targets.add(cand)
                    break
            else:
                continue
            break
    return targets


def _scan_python(root, result):
    files = list(_python_files(root))
    known = {p.relative_to(root).as_posix() for p in files}
    for path in files:
        rel = path.relative_to(root).as_posix()
        try:
            source = path.read_text(encoding="utf-8", errors="replace")
            tree = ast.parse(source, filename=rel)
        except (SyntaxError, ValueError, OSError) as exc:
            result.skipped.append((rel, f"could not parse: {exc}"))
            continue
        visitor = _Visitor(rel, source.splitlines())
        visitor.visit(tree)
        result.files_scanned += 1
        result.findings.extend(visitor.findings)
        result.imports[rel] = _resolve_imports(root, rel, visitor.raw_imports, known)


def _key_finding(rel, key, label):
    """Describe a public or private key object loaded from a file."""
    from cryptography.hazmat.primitives.asymmetric import dsa, ec, ed448, ed25519, mldsa, mlkem, rsa

    kind = type(key).__name__
    if isinstance(key, (rsa.RSAPublicKey, rsa.RSAPrivateKey)):
        return Finding(rel, 0, "RSA", "certificate", key.key_size, label, "certificate")
    if isinstance(key, (ec.EllipticCurvePublicKey, ec.EllipticCurvePrivateKey)):
        return Finding(rel, 0, "ECC", "certificate", key.curve.key_size, f"{label} ({key.curve.name})", "certificate")
    if isinstance(key, (dsa.DSAPublicKey, dsa.DSAPrivateKey)):
        return Finding(rel, 0, "DSA", "certificate", key.key_size, label, "certificate")
    if isinstance(key, (ed25519.Ed25519PublicKey, ed25519.Ed25519PrivateKey)):
        return Finding(rel, 0, "Ed25519", "certificate", 256, label, "certificate")
    if isinstance(key, (ed448.Ed448PublicKey, ed448.Ed448PrivateKey)):
        return Finding(rel, 0, "Ed448", "certificate", 456, label, "certificate")
    for size in ("44", "65", "87"):
        if kind.startswith(f"MLDSA{size}"):
            return Finding(rel, 0, f"ML-DSA-{size}", "certificate", None, label, "certificate")
    for size in ("768", "1024"):
        if kind.startswith(f"MLKEM{size}"):
            return Finding(rel, 0, f"ML-KEM-{size}", "certificate", None, label, "certificate")
    return None


def _scan_key_files(root, result):
    from cryptography import x509
    from cryptography.hazmat.primitives import serialization

    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in CERT_SUFFIXES:
            continue
        if SKIP_DIRS.intersection(path.relative_to(root).parts) or _is_test_file(path.relative_to(root)):
            continue
        rel = path.relative_to(root).as_posix()
        try:
            data = path.read_bytes()
        except OSError as exc:
            result.skipped.append((rel, f"could not read: {exc}"))
            continue
        finding = None
        try:
            if b"BEGIN CERTIFICATE" in data:
                cert = x509.load_pem_x509_certificate(data)
                expiry = cert.not_valid_after_utc.date().isoformat()
                finding = _key_finding(rel, cert.public_key(), f"X.509 certificate, expires {expiry}")
            elif b"PRIVATE KEY" in data:
                key = serialization.load_pem_private_key(data, password=None)
                finding = _key_finding(rel, key, "private key file")
            elif b"PUBLIC KEY" in data:
                key = serialization.load_pem_public_key(data)
                finding = _key_finding(rel, key, "public key file")
            else:
                continue
        except Exception as exc:  # encrypted or malformed key: report, do not stop
            result.skipped.append((rel, f"could not load key material: {exc}"))
            continue
        result.files_scanned += 1
        if finding:
            result.findings.append(finding)


def _scan_requirements(root, result):
    for path in sorted(root.rglob("requirements*.txt")):
        if SKIP_DIRS.intersection(path.relative_to(root).parts):
            continue
        rel = path.relative_to(root).as_posix()
        result.files_scanned += 1
        for lineno, raw in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            line = raw.split("#")[0].strip()
            m = re.match(r"([A-Za-z0-9_.\-]+)\s*(?:[=<>~!]=?\s*([0-9]+)(?:\.([0-9]+))?)?", line)
            if not m or m.group(1).lower() not in DEPENDENCY_RULES:
                continue
            name = m.group(1).lower()
            pqc_from, note = DEPENDENCY_RULES[name]
            if pqc_from and m.group(2):
                version = (int(m.group(2)), int(m.group(3) or 0))
                if version >= pqc_from:
                    continue
            result.findings.append(Finding(rel, lineno, "Library", "dependency", None, f"{line}: {note}", "dependency"))


def scan(path):
    """Scan a project folder and return a ScanResult (the crypto inventory)."""
    root = Path(path).resolve()
    if not root.is_dir():
        raise NotADirectoryError(f"Not a folder: {root}")
    result = ScanResult(root=str(root))
    _scan_python(root, result)
    _scan_key_files(root, result)
    _scan_requirements(root, result)
    return result
