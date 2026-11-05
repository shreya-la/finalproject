"""Digital signatures (MIGRATED): ML-DSA-65."""

from cryptography.exceptions import InvalidSignature

from .keystore import Identity, PublicIdentity


def sign(identity: Identity, message: bytes) -> bytes:
    return identity.signing_key.sign(message)


def verify(sender: PublicIdentity, message: bytes, signature: bytes) -> bool:
    try:
        sender.signing_key.verify(signature, message)
        return True
    except InvalidSignature:
        return False
