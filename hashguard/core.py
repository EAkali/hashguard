"""Core hashing, comparison, and manifest logic for HashGuard."""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass

CHUNK_SIZE = 64 * 1024  # 64KB

SUPPORTED_ALGORITHMS = ("md5", "sha1", "sha256", "sha512")


class UnsupportedAlgorithmError(ValueError):
    pass


def validate_algorithm(algorithm: str) -> str:
    algorithm = algorithm.lower()
    if algorithm not in SUPPORTED_ALGORITHMS:
        raise UnsupportedAlgorithmError(
            f"Desteklenmeyen algoritma: '{algorithm}'. "
            f"Desteklenenler: {', '.join(SUPPORTED_ALGORITHMS)}"
        )
    return algorithm


def compute_file_hash(file_path: str, algorithm: str = "sha256") -> str:
    algorithm = validate_algorithm(algorithm)

    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"Dosya bulunamadi: {file_path}")

    hasher = hashlib.new(algorithm)
    with open(file_path, "rb") as f:
        while True:
            chunk = f.read(CHUNK_SIZE)
            if not chunk:
                break
            hasher.update(chunk)
    return hasher.hexdigest()


def normalize_hash(value: str) -> str:
    return value.strip().lower()


def hashes_match(hash_a: str, hash_b: str) -> bool:
    return normalize_hash(hash_a) == normalize_hash(hash_b)


def compare_files(file_a: str, file_b: str, algorithm: str = "sha256") -> bool:
    hash_a = compute_file_hash(file_a, algorithm)
    hash_b = compute_file_hash(file_b, algorithm)
    return hashes_match(hash_a, hash_b)


@dataclass
class ManifestEntry:
    algorithm: str
    relative_path: str
    expected_hash: str


def generate_manifest(directory: str, algorithm: str = "sha256") -> list[ManifestEntry]:
    algorithm = validate_algorithm(algorithm)

    if not os.path.isdir(directory):
        raise NotADirectoryError(f"Klasor bulunamadi: {directory}")

    entries: list[ManifestEntry] = []
    for root, _dirs, files in os.walk(directory):
        for name in sorted(files):
            full_path = os.path.join(root, name)
            relative_path = os.path.relpath(full_path, directory).replace(os.sep, "/")
            file_hash = compute_file_hash(full_path, algorithm)
            entries.append(ManifestEntry(algorithm, relative_path, file_hash))

    entries.sort(key=lambda e: e.relative_path)
    return entries


def write_manifest(entries: list[ManifestEntry], output_path: str) -> None:
    with open(output_path, "w", encoding="utf-8") as f:
        for entry in entries:
            f.write(f"{entry.algorithm}  {entry.relative_path}  {entry.expected_hash}\n")


def read_manifest(manifest_path: str) -> list[ManifestEntry]:
    if not os.path.isfile(manifest_path):
        raise FileNotFoundError(f"Manifest dosyasi bulunamadi: {manifest_path}")

    entries: list[ManifestEntry] = []
    with open(manifest_path, "r", encoding="utf-8") as f:
        for line_number, raw_line in enumerate(f, start=1):
            line = raw_line.strip()
            if not line:
                continue
            parts = line.split(None, 2)
            if len(parts) != 3:
                raise ValueError(
                    f"Manifest satiri gecersiz (satir {line_number}): '{raw_line.rstrip()}'"
                )
            algorithm, relative_path, expected_hash = parts
            entries.append(ManifestEntry(algorithm, relative_path, expected_hash))
    return entries


@dataclass
class VerifyResult:
    relative_path: str
    status: str  # "TAMAM" | "BOZUK" | "BULUNAMADI"
    detail: str = ""


def verify_manifest(manifest_path: str, base_dir: str | None = None) -> list[VerifyResult]:
    entries = read_manifest(manifest_path)
    if base_dir is None:
        base_dir = os.path.dirname(os.path.abspath(manifest_path))

    results: list[VerifyResult] = []
    for entry in entries:
        full_path = os.path.join(base_dir, entry.relative_path)
        if not os.path.isfile(full_path):
            results.append(VerifyResult(entry.relative_path, "BULUNAMADI"))
            continue

        try:
            actual_hash = compute_file_hash(full_path, entry.algorithm)
        except UnsupportedAlgorithmError as exc:
            results.append(VerifyResult(entry.relative_path, "BOZUK", str(exc)))
            continue

        if hashes_match(actual_hash, entry.expected_hash):
            results.append(VerifyResult(entry.relative_path, "TAMAM"))
        else:
            results.append(VerifyResult(entry.relative_path, "BOZUK"))

    return results
