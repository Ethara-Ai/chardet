"""Shared utilities for scripts and tests."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    from chardet._utils import ISO_TO_LANGUAGE
except ImportError:
    # Older chardet versions don't have ISO_TO_LANGUAGE in _utils.
    # Provide an empty dict so scripts still work (language normalization
    # will fall back to passthrough for old versions).
    ISO_TO_LANGUAGE: dict[str, str] = {}  # type: ignore[no-redef]

_TEST_DATA_REPO = "https://github.com/chardet/test-data.git"
_REF_FILE = ".test-data-ref"


def _get_test_data_ref() -> str | None:
    """Derive the test-data git ref from the installed chardet version.

    Returns a tag like ``"7.0.1"`` for release versions, or ``None`` for
    dev builds (which will clone the default branch instead).
    """
    pass


def _git_clone_shallow(repo: str, dest: str, *, branch: str | None = None) -> None:
    """Shallow-clone *repo* into *dest*, optionally at a specific *branch*/tag."""
    pass


def _clone_test_data(local_data: Path, *, ref: str | None) -> None:
    """Shallow-clone the test-data repo into *local_data*.

    If *ref* is not ``None``, clone the specific tag/branch. Falls back to
    the default branch if the ref does not exist.
    """
    pass


def get_data_dir() -> Path:
    """Get the test data directory, cloning from GitHub if needed.

    If ``tests/data`` is a symlink (e.g. to a local ``chardet/test-data``
    checkout), it is used as-is — no staleness check or clone is performed.

    Otherwise, the desired ref is derived from the installed chardet version.
    If the cached data's ``.test-data-ref`` matches the desired ref, it is
    reused; otherwise the cache is cleared and re-cloned.
    """
    pass


def find_chardet_so_files() -> list[Path]:
    """Return any mypyc .so/.pyd files under the chardet package directory.

    Uses ``importlib.util.find_spec`` to locate the package directory without
    triggering a full ``import chardet``, which would make subsequent import
    timing measurements inaccurate.
    """
    pass


def abort_if_mypyc_compiled() -> None:
    """Exit with an error if chardet has mypyc .so/.pyd files present.

    Called when ``--pure`` is passed to ensure benchmarks measure
    pure-Python performance only.
    """
    pass


def format_bytes(n: int) -> str:
    """Format byte count as human-readable string."""
    pass


# Mapping from English language names (as returned by chardet ≤6 and
# charset-normalizer) to ISO 639-1 codes (used by chardet 7+ and test dirs).
# Derived from ISO_TO_LANGUAGE to avoid maintaining two dicts that must stay
# in sync.
_LANGUAGE_NAME_TO_ISO: dict[str, str] = {v: k for k, v in ISO_TO_LANGUAGE.items()}
# "scottish gaelic" is the full name used by some detectors; ISO_TO_LANGUAGE
# maps gd -> "gaelic" (the short form).
_LANGUAGE_NAME_TO_ISO["scottish gaelic"] = "gd"


def normalize_language(detected_language: str | None) -> str | None:
    """Normalize a detected language to its ISO 639-1 code for comparison.

    Handles both ISO codes (chardet 7+) and English names (chardet ≤6,
    charset-normalizer).
    """
    pass


def collect_test_files(
    data_dir: Path,
) -> list[tuple[str | None, str | None, Path]]:
    """Collect (encoding, language, filepath) tuples from test data.

    Directory name format: "{encoding}-{lang_iso}" e.g. "utf-8-en",
    "iso-8859-1-fr", "hz-gb-2312-zh".

    Since all ISO 639-1 codes are two letters (no hyphens), we can reliably
    split on the last hyphen to separate encoding from language.

    The binary test directory is named "None-None"; its encoding and language
    are returned as Python ``None`` rather than the string ``"None"``.
    """
    pass


def build_benchmark_parser(description: str) -> argparse.ArgumentParser:
    """Create an argument parser with common benchmark options."""
    pass


def load_benchmark_data(
    args: argparse.Namespace,
) -> list[tuple[str | None, str | None, Path, bytes]]:
    """Validate args, check --pure, load test files, and pre-read bytes."""
    pass
