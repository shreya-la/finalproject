"""File encryption (LEGACY): AES-128-GCM for the file, RSA-OAEP to wrap the file key."""

import os

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .integrity import checksum
from .keystore import Identity, PublicIdentity

_OAEP = padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA1()), algorithm=hashes.SHA1(), label=None)


def seal(recipient: PublicIdentity, data: bytes) -> dict:
    """Encrypt data so that only the recipient can read it."""
    file_key = AESGCM.generate_key(bit_length=128)
    nonce = os.urandom(12)
    return {
        "wrapped_key": recipient.encryption_key.encrypt(file_key, _OAEP),
        "nonce": nonce,
        "ciphertext": AESGCM(file_key).encrypt(nonce, data, None),
        "checksum": checksum(data),
    }


def open_(identity: Identity, envelope: dict) -> bytes:
    file_key = identity.encryption_key.decrypt(envelope["wrapped_key"], _OAEP)
    data = AESGCM(file_key).decrypt(envelope["nonce"], envelope["ciphertext"], None)
    if checksum(data) != envelope["checksum"]:
        raise ValueError("checksum mismatch")
    return data
