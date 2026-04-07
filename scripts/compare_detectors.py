#!/usr/bin/env python
"""Compare chardet vs other detectors on the chardet test suite.

Includes:
- Rich per-encoding comparison with directional equivalences and winner column
- Pairwise win/loss/tie breakdowns per opponent
- Memory usage comparison (peak traced allocations)
- Result caching for faster repeat runs
- 3x median timing for stable measurements

All detectors — including chardet — run in isolated temporary venvs
created with ``uv`` for fair, consistent measurement.  Use ``--pure`` to
guarantee the chardet venv contains no mypyc extensions.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import contextlib
import hashlib
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from utils import collect_test_files, normalize_language
from utils import format_bytes as _format_bytes

from chardet.equivalences import (
    BIDIRECTIONAL_GROUPS,
    SUPERSETS,
    is_correct,
    is_equivalent_detection,
)

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_CHAR_DATASET_URL = "https://github.com/Ousret/char-dataset.git"
_CHAR_DATASET_DIR = _PROJECT_ROOT / ".char-dataset"

# Per-file detection result: (expected_enc, expected_lang, path, detected_enc, detected_lang)
_DetectionRow = tuple[str, str, str, str | None, str | None]


def _norm_hash(data: bytes) -> str:
    """SHA-256 hash after normalizing line endings to LF."""
    pass


def _ensure_char_dataset() -> Path:
    """Clone or update charset-normalizer's char-dataset."""
    pass


def _compute_cn_dataset_overlap(
    test_files: list[tuple[str | None, str | None, Path]],
) -> list[tuple[str | None, str | None, Path]]:
    """Filter test_files to only those also present in char-dataset.

    Matches by content hash after normalizing line endings (some files
    differ only in CR/LF vs LF).
    """
    pass


@dataclass(slots=True)
class _TimingResult:
    """Aggregated timing data from a single or multi-run benchmark."""

    results: list[_DetectionRow]
    elapsed: float
    file_times: list[float]
    import_time: float
    first_detect_time: float


# ---------------------------------------------------------------------------
# Cache infrastructure
# ---------------------------------------------------------------------------

_PROJECT_ROOT = Path(__file__).resolve().parent.parent


