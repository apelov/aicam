"""Manifest revision hashing with RFC 8785 JSON Canonicalization Scheme (JCS)."""

import hashlib
import json

from aicam.jsonio import AicamError

# Members excluded from the approval hash (SPECIFICATION.md §7.2).
HASH_EXCLUDED_MEMBERS = ("approval", "publication_state")

_MAX_SAFE_INTEGER = 2**53 - 1


def canonicalize(value) -> str:
    """Serialize per RFC 8785.

    AICAM manifests contain only integers, so non-integer numbers are rejected rather
    than serialized with the ECMAScript number algorithm.
    """
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, int):
        if abs(value) > _MAX_SAFE_INTEGER:
            raise AicamError("integer outside the IEEE 754 safe range cannot be canonicalized")
        return str(value)
    if isinstance(value, float):
        raise AicamError("non-integer numbers are not allowed in AICAM records")
    if isinstance(value, str):
        _check_string(value)
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, list):
        return "[" + ",".join(canonicalize(v) for v in value) + "]"
    if isinstance(value, dict):
        for key in value:
            _check_string(key)
        keys = sorted(value, key=lambda k: k.encode("utf-16-be"))  # UTF-16 code-unit order
        return "{" + ",".join(json.dumps(k, ensure_ascii=False) + ":" + canonicalize(value[k]) for k in keys) + "}"
    raise AicamError(f"unsupported JSON value of type {type(value).__name__}")


def _check_string(s: str) -> None:
    try:
        s.encode("utf-8")
    except UnicodeEncodeError:
        raise AicamError("string contains an unpaired surrogate") from None


def sha256_of(value) -> str:
    return hashlib.sha256(canonicalize(value).encode("utf-8")).hexdigest()


def manifest_sha256(manifest: dict) -> str:
    """Hash of the manifest revision that a human approval refers to."""
    return sha256_of({k: v for k, v in manifest.items() if k not in HASH_EXCLUDED_MEMBERS})
