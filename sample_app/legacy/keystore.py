"""Key store (LEGACY): long-term identity keys using RSA and elliptic curves."""

from dataclasses import dataclass

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa


@dataclass
class Identity:
    """A user's private keys."""

    encryption_key: rsa.RSAPrivateKey        # receives wrapped file keys
    signing_key: ec.EllipticCurvePrivateKey  # signs outgoing packages
    exchange_key: ec.EllipticCurvePrivateKey  # static key for session key agreement

    def public(self):
        return PublicIdentity(
            self.encryption_key.public_key(),
            self.signing_key.public_key(),
            self.exchange_key.public_key(),
        )


@dataclass
class PublicIdentity:
    """The public half, shared with other users."""

    encryption_key: rsa.RSAPublicKey
    signing_key: ec.EllipticCurvePublicKey
    exchange_key: ec.EllipticCurvePublicKey


def generate_identity():
    return Identity(
        encryption_key=rsa.generate_private_key(public_exponent=65537, key_size=2048),
        signing_key=ec.generate_private_key(ec.SECP256R1()),
        exchange_key=ec.generate_private_key(ec.SECP256R1()),
    )


def public_key_bytes(key):
    """Serialise a public key (used to measure key sizes and to fingerprint keys)."""
    return key.public_bytes(serialization.Encoding.DER, serialization.PublicFormat.SubjectPublicKeyInfo)
