"""File encryption (MIGRATED): AES-256-GCM for the file, ML-KEM-768 to wrap the file key."""

import os

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from .integrity import checksum
from .keystore import Identity, PublicIdentity

KEM_CIPHERTEXT_BYTES = 1088   # ML-KEM-768
_WRAP_NONCE = bytes(12)       # safe: each wrapping key is used for exactly one message


def _wrapping_key(shared_secret: bytes) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=None, info=b"file-key-wrap").derive(shared_secret)


def seal(recipient: PublicIdentity, data: bytes) -> dict:
    """Encrypt data so that only the recipient can read it."""
    file_key = AESGCM.generate_key(bit_length=256)
    shared, kem_ciphertext = recipient.encryption_key.encapsulate()
    wrapped = AESGCM(_wrapping_key(shared)).encrypt(_WRAP_NONCE, file_key, None)
    nonce = os.urandom(12)
    return {
        "wrapped_key": kem_ciphertext + wrapped,
        "nonce": nonce,
        "ciphertext": AESGCM(file_key).encrypt(nonce, data, None),
        "checksum": checksum(data),
    }


def open_(identity: Identity, envelope: dict) -> bytes:
    kem_ciphertext = envelope["wrapped_key"][:KEM_CIPHERTEXT_BYTES]
    wrapped = envelope["wrapped_key"][KEM_CIPHERTEXT_BYTES:]
    shared = identity.encryption_key.decapsulate(kem_ciphertext)
    file_key = AESGCM(_wrapping_key(shared)).decrypt(_WRAP_NONCE, wrapped, None)
    data = AESGCM(file_key).decrypt(envelope["nonce"], envelope["ciphertext"], None)
    if checksum(data) != envelope["checksum"]:
        raise ValueError("checksum mismatch")
    return data
