"""Integrity helpers (MIGRATED): checksums and key fingerprints using SHA-256 and SHA3-256."""

import hashlib


def checksum(data: bytes) -> str:
    """Checksum stored next to each file to detect corruption."""
    return hashlib.sha256(data).hexdigest()


def fingerprint(public_key_bytes: bytes) -> str:
    """Short identifier for a public key."""
    return hashlib.sha3_256(public_key_bytes).hexdigest()