def _compute_benchmark_hash() -> str:
    """SHA-256 (first 12 hex chars) of benchmark-related source files + test data.

    Includes the git commit hash of the test-data submodule so that adding,
    removing, or modifying test files invalidates cached results.
    """
    scripts_dir = _PROJECT_ROOT / "scripts"
    equiv_path = _PROJECT_ROOT / "src" / "chardet" / "equivalences.py"
    paths = [
        scripts_dir / "benchmark_time.py",
        scripts_dir / "benchmark_memory.py",
        scripts_dir / "utils.py",
        equiv_path,
    ]
    h = hashlib.sha256()
    for p in paths:
        h.update(p.read_bytes())
    # Include test-data commit hash (changes when files are added/modified)
    data_dir = _PROJECT_ROOT / "tests" / "data"
    if data_dir.is_dir():
        with contextlib.suppress(FileNotFoundError):
            result = subprocess.run(
                ["git", "-C", str(data_dir), "rev-parse", "HEAD"],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode == 0:
                h.update(result.stdout.strip().encode())
    return h.hexdigest()[:12]


def _get_cache_dir() -> Path:
    """Return the ``.benchmark_results/`` directory, creating it if needed."""
    pass


def _cache_filename(  # noqa: PLR0913
    detector_name: str,
    detector_version: str,
    benchmark_hash: str,
    python_tag: str,
    build_tag: str,
    kind: str,
    *,
    threads: int = 1,
) -> str:
    """Build a cache filename like ``chardet_7.0.1_a1b2c3_cpython3.11_mypyc_time.json``.

    When *threads* > 1, a ``{N}threads`` segment is inserted before *kind*:
    ``chardet_7.0.1_a1b2c3_cpython3.11_mypyc_4threads_time.json``.

    The ``--cn-dataset`` flag does not affect the cache key because the
    benchmark subprocess always runs on all files — the cn-dataset filter
    is applied when aggregating results, not when detecting.

    *detector_name* should be the package name (e.g. ``"chardet"``,
    ``"charset-normalizer"``), **not** the display label.
    """
    pass


def _load_cached(cache_dir: Path, filename: str) -> dict | None:
    """Load a cached JSON result, or return ``None`` on miss."""
    pass


def _save_cache(cache_dir: Path, filename: str, data: dict) -> None:
    """Save a result dict as JSON to the cache directory."""
    pass


# ---------------------------------------------------------------------------
# Version & Python info detection
# ---------------------------------------------------------------------------


def _get_detector_version(python_executable: str, detector_type: str) -> str:
    """Query the detector's ``__version__`` from the venv."""
    pass


def _get_python_tag(python_executable: str) -> str:
    """Return a tag like ``cpython3.11`` or ``pypy3.10`` from the venv Python."""
    pass


def _get_build_tag(python_executable: str, detector_type: str) -> str:
    """Return ``"mypyc"`` if the detector has native .so/.pyd extensions, else ``"pure"``."""
    pass


def _resolve_version_without_venv(
    detector_type: str,
    pip_args: list[str],
    project_root: str,
) -> str:
    """Resolve a detector's version without creating a venv.

    - Local chardet (pip_args is [project_root]): query via ``uv run python``.
    - Pinned chardet (pip_args like ["chardet==6.0.0"]): parse from arg.
    - charset-normalizer / cchardet: ``uv pip compile --no-deps``.
    """
    pass


def _predict_build_tag(
    detector_type: str,
    *,
    pure: bool,
    mypyc: bool,
    python_impl: str = "cpython",
) -> str:
    """Predict the build tag without creating a venv.

    - ``--pure`` -> ``"pure"`` for all detectors.
    - ``--mypyc`` -> ``"mypyc"`` for chardet.
    - Default: chardet checks ``HATCH_BUILD_HOOK_ENABLE_MYPYC`` env var;
      charset-normalizer and cchardet ship compiled wheels on CPython
      -> ``"mypyc"``, ``"pure"`` on PyPy.
    """
    pass


def _resolve_python_tag_without_venv(python_version: str | None) -> str:
    """Derive a python tag like ``cpython3.12`` without creating a venv.

    If *python_version* is ``None``, uses the current interpreter.
    Otherwise parses the ``--python`` argument (e.g. ``"3.11"``,
    ``"pypy3.10"``).
    """
    pass


def _has_full_cache(  # noqa: PLR0913
    cache_dir: Path,
    detector_type: str,
    version: str,
    benchmark_hash: str,
    python_tag: str,
    build_tag: str,
    *,
    skip_memory: bool = True,
    threads: int = 1,
) -> bool:
    """Return ``True`` if all required cache files exist."""
    pass


# ---------------------------------------------------------------------------
# Venv management for isolated detectors
# ---------------------------------------------------------------------------


def _create_detector_venv(
    label: str,
    pip_args: list[str],
    *,
    python_version: str | None = None,
    env: dict[str, str] | None = None,
) -> tuple[Path, Path]:
    """Create a temporary venv with a detector package installed.

    Parameters
    ----------
    label : str
        Human-readable label used for the temp dir prefix and log messages.
    pip_args : list[str]
        Arguments passed directly to ``uv pip install --python <venv_python>``.
    python_version : str | None
        Python version to pass to ``uv venv --python``.  When ``None``,
        uses ``sys.executable``.
    env : dict[str, str] | None
        Environment variables for the pip install step.  ``None`` inherits the
        parent process environment.

    Returns
    -------
    tuple[Path, Path]
        ``(venv_dir, python_executable)``

    """
    pass


def _cleanup_venv(venv_dir: Path) -> None:
    """Remove a temporary venv directory."""
    pass


# ---------------------------------------------------------------------------
# Subprocess detection (for isolated detector versions)
# ---------------------------------------------------------------------------


def _run_timing_subprocess(  # noqa: PLR0913
    python_executable: str,
    data_dir: str,
    *,
    detector_type: str = "chardet",
    encoding_era: str = "all",
    pure: bool = False,
    threads: int = 1,
) -> _TimingResult:
    """Run detection timing in an isolated subprocess via ``benchmark_time.py``.

    Parameters
    ----------
    python_executable : str
        Path to the Python interpreter in the target venv.
    data_dir : str
        Path to the test data directory.
    detector_type : str
        One of ``"chardet"``, ``"charset-normalizer"``, ``"cchardet"``, or ``"charade"``.
    encoding_era : str
        For ``"chardet"`` only -- ``"all"``, ``"modern_web"``, or ``"none"``.
    pure : bool
        Abort if mypyc .so/.pyd files are found (chardet only).
    threads : int
        Number of detection threads to pass to ``benchmark_time.py``.

    Returns
    -------
    _TimingResult
        Aggregated timing data including per-file results, elapsed time,
        per-file durations, import time, and first-detect time.

    """
    pass


# ---------------------------------------------------------------------------
# 3x median timing
# ---------------------------------------------------------------------------


def _run_timing_with_median(  # noqa: PLR0913
    python_executable: str,
    data_dir: str,
    *,
    detector_type: str = "chardet",
    encoding_era: str = "all",
    pure: bool = False,
    num_runs: int = 3,
    threads: int = 1,
) -> _TimingResult:
    """Run timing ``num_runs`` times and return median-aggregated results.

    Detection results (accuracy data) come from the first run.
    Total time, import time, first-detect time, and per-file times are the
    element-wise medians.
    """
    pass


# ---------------------------------------------------------------------------
# Subprocess-isolated measurement (memory + import time)
# ---------------------------------------------------------------------------


def _measure_memory_subprocess(
    detector: str,
    data_dir: str,
    *,
    python_executable: str,
    encoding_era: str = "all",
    pure: bool = False,
) -> dict[str, int]:
    """Measure memory by running ``benchmark_memory.py`` in a subprocess."""
    pass


# ---------------------------------------------------------------------------
# Result recording helper
# ---------------------------------------------------------------------------


def _record_result(  # noqa: PLR0913
    detector_stats: dict,
    expected_encoding: str | None,
    expected_language: str | None,
    filepath: Path,
    detected: str | None,
    detected_language: str | None,
) -> None:
    """Update a detector's stats dict with one detection result."""
    pass


# ---------------------------------------------------------------------------
# Main comparison
# ---------------------------------------------------------------------------


def run_comparison(  # noqa: PLR0913
    data_dir: Path,
    detectors: list[tuple[str, str, str, str]],
    *,
    pure: bool = False,
    detector_versions: dict[str, str] | None = None,
    python_tags: dict[str, str] | None = None,
    build_tags: dict[str, str] | None = None,
    use_cache: bool = True,
    benchmark_hash: str = "",
    memory: bool = False,
    threads: int = 1,
    cn_dataset: bool = False,
) -> None:
    """Run accuracy and performance comparison across detectors.

    Parameters
    ----------
    data_dir : Path
        Path to the test data directory.
    detectors : list[tuple[str, str, str, str]]
        Each tuple is ``(label, detector_type, python_executable, encoding_era)``.
    pure : bool
        Propagate ``--pure`` to chardet subprocess scripts.
    detector_versions : dict[str, str] | None
        Mapping of label -> version string for cache keys.
    python_tags : dict[str, str] | None
        Mapping of label -> python tag (e.g. ``cpython3.11``) for cache keys.
    build_tags : dict[str, str] | None
        Mapping of label -> build tag (``"mypyc"`` or ``"pure"``) for cache keys.
    use_cache : bool
        Whether to use cached results.
    benchmark_hash : str
        Hash of benchmark source files for cache invalidation.
    memory : bool
        Run memory benchmarks when ``True``.
    threads : int
        Number of detection threads to pass to ``benchmark_time.py``.

    """
    pass


# ---------------------------------------------------------------------------
# Per-python-version runner
# ---------------------------------------------------------------------------

# Type alias for venv specs: (label, pip_args, env, detector_type, python_version)
_VenvSpec = tuple[str, list[str], dict[str, str] | None, str, str | None]


def _run_for_python_version(  # noqa: PLR0913
    args: argparse.Namespace,
    python_version: str | None,
    data_dir: Path,
    project_root: str,
    benchmark_hash: str,
    use_cache: bool,  # noqa: FBT001
) -> None:
    """Run the full comparison for a single Python version."""
    pass


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compare chardet vs other detectors on the chardet test suite.",
    )
    parser.add_argument(
        "-c",
        "--chardet-version",
        action="append",
        default=[],
        metavar="X.Y.Z",
        help="Chardet version to include (repeatable, e.g. -c 6.0.0 -c 5.2.0)",
    )
    parser.add_argument(
        "--cchardet",
        action="store_true",
        default=False,
        help="Include cchardet (faust-cchardet) in the comparison",
    )
    parser.add_argument(
        "--charade",
        action="append",
        default=[],
        metavar="VERSION",
        help="Charade version to include (repeatable, e.g. --charade 1.0.3)",
    )
    parser.add_argument(
        "--cn",
        "--charset-normalizer",
        action="store_true",
        default=False,
        dest="charset_normalizer",
        help="Include charset-normalizer in the comparison",
    )
    parser.add_argument(
        "--python",
        action="append",
        default=[],
        metavar="VERSION",
        help=(
            "Python version to pass to 'uv venv --python' (e.g. 3.11, pypy3.10). "
            "Repeatable: --python 3.12 --python 3.13 runs a full comparison for each."
        ),
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        default=False,
        help="Force re-run, ignoring cached results",
    )
    parser.add_argument(
        "--memory",
        action="store_true",
        default=False,
        help="Include memory benchmarks (slow, only needed for release notes)",
    )
    parser.add_argument(
        "--pure",
        action="store_true",
        default=False,
        help=(
            "Ensure detectors are pure Python (strips HATCH_BUILD_HOOK_ENABLE_MYPYC, "
            "propagates --pure to subprocesses to abort if .so/.pyd files are found)"
        ),
    )
    parser.add_argument(
        "--mypyc",
        action="store_true",
        default=False,
        help=(
            "Forces mypyc versions of chardet and charset-normalizer"
            " (sets HATCH_BUILD_HOOK_ENABLE_MYPYC=true)"
        ),
    )
    parser.add_argument(
        "--threads",
        type=int,
        default=1,
        metavar="N",
        help="Number of detection threads for benchmark_time.py (default: 1)",
    )
    parser.add_argument(
        "--cn-dataset",
        action="store_true",
        default=False,
        help=(
            "Restrict to the ~472 files that overlap with charset-normalizer's "
            "char-dataset (github.com/Ousret/char-dataset)"
        ),
    )
    args = parser.parse_args()

    if args.pure and args.mypyc:
        parser.error("--pure and --mypyc are mutually exclusive")
    if args.threads < 1:
        parser.error("--threads must be >= 1")

    # Force line-buffered stdout so progress is visible when piped (e.g. tee).
    sys.stdout.reconfigure(line_buffering=True)

    data_dir = Path(__file__).resolve().parent.parent / "tests" / "data"
    if not data_dir.is_dir():
        print(f"ERROR: Test data directory not found: {data_dir}")
        sys.exit(1)

    project_root = str(Path(__file__).resolve().parent.parent)
    benchmark_hash = _compute_benchmark_hash()
    use_cache = not args.no_cache

    # Normalize --python: empty list means "current interpreter" (single run).
    python_versions: list[str | None] = args.python or [None]
    multi = len(python_versions) > 1

    for i, python_version in enumerate(python_versions):
        if multi:
            tag = python_version or "default"
            print(f"\n{'=' * 72}")
            print(f"  Python: {tag}  ({i + 1}/{len(python_versions)})")
            print(f"{'=' * 72}\n")

        _run_for_python_version(
            args,
            python_version,
            data_dir,
            project_root,
            benchmark_hash,
            use_cache,
        )
