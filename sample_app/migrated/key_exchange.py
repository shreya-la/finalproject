"""Session key agreement (MIGRATED): ML-KEM-768 key encapsulation, then HKDF."""

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from .keystore import Identity, PublicIdentity

SESSION_KEY_BYTES = 32


def _derive(shared_secret: bytes) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=SESSION_KEY_BYTES, salt=None, info=b"session").derive(shared_secret)


def initiate(recipient: PublicIdentity):
    """Sender side: returns (session_key, message_to_send)."""
    shared, ciphertext = recipient.exchange_key.encapsulate()
    return _derive(shared), ciphertext


def respond(identity: Identity, message: bytes) -> bytes:
    """Recipient side: rebuilds the same session key from the sender's message."""
    shared = identity.exchange_key.decapsulate(message)
    return _derive(shared)
