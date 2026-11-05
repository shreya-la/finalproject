"""Plain data records passed between the modules."""

from dataclasses import dataclass, field, asdict

from . import knowledge


@dataclass
class Finding:
    """One place where a cryptographic algorithm is used."""

    file: str            # path relative to the scanned folder
    line: int            # line number (0 for whole-file findings)
    algorithm: str       # e.g. "RSA", "ECDH", "MD5"
    usage: str           # key_exchange / encryption / signature / hash / ...
    key_size: int | None = None
    detail: str = ""     # the code or text that triggered the finding
    source: str = "code"  # code / certificate / dependency

    @property
    def family(self):
        return knowledge.info(self.algorithm)[0]

    @property
    def threat(self):
        return knowledge.threat(self.algorithm)

    @property
    def vulnerable(self):
        return knowledge.is_vulnerable(self.algorithm)

    def to_dict(self):
        d = asdict(self)
        d.update(family=self.family, threat=self.threat, vulnerable=self.vulnerable)
        return d


@dataclass
class Component:
    """A Python module that uses cryptography: the unit that gets migrated."""

    name: str                      # module file, e.g. "envelope.py"
    findings: list = field(default_factory=list)
    depends_on: list = field(default_factory=list)   # other component names
    sensitivity: int = 2           # 1 low, 2 medium, 3 high: how secret is the data
    exposure: int = 2              # 1 internal, 2 partner-facing, 3 internet-facing
    risk: float = 0.0              # 0..100, filled in by risk.py
    effort: float = 0.0            # person-days, filled in by risk.py

    @property
    def vulnerable_findings(self):
        return [f for f in self.findings if f.vulnerable]


@dataclass
class Recommendation:
    """What to replace one finding with, and why."""

    finding: Finding
    replacement: str
    standard: str
    reason: str


@dataclass
class ScanResult:
    root: str
    findings: list = field(default_factory=list)
    files_scanned: int = 0
    skipped: list = field(default_factory=list)   # (file, reason)
    imports: dict = field(default_factory=dict)   # module file -> set of module files it imports
