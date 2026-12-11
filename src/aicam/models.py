"""Fixed vocabulary of the AICAM v0.1.0 specification (SPECIFICATION.md §3–§5)."""

SPEC_VERSION = "0.1.0"
SUPPORTED_SPEC_VERSIONS = ("0.1.0",)

FULL_BP = 10_000  # basis points: 10,000 = 100 %
UNKNOWN_ID = "unknown"  # reserved allocation key for unassignable credit
AI_UNSPECIFIED_ID = "ai-unspecified"  # conventional ID for known-AI, unidentified system
HUMAN_TEAM_ID = "human-team"

# Baseline activities in canonical order (identifier, display label).
ACTIVITIES = (
    ("conceptualization", "Conceptualization"),
    ("methodology", "Methodology"),
    ("implementation", "Implementation"),
    ("experimentation", "Experimentation"),
    ("analysis", "Analysis & interpretation"),
    ("criticism", "Scientific criticism"),
    ("writing", "Manuscript writing"),
    ("visualization", "Visualization"),
)
ACTIVITY_IDS = tuple(a for a, _ in ACTIVITIES)
ACTIVITY_LABELS = dict(ACTIVITIES)

STATUSES = ("applicable", "not_applicable", "not_assessed")
MODES = ("estimate", "units")
ESTIMATE_METHODS = ("judgment", "measured")
UNIT_METHODS = ("equal", "importance", "measured")
IMPORTANCE_WEIGHTS = (1, 2, 5)
UNIT_STATUSES = ("pending", "accepted", "excluded")
ROLES = ("originated", "extended", "implemented", "executed", "reviewed", "drafted")

LEVELS = ("AICAM-1", "AICAM-2", "AICAM-3")
CLAIMABLE_LEVELS = ("AICAM-1", "AICAM-2")
LEVEL_LABELS = {"AICAM-1": "estimated", "AICAM-2": "documented", "AICAM-3": "audit-ready (declared)"}

ROUNDING_INCREMENTS = (5, 1)
DEFAULT_ROUNDING_PP = 5

ROUTINE_EXCLUSION = "Routine proofreading, formatting and other mechanical assistance excluded."
ACCOUNTABILITY = "Human authors retain scientific responsibility for this work."
CREDIT_NOT_AUTHORSHIP = "contribution credit, not authorship"
MARKER_LEGEND = "* positive share below reporting resolution; displayed as zero after rounding."
