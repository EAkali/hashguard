import hashlib
import os

import pytest

from hashguard import core


def write_file(path, content: bytes):
    with open(path, "wb") as f:
        f.write(content)


def test_hash_matches_hashlib_reference(tmp_path):
    file_path = tmp_path / "sample.txt"
    write_file(file_path, b"test")

    result = core.compute_file_hash(str(file_path), "sha256")

    assert result == hashlib.sha256(b"test").hexdigest()


@pytest.mark.parametrize("algorithm", ["md5", "sha1", "sha256", "sha512"])
def test_all_supported_algorithms(tmp_path, algorithm):
    file_path = tmp_path / "sample.txt"
    content = b"HashGuard test content"
    write_file(file_path, content)

    result = core.compute_file_hash(str(file_path), algorithm)

    assert result == hashlib.new(algorithm, content).hexdigest()


def test_invalid_algorithm_raises(tmp_path):
    file_path = tmp_path / "sample.txt"
    write_file(file_path, b"data")

    with pytest.raises(core.UnsupportedAlgorithmError):
        core.compute_file_hash(str(file_path), "sha3-not-real")


def test_missing_file_raises(tmp_path):
    missing_path = tmp_path / "does-not-exist.txt"

    with pytest.raises(FileNotFoundError):
        core.compute_file_hash(str(missing_path))


def test_large_file_hashed_correctly_across_chunks(tmp_path):
    file_path = tmp_path / "large.bin"
    content = os.urandom(core.CHUNK_SIZE * 5 + 1234)
    write_file(file_path, content)

    result = core.compute_file_hash(str(file_path), "sha256")

    assert result == hashlib.sha256(content).hexdigest()


def test_hashes_match_ignores_case_and_whitespace():
    assert core.hashes_match("ABC123", "  abc123  ")
    assert not core.hashes_match("abc123", "abc124")


def test_compare_files_identical_content(tmp_path):
    file_a = tmp_path / "a.txt"
    file_b = tmp_path / "b.txt"
    write_file(file_a, b"same content")
    write_file(file_b, b"same content")

    assert core.compare_files(str(file_a), str(file_b)) is True


def test_compare_files_different_content(tmp_path):
    file_a = tmp_path / "a.txt"
    file_b = tmp_path / "b.txt"
    write_file(file_a, b"content one")
    write_file(file_b, b"content two")

    assert core.compare_files(str(file_a), str(file_b)) is False


def test_generate_manifest_includes_all_files_recursively(tmp_path):
    (tmp_path / "sub").mkdir()
    write_file(tmp_path / "root.txt", b"root")
    write_file(tmp_path / "sub" / "nested.txt", b"nested")

    entries = core.generate_manifest(str(tmp_path), "sha256")
    relative_paths = {entry.relative_path for entry in entries}

    assert relative_paths == {"root.txt", "sub/nested.txt"}
    for entry in entries:
        full_path = tmp_path / entry.relative_path
        assert entry.expected_hash == hashlib.sha256(full_path.read_bytes()).hexdigest()


def test_verify_manifest_reports_ok_corrupted_and_missing(tmp_path):
    write_file(tmp_path / "unchanged.txt", b"original")
    write_file(tmp_path / "changed.txt", b"original")
    write_file(tmp_path / "deleted.txt", b"original")

    entries = core.generate_manifest(str(tmp_path), "sha256")
    manifest_path = tmp_path / "checksums.txt"
    core.write_manifest(entries, str(manifest_path))

    write_file(tmp_path / "changed.txt", b"tampered")
    os.remove(tmp_path / "deleted.txt")

    results = {r.relative_path: r.status for r in core.verify_manifest(str(manifest_path))}

    assert results["unchanged.txt"] == "TAMAM"
    assert results["changed.txt"] == "BOZUK"
    assert results["deleted.txt"] == "BULUNAMADI"
