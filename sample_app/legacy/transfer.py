"""Secure file transfer: the application logic. It contains no cryptography itself;
it calls the key-exchange, envelope, signing and integrity modules."""

import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from . import envelope, integrity, key_exchange, signing
from .keystore import Identity, PublicIdentity, public_key_bytes


def send_file(sender: Identity, recipient: PublicIdentity, filename: str, data: bytes) -> dict:
    """Build a package: encrypted file, encrypted metadata, and a signature over both."""
    session_key, handshake = key_exchange.initiate(recipient)
    sealed = envelope.seal(recipient, data)
    nonce = os.urandom(12)
    metadata = AESGCM(session_key).encrypt(nonce, filename.encode(), None)
    signed_part = sealed["ciphertext"] + metadata
    return {
        "handshake": handshake,
        "envelope": sealed,
        "metadata_nonce": nonce,
        "metadata": metadata,
        "signature": signing.sign(sender, signed_part),
        "sender": integrity.fingerprint(public_key_bytes(sender.signing_key.public_key())),
    }


def receive_file(recipient: Identity, sender: PublicIdentity, package: dict):
    """Verify and decrypt a package. Returns (filename, data)."""
    signed_part = package["envelope"]["ciphertext"] + package["metadata"]
    if not signing.verify(sender, signed_part, package["signature"]):
        raise ValueError("signature check failed")
    session_key = key_exchange.respond(recipient, package["handshake"])
    filename = AESGCM(session_key).decrypt(package["metadata_nonce"], package["metadata"], None).decode()
    return filename, envelope.open_(recipient, package["envelope"])


def overhead_bytes(package: dict) -> int:
    """Bytes added by the cryptography (everything except the encrypted file itself)."""
    env = package["envelope"]
    return (len(package["handshake"]) + len(env["wrapped_key"]) + len(env["nonce"]) + 16
            + len(package["signature"]) + len(package["metadata_nonce"]))
