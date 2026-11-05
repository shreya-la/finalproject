"""Benchmark: measures classical and post-quantum algorithms on this machine.

Two levels:
  * algorithm level - key generation, encapsulation/signing, sizes
  * application level - the sample file-transfer app before and after migration
"""

import importlib
import statistics
import time

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, ed25519, mldsa, mlkem, padding, rsa, x25519

MESSAGE = b"post-quantum migration benchmark message" * 4
SECRET = bytes(range(32))


def _ms(fn, repeat):
    """Median run time of fn in milliseconds."""
    times = []
    for _ in range(repeat):
        t = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t)
    return round(statistics.median(times) * 1000, 4)


def _der(public_key):
    return public_key.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)


def _row(name, kind, safe, level, keygen, op1, op2, pk, payload, repeat):
    return {
        "Algorithm": name, "Type": kind, "Quantum-safe": safe, "Classical security (bits)": level,
        "Keygen (ms)": _ms(keygen, max(3, repeat // 5) if "RSA" in name else repeat),
        "Encapsulate / Sign (ms)": _ms(op1, repeat),
        "Decapsulate / Verify (ms)": _ms(op2, repeat),
        "Public key (bytes)": pk, "Ciphertext / Signature (bytes)": payload,
    }


def kem_benchmarks(repeat=30):
    """Key establishment: RSA-OAEP key transport, ECDH, X25519, ML-KEM."""
    rows = []
    oaep = padding.OAEP(mgf=padding.MGF1(hashes.SHA256()), algorithm=hashes.SHA256(), label=None)
    for bits, level in ((2048, 112), (3072, 128)):
        key = rsa.generate_private_key(public_exponent=65537, key_size=bits)
        ct = key.public_key().encrypt(SECRET, oaep)
        rows.append(_row(f"RSA-{bits} (OAEP)", "Key establishment", False, level,
                         lambda b=bits: rsa.generate_private_key(public_exponent=65537, key_size=b),
                         lambda: key.public_key().encrypt(SECRET, oaep), lambda: key.decrypt(ct, oaep),
                         len(_der(key.public_key())), len(ct), repeat))

    eck, peer = ec.generate_private_key(ec.SECP256R1()), ec.generate_private_key(ec.SECP256R1())

    def ecdh():  # sender creates an ephemeral key and derives the secret
        return ec.generate_private_key(ec.SECP256R1()).exchange(ec.ECDH(), peer.public_key())

    rows.append(_row("ECDH P-256", "Key establishment", False, 128,
                     lambda: ec.generate_private_key(ec.SECP256R1()), ecdh,
                     lambda: peer.exchange(ec.ECDH(), eck.public_key()), 65, 65, repeat))

    xk, xpeer = x25519.X25519PrivateKey.generate(), x25519.X25519PrivateKey.generate()
    rows.append(_row("X25519", "Key establishment", False, 128, x25519.X25519PrivateKey.generate,
                     lambda: x25519.X25519PrivateKey.generate().exchange(xpeer.public_key()),
                     lambda: xpeer.exchange(xk.public_key()), 32, 32, repeat))

    for name, cls, level in (("ML-KEM-768", mlkem.MLKEM768PrivateKey, 192), ("ML-KEM-1024", mlkem.MLKEM1024PrivateKey, 256)):
        key = cls.generate()
        _, ct = key.public_key().encapsulate()
        rows.append(_row(name, "Key establishment", True, level, cls.generate,
                         key.public_key().encapsulate, lambda k=key, c=ct: k.decapsulate(c),
                         len(key.public_key().public_bytes_raw()), len(ct), repeat))
    return rows


def signature_benchmarks(repeat=30):
    """Signatures: RSA-PSS, ECDSA, Ed25519, ML-DSA, SLH-DSA."""
    rows = []
    pss = padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.MAX_LENGTH)
    for bits, level in ((2048, 112), (3072, 128)):
        key = rsa.generate_private_key(public_exponent=65537, key_size=bits)
        sig = key.sign(MESSAGE, pss, hashes.SHA256())
        rows.append(_row(f"RSA-{bits} (PSS)", "Signature", False, level,
                         lambda b=bits: rsa.generate_private_key(public_exponent=65537, key_size=b),
                         lambda k=key: k.sign(MESSAGE, pss, hashes.SHA256()),
                         lambda k=key, s=sig: k.public_key().verify(s, MESSAGE, pss, hashes.SHA256()),
                         len(_der(key.public_key())), len(sig), repeat))

    key = ec.generate_private_key(ec.SECP256R1())
    sig = key.sign(MESSAGE, ec.ECDSA(hashes.SHA256()))
    rows.append(_row("ECDSA P-256", "Signature", False, 128, lambda: ec.generate_private_key(ec.SECP256R1()),
                     lambda: key.sign(MESSAGE, ec.ECDSA(hashes.SHA256())),
                     lambda: key.public_key().verify(sig, MESSAGE, ec.ECDSA(hashes.SHA256())), 65, len(sig), repeat))

    ek = ed25519.Ed25519PrivateKey.generate()
    esig = ek.sign(MESSAGE)
    rows.append(_row("Ed25519", "Signature", False, 128, ed25519.Ed25519PrivateKey.generate,
                     lambda: ek.sign(MESSAGE), lambda: ek.public_key().verify(esig, MESSAGE), 32, len(esig), repeat))

    for name, cls, level in (("ML-DSA-44", mldsa.MLDSA44PrivateKey, 128), ("ML-DSA-65", mldsa.MLDSA65PrivateKey, 192),
                             ("ML-DSA-87", mldsa.MLDSA87PrivateKey, 256)):
        key = cls.generate()
        sig = key.sign(MESSAGE)
        rows.append(_row(name, "Signature", True, level, cls.generate, lambda k=key: k.sign(MESSAGE),
                         lambda k=key, s=sig: k.public_key().verify(s, MESSAGE),
                         len(key.public_key().public_bytes_raw()), len(sig), repeat))

    try:  # optional package; pure-Python fallback is slow, so fewer repetitions
        from slhdsa import KeyPair, sha2_128f

        kp = KeyPair.gen(sha2_128f)
        sig = kp.sign(MESSAGE)
        rows.append(_row("SLH-DSA-SHA2-128f", "Signature", True, 128, lambda: KeyPair.gen(sha2_128f),
                         lambda: kp.sign(MESSAGE), lambda: kp.verify(MESSAGE, sig),
                         len(kp.pub.digest()), len(sig), min(repeat, 3)))
    except ImportError:
        pass
    return rows


def application_benchmark(size_kb=256, repeat=10):
    """Run the sample app's send and receive, before (legacy) and after (migrated)."""
    data = bytes(size_kb * 1024)
    rows = []
    for label, package in (("Before (RSA + ECC)", "sample_app.legacy"), ("After (ML-KEM + ML-DSA)", "sample_app.migrated")):
        keystore = importlib.import_module(package + ".keystore")
        transfer = importlib.import_module(package + ".transfer")
        alice, bob = keystore.generate_identity(), keystore.generate_identity()
        pkg = transfer.send_file(alice, bob.public(), "file.bin", data)
        pub = bob.public()
        rows.append({
            "Version": label,
            "Identity keygen (ms)": _ms(keystore.generate_identity, max(3, repeat // 2)),
            "Send (ms)": _ms(lambda: transfer.send_file(alice, pub, "file.bin", data), repeat),
            "Receive (ms)": _ms(lambda: transfer.receive_file(bob, alice.public(), pkg), repeat),
            "Crypto overhead (bytes)": transfer.overhead_bytes(pkg),
            "Public keys (bytes)": sum(len(keystore.public_key_bytes(k)) for k in
                                       (pub.encryption_key, pub.signing_key, pub.exchange_key)),
        })
    return rows
