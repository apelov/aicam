"""Strict JSON reading and safe, atomic file writing."""

import json
import os
import tempfile
from pathlib import Path


class AicamError(Exception):
    """A user-facing error (bad input, refused operation). Printed without a traceback."""


def _reject_duplicates(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise AicamError(f"duplicate JSON object key {key!r}")
        obj[key] = value
    return obj


def _reject_constant(name):
    raise AicamError(f"non-standard JSON number {name!r}")


def loads(text: str, source: str = "<input>"):
    """Parse JSON, rejecting duplicate object keys and NaN/Infinity."""
    try:
        return json.loads(text, object_pairs_hook=_reject_duplicates, parse_constant=_reject_constant)
    except json.JSONDecodeError as exc:
        raise AicamError(f"{source}: invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}") from None
    except AicamError as exc:
        raise AicamError(f"{source}: {exc}") from None
    except ValueError as exc:  # e.g. integer literal longer than Python's digit limit
        raise AicamError(f"{source}: {exc}") from None
    except RecursionError:
        raise AicamError(f"{source}: JSON nested too deeply") from None


def load(path: Path):
    try:
        data = Path(path).read_bytes()
    except FileNotFoundError:
        raise AicamError(f"{path}: file not found") from None
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise AicamError(f"{path}: not valid UTF-8") from None
    return loads(text, str(path))


def dumps(obj) -> str:
    """Deterministic serialization: insertion order, 2-space indent, UTF-8, trailing newline."""
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def write_atomic(path: Path, text: str, overwrite: bool) -> None:
    """Write via a temporary file in the same directory, then move into place.

    With overwrite=False the final step is a hard link, which fails if the target
    already exists, so an existing file is never replaced and a crash never leaves
    a partially written target.
    """
    path = Path(path)
    if not overwrite and path.exists():
        raise AicamError(f"{path}: already exists; refusing to overwrite (use --force where supported)")
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        if overwrite:
            os.replace(tmp, path)
        else:
            try:
                os.link(tmp, path)
            except FileExistsError:
                raise AicamError(f"{path}: already exists; refusing to overwrite") from None
            os.unlink(tmp)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
