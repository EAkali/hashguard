"""Argparse-based command line interface for HashGuard."""

from __future__ import annotations

import argparse
import sys

from . import core

EXIT_OK = 0
EXIT_MISMATCH = 1
EXIT_ERROR = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hashguard",
        description="Dosya butunlugu dogrulama araci: hash hesapla, karsilastir, manifest olustur/dogrula.",
    )
    parser.add_argument("file", nargs="?", help="Hash'i hesaplanacak dosya")
    parser.add_argument(
        "-a",
        "--algorithm",
        default="sha256",
        help="Kullanilacak hash algoritmasi (md5, sha1, sha256, sha512). Varsayilan: sha256",
    )
    parser.add_argument("--check", metavar="BEKLENEN_HASH", help="Hesaplanan hash ile karsilastirilacak beklenen hash")
    parser.add_argument("--compare", metavar="DOSYA2", help="Karsilastirilacak ikinci dosya")
    parser.add_argument("--generate-manifest", metavar="KLASOR", help="Manifest olusturulacak klasor")
    parser.add_argument("-o", "--output", default="checksums.txt", help="Manifest cikti dosyasi (varsayilan: checksums.txt)")
    parser.add_argument("--verify-manifest", metavar="MANIFEST", help="Dogrulanacak manifest dosyasi")
    return parser


def _ensure_utf8_output() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def run(argv: list[str] | None = None) -> int:
    _ensure_utf8_output()
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        algorithm = core.validate_algorithm(args.algorithm)
    except core.UnsupportedAlgorithmError as exc:
        print(f"Hata: {exc}", file=sys.stderr)
        return EXIT_ERROR

    if args.verify_manifest:
        return _run_verify_manifest(args.verify_manifest)

    if args.generate_manifest:
        return _run_generate_manifest(args.generate_manifest, args.output, algorithm)

    if not args.file:
        parser.print_help(sys.stderr)
        return EXIT_ERROR

    try:
        file_hash = core.compute_file_hash(args.file, algorithm)
    except FileNotFoundError as exc:
        print(f"Hata: {exc}", file=sys.stderr)
        return EXIT_ERROR

    if args.compare:
        return _run_compare(args.file, args.compare, algorithm, file_hash)

    if args.check:
        return _run_check(file_hash, args.check)

    print(f"{algorithm}  {file_hash}  {args.file}")
    return EXIT_OK


def _run_check(file_hash: str, expected_hash: str) -> int:
    print(f"Hesaplanan: {file_hash}")
    if core.hashes_match(file_hash, expected_hash):
        print("✅ Esleşiyor")
        return EXIT_OK
    print("❌ Esleşmiyor")
    return EXIT_MISMATCH


def _run_compare(file_a: str, file_b: str, algorithm: str, hash_a: str) -> int:
    try:
        hash_b = core.compute_file_hash(file_b, algorithm)
    except FileNotFoundError as exc:
        print(f"Hata: {exc}", file=sys.stderr)
        return EXIT_ERROR

    print(f"{file_a}: {hash_a}")
    print(f"{file_b}: {hash_b}")
    if core.hashes_match(hash_a, hash_b):
        print("✅ Dosyalar ayni")
        return EXIT_OK
    print("❌ Dosyalar farkli")
    return EXIT_MISMATCH


def _run_generate_manifest(directory: str, output: str, algorithm: str) -> int:
    try:
        entries = core.generate_manifest(directory, algorithm)
    except NotADirectoryError as exc:
        print(f"Hata: {exc}", file=sys.stderr)
        return EXIT_ERROR

    core.write_manifest(entries, output)
    print(f"Manifest olusturuldu: {output} ({len(entries)} dosya)")
    return EXIT_OK


def _run_verify_manifest(manifest_path: str) -> int:
    try:
        results = core.verify_manifest(manifest_path)
    except FileNotFoundError as exc:
        print(f"Hata: {exc}", file=sys.stderr)
        return EXIT_ERROR

    ok_count = 0
    problem_count = 0
    for result in results:
        print(f"{result.status:12s} {result.relative_path}")
        if result.status == "TAMAM":
            ok_count += 1
        else:
            problem_count += 1

    print()
    print(f"Ozet: {ok_count} tamam, {problem_count} sorunlu (toplam {len(results)})")

    return EXIT_OK if problem_count == 0 else EXIT_MISMATCH


def main() -> None:
    sys.exit(run())


if __name__ == "__main__":
    main()
