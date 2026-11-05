"""Knowledge base: what each cryptographic algorithm is and how a quantum computer affects it.

Every other module looks algorithms up here, so this file is the single place
where "is X quantum-safe?" is answered.
"""

# Quantum threat categories
SHOR = "shor"            # broken outright by Shor's algorithm (public-key crypto)
GROVER = "grover"        # security level halved by Grover's algorithm (symmetric crypto)
CLASSICAL = "classical"  # already weak against ordinary computers
SAFE = "safe"            # no known practical quantum or classical attack

# algorithm -> (family, threat, vulnerability 0..1, explanation)
ALGORITHMS = {
    # --- public-key algorithms broken by Shor's algorithm ---
    "RSA": ("RSA", SHOR, 1.0, "Integer factorisation is solved efficiently by Shor's algorithm."),
    "RSA-OAEP": ("RSA", SHOR, 1.0, "RSA encryption; broken by Shor's algorithm."),
    "RSA-PKCS1v15": ("RSA", SHOR, 1.0, "RSA with legacy padding; broken by Shor's algorithm."),
    "RSA-PSS": ("RSA", SHOR, 1.0, "RSA signature; broken by Shor's algorithm."),
    "ECC": ("ECC", SHOR, 1.0, "Elliptic-curve discrete log is solved by Shor's algorithm."),
    "ECDH": ("ECC", SHOR, 1.0, "Elliptic-curve key exchange; broken by Shor's algorithm."),
    "ECDSA": ("ECC", SHOR, 1.0, "Elliptic-curve signature; broken by Shor's algorithm."),
    "X25519": ("ECC", SHOR, 1.0, "Curve25519 key exchange; broken by Shor's algorithm."),
    "X448": ("ECC", SHOR, 1.0, "Curve448 key exchange; broken by Shor's algorithm."),
    "Ed25519": ("ECC", SHOR, 1.0, "Edwards-curve signature; broken by Shor's algorithm."),
    "Ed448": ("ECC", SHOR, 1.0, "Edwards-curve signature; broken by Shor's algorithm."),
    "DH": ("DH", SHOR, 1.0, "Finite-field discrete log is solved by Shor's algorithm."),
    "DSA": ("DSA", SHOR, 1.0, "Finite-field signature; broken by Shor's algorithm."),
    # --- weak even without a quantum computer ---
    "MD5": ("Hash", CLASSICAL, 0.7, "Collisions are practical today; must not be used."),
    "SHA-1": ("Hash", CLASSICAL, 0.6, "Collisions demonstrated (SHAttered); deprecated."),
    "DES": ("Symmetric", CLASSICAL, 0.8, "56-bit key; brute-forced classically."),
    "3DES": ("Symmetric", CLASSICAL, 0.6, "Deprecated by NIST; small block size."),
    "RC4": ("Symmetric", CLASSICAL, 0.8, "Keystream biases; prohibited in TLS."),
    "Blowfish": ("Symmetric", CLASSICAL, 0.5, "64-bit block size; birthday attacks."),
    "TLS-legacy": ("Protocol", CLASSICAL, 0.7, "SSLv3/TLS 1.0/1.1 are deprecated."),
    # --- weakened by Grover's algorithm ---
    "AES-128": ("Symmetric", GROVER, 0.3, "Grover reduces 128-bit security to about 64 bits."),
    "AES-192": ("Symmetric", GROVER, 0.1, "Grover reduces 192-bit security to about 96 bits."),
    "AES": ("Symmetric", GROVER, 0.2, "AES with unknown key size; verify that 256-bit keys are used."),
    # --- quantum-safe ---
    "AES-256": ("Symmetric", SAFE, 0.0, "128-bit security even against Grover's algorithm."),
    "SHA-256": ("Hash", SAFE, 0.0, "Considered quantum-safe."),
    "SHA-3": ("Hash", SAFE, 0.0, "Considered quantum-safe."),
    "ML-KEM-768": ("PQC-KEM", SAFE, 0.0, "NIST FIPS 203 lattice-based key encapsulation."),
    "ML-KEM-1024": ("PQC-KEM", SAFE, 0.0, "NIST FIPS 203 lattice-based key encapsulation."),
    "ML-DSA-44": ("PQC-Signature", SAFE, 0.0, "NIST FIPS 204 lattice-based signature."),
    "ML-DSA-65": ("PQC-Signature", SAFE, 0.0, "NIST FIPS 204 lattice-based signature."),
    "ML-DSA-87": ("PQC-Signature", SAFE, 0.0, "NIST FIPS 204 lattice-based signature."),
    "SLH-DSA": ("PQC-Signature", SAFE, 0.0, "NIST FIPS 205 hash-based signature."),
}

# How much the *use* of an algorithm matters. Encryption and key exchange are
# weighted highest because of "harvest now, decrypt later": traffic recorded
# today can be decrypted once a quantum computer exists. A forged signature
# needs the quantum computer to exist at the time of the attack.
USAGE_WEIGHT = {
    "key_exchange": 1.0,
    "encryption": 1.0,
    "keygen": 0.9,
    "signature": 0.8,
    "certificate": 0.8,
    "symmetric": 0.7,
    "hash": 0.6,
    "protocol": 0.6,
    "dependency": 0.0,
}

# Rough engineering effort (person-days) to migrate one use of each kind.
USAGE_EFFORT = {
    "key_exchange": 2.0,
    "encryption": 2.0,
    "keygen": 1.0,
    "signature": 1.5,
    "certificate": 1.0,
    "symmetric": 0.5,
    "hash": 0.5,
    "protocol": 1.0,
    "dependency": 0.0,
}


def info(algorithm):
    """Return (family, threat, vulnerability, explanation) for an algorithm name."""
    return ALGORITHMS.get(algorithm, ("Unknown", SAFE, 0.0, "Not in knowledge base."))


def vulnerability(algorithm):
    return info(algorithm)[2]


def threat(algorithm):
    return info(algorithm)[1]


def is_vulnerable(algorithm):
    return vulnerability(algorithm) > 0.0
