"""Create the sample certificates: RSA-2048 for the legacy app, ML-DSA-65 for the migrated app.

Run once from the project folder:  python tools/make_certs.py
"""

import datetime
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import mldsa, rsa
from cryptography.x509.oid import NameOID

ROOT = Path(__file__).resolve().parent.parent / "sample_app"


def make(key, algorithm, path):
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "securefile.example")])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name).issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now).not_valid_after(now + datetime.timedelta(days=3650))
        .sign(key, algorithm)
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    print("wrote", path)


if __name__ == "__main__":
    make(rsa.generate_private_key(public_exponent=65537, key_size=2048), hashes.SHA256(),
         ROOT / "legacy" / "certs" / "server.pem")
    make(mldsa.MLDSA65PrivateKey.generate(), None, ROOT / "migrated" / "certs" / "server.pem")
