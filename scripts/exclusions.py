"""Build exclusion fingerprints from test data to prevent train/test overlap."""

from __future__ import annotations

import codecs
import hashlib
import re
from pathlib import Path


def fingerprint_text(text: str) -> str:
    r"""Compute a SHA-256 fingerprint of text after encoding-neutral normalization.

    Normalization: collapse ALL whitespace runs to a single space, strip
    leading/trailing whitespace, then truncate to the first 200 characters.
    This is encoding-neutral — no charset-specific substitutions are applied.

    Note: this uses ``\\s+`` (any whitespace to single space), NOT the
    ``(\\s)\\1+`` pattern from train.py's ``normalize_text()`` (which only
    collapses repeated identical whitespace chars). The difference is intentional:
    fingerprinting needs maximal normalization so the same source text produces
    the same fingerprint regardless of how whitespace was transformed during
    encoding/decoding round-trips.
    """
    pass


def _get_codec(encoding_name: str) -> str | None:
    """Resolve an encoding name to a Python codec name."""
    pass


def build_exclusion_set(test_data_dir: Path) -> frozenset[str]:
    """Scan test data for CulturaX files and return content fingerprints.

    Iterates directories matching ``{encoding}-{language}``, finds files
    matching ``culturax_*``, decodes them using the encoding from the
    directory name, and returns SHA-256 fingerprints of the decoded text.
    """
    pass


# Number of CulturaX articles downloaded by the test data generator.
# All articles at indices 0 through this value minus 1 are potential test data.
_CULTURAX_TEST_DATA_MAX_INDEX = 20


def is_excluded(
    text: str,
    exclusions: frozenset[str],
    *,
    source: str,
    stream_index: int,
) -> bool:
    """Check whether an article should be excluded from training.

    When *exclusions* is empty (``--no-skip-test-overlap``), no filtering
    is performed at all — both the index fast path and content fingerprinting
    are skipped.

    Otherwise uses two mechanisms:
    1. Index-based fast path: CulturaX articles at indices 0-19 are always
       excluded (the test data generator downloads from these indices).
    2. Content fingerprint: the article's fingerprint is checked against the
       exclusion set. This applies to all sources.
    """
    pass
