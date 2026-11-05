"""Demo: Alice sends a file to Bob.  Run:  python -m sample_app.legacy.main"""

from . import transfer
from .keystore import generate_identity


def main():
    alice, bob = generate_identity(), generate_identity()
    data = b"Quarterly financial report - confidential\n" * 100
    package = transfer.send_file(alice, bob.public(), "report.txt", data)
    filename, received = transfer.receive_file(bob, alice.public(), package)
    assert received == data
    print(f"[{__package__}] delivered {filename}: {len(received)} bytes, "
          f"crypto overhead {transfer.overhead_bytes(package)} bytes")


if __name__ == "__main__":
    main()
