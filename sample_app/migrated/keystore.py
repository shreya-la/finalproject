"""Key store (MIGRATED): long-term identity keys using ML-KEM-768 and ML-DSA-65."""

from dataclasses import dataclass

from cryptography.hazmat.primitives.asymmetric import mldsa, mlkem


@dataclass
class Identity:
    """A user's private keys."""

    encryption_key: mlkem.MLKEM768PrivateKey  # receives wrapped file keys
    signing_key: mldsa.MLDSA65PrivateKey      # signs outgoing packages
    exchange_key: mlkem.MLKEM768PrivateKey    # static key for session key agreement

    def public(self):
        return PublicIdentity(
            self.encryption_key.public_key(),
            self.signing_key.public_key(),
            self.exchange_key.public_key(),
        )


@dataclass
class PublicIdentity:
    """The public half, shared with other users."""

    encryption_key: mlkem.MLKEM768PublicKey
    signing_key: mldsa.MLDSA65PublicKey
    exchange_key: mlkem.MLKEM768PublicKey


def generate_identity():
    return Identity(
        encryption_key=mlkem.MLKEM768PrivateKey.generate(),
        signing_key=mldsa.MLDSA65PrivateKey.generate(),
        exchange_key=mlkem.MLKEM768PrivateKey.generate(),
    )


def public_key_bytes(key):
    """Serialise a public key (used to measure key sizes and to fingerprint keys)."""
    return key.public_bytes_raw()
