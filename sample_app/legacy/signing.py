"""Digital signatures (LEGACY): ECDSA on P-256 with SHA-256."""

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec

from .keystore import Identity, PublicIdentity


def sign(identity: Identity, message: bytes) -> bytes:
    return identity.signing_key.sign(message, ec.ECDSA(hashes.SHA256()))


def verify(sender: PublicIdentity, message: bytes, signature: bytes) -> bool:
    try:
        sender.signing_key.verify(signature, message, ec.ECDSA(hashes.SHA256()))
        return True
    except InvalidSignature:
        return False
