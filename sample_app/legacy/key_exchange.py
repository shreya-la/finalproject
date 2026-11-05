"""Session key agreement (LEGACY): ephemeral-static ECDH on P-256, then HKDF."""

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from .keystore import Identity, PublicIdentity

SESSION_KEY_BYTES = 16


def _derive(shared_secret: bytes) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=SESSION_KEY_BYTES, salt=None, info=b"session").derive(shared_secret)


def initiate(recipient: PublicIdentity):
    """Sender side: returns (session_key, message_to_send)."""
    ephemeral = ec.generate_private_key(ec.SECP256R1())
    shared = ephemeral.exchange(ec.ECDH(), recipient.exchange_key)
    message = ephemeral.public_key().public_bytes(
        serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint
    )
    return _derive(shared), message


def respond(identity: Identity, message: bytes) -> bytes:
    """Recipient side: rebuilds the same session key from the sender's message."""
    peer = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), message)
    shared = identity.exchange_key.exchange(ec.ECDH(), peer)
    return _derive(shared)
