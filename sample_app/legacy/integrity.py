"""Integrity helpers (LEGACY): checksums and key fingerprints using MD5 and SHA-1."""

import hashlib


def checksum(data: bytes) -> str:
    """Checksum stored next to each file to detect corruption."""
    return hashlib.md5(data).hexdigest()


def fingerprint(public_key_bytes: bytes) -> str:
    """Short identifier for a public key."""
    return hashlib.sha1(public_key_bytes).hexdigest()
