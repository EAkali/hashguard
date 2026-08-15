"""HashGuard: hash hesaplama, karsilastirma ve manifest dogrulama araci."""

from .core import (
    SUPPORTED_ALGORITHMS,
    UnsupportedAlgorithmError,
    ManifestEntry,
    VerifyResult,
    compare_files,
    compute_file_hash,
    generate_manifest,
    hashes_match,
    normalize_hash,
    read_manifest,
    validate_algorithm,
    verify_manifest,
    write_manifest,
)

__all__ = [
    "SUPPORTED_ALGORITHMS",
    "UnsupportedAlgorithmError",
    "ManifestEntry",
    "VerifyResult",
    "compare_files",
    "compute_file_hash",
    "generate_manifest",
    "hashes_match",
    "normalize_hash",
    "read_manifest",
    "validate_algorithm",
    "verify_manifest",
    "write_manifest",
]

__version__ = "1.0.0"
