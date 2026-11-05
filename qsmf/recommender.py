"""Recommender: a rule engine that picks the PQC replacement for each finding.

The rules follow the NIST post-quantum standards (FIPS 203, 204, 205) and
choose a parameter set from the component's sensitivity and exposure.
"""

from . import knowledge
from .models import Recommendation

KEM_USAGES = ("key_exchange", "encryption")


def _kem(component):
    if component.sensitivity >= 3:
        choice, why = "ML-KEM-1024", "high-sensitivity data, so the strongest parameter set (security category 5)"
    else:
        choice, why = "ML-KEM-768", "the general-purpose parameter set recommended by NIST (security category 3)"
    if component.exposure >= 3:
        why += "; on this internet-facing channel it can be combined with X25519 in hybrid mode during the transition"
    return choice, "FIPS 203", why


def _signature(component):
    if component.sensitivity >= 3:
        return "ML-DSA-87", "FIPS 204", "high-sensitivity component, so the strongest parameter set (category 5)"
    return "ML-DSA-65", "FIPS 204", "the general-purpose signature parameter set (security category 3)"


def recommend_finding(finding, component):
    """Return a Recommendation for one finding, or None if it is already safe."""
    if not finding.vulnerable:
        return None
    family, threat, _, note = knowledge.info(finding.algorithm)

    if threat == knowledge.SHOR:
        if finding.usage in KEM_USAGES:
            replacement, standard, why = _kem(component)
        elif finding.usage == "signature":
            replacement, standard, why = _signature(component)
        elif finding.usage == "certificate":
            replacement, standard = "ML-DSA-65 certificate (SLH-DSA for long-lived root CAs)", "FIPS 204 / FIPS 205"
            why = "re-issue the certificate with a post-quantum signature key"
        else:  # key generation: depends on what the key is later used for
            kem, _, _ = _kem(component)
            sig, _, _ = _signature(component)
            replacement = f"{kem} (encryption keys) / {sig} (signing keys)"
            standard, why = "FIPS 203 / FIPS 204", "generate PQC key pairs in place of the classical ones"
        return Recommendation(finding, replacement, standard, f"{note} Chosen because: {why}.")

    if family == "Hash":
        return Recommendation(finding, "SHA-256 or SHA3-256", "FIPS 180-4 / FIPS 202",
                              f"{note} SHA-2 and SHA-3 with 256-bit output remain secure against Grover's algorithm.")
    if family == "Symmetric":
        return Recommendation(finding, "AES-256-GCM", "FIPS 197 / SP 800-38D",
                              f"{note} A 256-bit key keeps 128-bit security against Grover's algorithm.")
    if family == "Protocol":
        return Recommendation(finding, "TLS 1.3 with hybrid X25519MLKEM768 key exchange", "RFC 8446",
                              f"{note} TLS 1.3 supports post-quantum hybrid key exchange groups.")
    return Recommendation(finding, "Review manually", "-", note)


def recommend(components):
    """Recommendations for every vulnerable finding in every component."""
    out = []
    for c in components:
        for f in c.findings:
            r = recommend_finding(f, c)
            if r:
                out.append(r)
    return out


def recommend_loose(findings):
    """Recommendations for findings outside Python modules (certificates, key files)."""
    from .models import Component

    neutral = Component(name="-")
    return [r for r in (recommend_finding(f, neutral) for f in findings) if r]
