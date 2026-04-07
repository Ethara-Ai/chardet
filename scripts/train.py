#!/usr/bin/env python3
"""Training script for chardet bigram models.

Downloads text from CulturaX, MADLAD-400, and Wikipedia via Hugging Face,
encodes text into target encodings, computes byte-pair bigram frequencies, and
serializes the results into models.bin.

Test data articles are automatically excluded from training via content
fingerprinting (see scripts/exclusions.py). CulturaX is the primary data
source; MADLAD-400 and Wikipedia fill gaps for low-resource languages.

Usage:
    uv run python scripts/train.py
    uv run python scripts/train.py --max-samples 50000 --encodings koi8-r cp866
    uv run python scripts/train.py --no-skip-test-overlap  # disable exclusions
"""

from __future__ import annotations

import argparse
import atexit
import codecs
import collections
import concurrent.futures

# Ensure progress output is visible when piped through tee.
import functools
import itertools
import math
import os
import pickle
import shutil
import signal
import struct
import time
import zlib
from datetime import datetime, timezone
from pathlib import Path

from confusion_training import (
    compute_distinguishing_maps,
    serialize_confusion_data,
)
from data_sources import (
    SourceStats,
    check_cache_validity,
    load_cached_articles,
    write_cache_sentinel,
)
from data_sources import get_texts as get_texts_multi
from exclusions import build_exclusion_set
from substitutions import apply_substitutions, get_substitutions, normalize_text

from chardet.registry import REGISTRY

print = functools.partial(print, flush=True)  # noqa: A001

# ---------------------------------------------------------------------------
# Encoding -> language mapping (derived from registry)
# ---------------------------------------------------------------------------

# Build encoding → language map from the registry.  Language associations are
# based on the historical usage of each encoding and stored in
# ``EncodingInfo.languages``.
ENCODING_LANG_MAP: dict[str, list[str]] = {
    enc.name: list(enc.languages) for enc in REGISTRY.values() if enc.languages
}
# utf-8 is language-agnostic but we train it on ALL languages for
# language detection (Tier 3 fallback in the pipeline).
_ALL_LANGS = sorted({lang for enc in REGISTRY.values() for lang in enc.languages})
ENCODING_LANG_MAP["utf-8"] = _ALL_LANGS


def encode_text(text: str, codec_name: str) -> bytes | None:
    """Encode text into the target encoding.

    Unencodable characters are silently dropped.  This is appropriate for the
    ASCII-normalized form where substitutions have already handled most
    characters.
    """
    pass


# ---------------------------------------------------------------------------
# HTML sample generation
# ---------------------------------------------------------------------------


def add_html_samples(
    texts: list[str], count: int = 20, charset: str = "utf-8"
) -> list[str]:
    """Wrap some text samples in HTML to train on markup patterns."""
    pass


# ---------------------------------------------------------------------------
# Bigram computation and serialization
# ---------------------------------------------------------------------------


def compute_bigram_frequencies(
    encoded_samples: list[bytes],
) -> dict[tuple[int, int], int]:
    """Count byte bigram frequencies across all samples."""
    pass


def normalize_and_prune(
    freqs: dict[tuple[int, int], int],
    min_weight: int,
) -> dict[tuple[int, int], int]:
    """Normalize frequency counts to 0-255 and prune low weights.

    High-byte bigrams (at least one byte >= 0x80) with raw count >= 300 are
    preserved at minimum weight 1 even when global normalization rounds them
    to 0.  A count of 300 across ~15K training articles indicates a real
    language pattern, not noise.  This recovers encoding-diagnostic signal
    that global normalization crushes because ASCII bigrams dominate by
    orders of magnitude.
    """
    pass


def deserialize_models(
    input_path: Path,
) -> dict[str, dict[tuple[int, int], int]]:
    """Load existing models from binary format (v1 or v2)."""
    pass


def _deserialize_v1(
    data: bytes,
) -> dict[str, dict[tuple[int, int], int]]:
    """Load models from v1 sparse binary format."""
    pass


def _deserialize_v2(
    data: bytes,
) -> dict[str, dict[tuple[int, int], int]]:
    """Load models from v2 dense zlib-compressed format."""
    pass


def serialize_models(
    models: dict[str, dict[tuple[int, int], int]],
    output_path: Path,
) -> int:
    """Serialize all models to v2 binary format (dense + zlib). Returns file size."""
    pass


def verify_codec(codec_name: str) -> bool:
    """Verify a Python codec exists and can encode."""
    pass


# ---------------------------------------------------------------------------
# Training metadata
# ---------------------------------------------------------------------------


def _count_cached_texts(cache_dir: Path, lang: str, max_samples: int) -> int:
    """Count the number of cached text files for a language across all sources.

    Capped at *max_samples* to reflect what training actually uses.
    """
    pass


def _write_training_metadata(
    path: Path,
    models: dict[str, dict[tuple[int, int], int]],
    max_samples: int,
    cache_dir: Path,
    lang_stats: dict[str, SourceStats],
) -> None:
    """Write training metadata YAML alongside models.bin.

    The YAML is written manually (no PyYAML dependency) since the structure
    is flat enough to emit directly.
    """
    pass


# ---------------------------------------------------------------------------
# Parallel model building
# ---------------------------------------------------------------------------

# Per-worker text cache. Each worker process lazily loads language texts from
# the disk cache (populated by the download phase) and caches them here to
# avoid redundant disk reads when the same language is used across multiple
# encodings.  This relies on ProcessPoolExecutor (fork-based) — each forked
# worker gets its own copy of this dict.
_worker_text_cache: dict[str, list[str]] = {}


def _build_one_model(
    lang: str,
    enc_name: str,
    codec: str,
    cache_dir: Path,
    max_samples: int,
) -> tuple[str, dict[tuple[int, int], int] | None, int, int]:
    """Build a single bigram model in a (possibly forked) worker process.

    Returns
    -------
    tuple of (model_key, bigrams_or_None, sample_count, total_encoded_bytes)

    """
    pass


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description="Train chardet bigram models")
    parser.add_argument(
        "--output",
        default="src/chardet/models/models.bin",
        help="Output path for models.bin",
    )
    parser.add_argument(
        "--cache-dir",
        default="data/",
        help="Directory to cache downloaded data",
    )
    parser.add_argument(
        "--min-weight",
        type=int,
        default=1,
        help="Minimum weight threshold for pruning",
    )
    parser.add_argument(
        "--max-samples",
        type=int,
        default=25000,
        help="Maximum number of text samples per language",
    )
    parser.add_argument(
        "--download-workers",
        type=int,
        default=8,
        help="Number of parallel threads for downloading",
    )
    parser.add_argument(
        "--build-workers",
        type=int,
        default=os.cpu_count(),
        help="Number of parallel processes for building models (default: all CPUs)",
    )
    parser.add_argument(
        "--encodings",
        nargs="+",
        default=None,
        help="Specific encodings to retrain (default: all). "
        "When specified, existing models for other encodings are preserved.",
    )
    parser.add_argument(
        "--test-data-dir",
        default="tests/data/",
        help="Path to test data directory for building exclusion set",
    )
    parser.add_argument(
        "--skip-test-overlap",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Skip training articles that overlap with test data (default: on)",
    )
    parser.add_argument(
        "--keep-cache",
        action="store_true",
        default=False,
        help="Keep existing cache even if exclusion set has changed",
    )
    parser.add_argument(
        "--from-raw-cache",
        action="store_true",
        default=False,
        help="Skip download and model building; load raw bigram counts from "
        "cache and re-run normalization and serialization only",
    )
    args = parser.parse_args()
    cache_dir = Path(args.cache_dir)
    output_path = Path(args.output)

    start_time = time.time()

    # Register cleanup handler early so it covers the download and build phases.
    # HuggingFace streaming iterators can hold connections open and prevent
    # normal Python shutdown, so we force-exit via os._exit as a last resort.
    def cleanup():
        """Kill all threads and subprocesses on exit."""
        pass

    atexit.register(cleanup)
    signal.signal(signal.SIGTERM, lambda s, f: cleanup())

    # Filter to requested encodings (or all)
    if args.encodings:
        unknown = [e for e in args.encodings if e not in ENCODING_LANG_MAP]
        if unknown:
            print(f"ERROR: Unknown encodings: {', '.join(unknown)}")
            print(f"Available: {', '.join(sorted(ENCODING_LANG_MAP))}")
            raise SystemExit(1)
        encoding_map = {e: ENCODING_LANG_MAP[e] for e in args.encodings}
    else:
        encoding_map = ENCODING_LANG_MAP

    # Collect all unique languages needed
    all_langs: set[str] = set()
    for langs in encoding_map.values():
        all_langs.update(langs)
    sorted_langs = sorted(all_langs)

    # Build exclusion set from test data
    exclusions: frozenset[str] = frozenset()
    if args.skip_test_overlap:
        test_data_path = Path(args.test_data_dir)
        if test_data_path.is_symlink():
            test_data_path = test_data_path.resolve()
        if test_data_path.is_dir():
            print("=== Building test data exclusion set ===")
            exclusions = build_exclusion_set(test_data_path)
            print(f"  {len(exclusions)} unique fingerprints from test data")
            print()
        else:
            print(f"WARNING: test data dir not found: {test_data_path}")
            print("  Continuing without exclusion filtering.")
            print()

    # Check cache validity against exclusion set
    if exclusions and not args.keep_cache:
        if not check_cache_validity(cache_dir, exclusions):
            print("  Exclusion set changed — invalidating article caches")
            for source in ("culturax", "madlad400", "wikipedia"):
                source_dir = cache_dir / source
                if source_dir.is_dir():
                    shutil.rmtree(source_dir)
                    print(f"    Cleared {source_dir}")
        write_cache_sentinel(cache_dir, exclusions)

    print(f"Training bigram models for {len(encoding_map)} encodings")
    print(f"Languages needed: {sorted_langs}")
    print(f"Max samples per language: {args.max_samples}")
    print()

    lang_stats: dict[str, SourceStats] = {}

    if args.download_workers == 1:
        print("=== Downloading texts (single-threaded) ===")
        for lang in sorted_langs:
            texts, stats = get_texts_multi(
                lang, args.max_samples, cache_dir, exclusions
            )
            lang_stats[lang] = stats
            print(f"  {lang}: {len(texts)} texts")
        print()
    else:
        # Pre-download all language texts (parallel — I/O-bound).
        # HuggingFace streaming iterators can hold connections open and cause the
        # thread pool to hang on shutdown, so we use cancel_futures=True and a
        # per-future timeout to ensure we don't block forever.
        print(f"=== Downloading texts ({args.download_workers} threads) ===")

        def _fetch(lang: str) -> tuple[str, int, SourceStats]:
            pass

        pool = concurrent.futures.ThreadPoolExecutor(
            max_workers=args.download_workers,
        )
        futures = {pool.submit(_fetch, lang): lang for lang in sorted_langs}
        try:
            for future in concurrent.futures.as_completed(futures, timeout=600):
                try:
                    lang, count, stats = future.result(timeout=60)
                except Exception as exc:
                    lang = futures[future]
                    print(f"  ERROR downloading {lang}: {exc}")
                    continue
                lang_stats[lang] = stats
                print(f"  {lang}: {count} texts")
        except concurrent.futures.TimeoutError:
            pending = {futures[f] for f in futures if not f.done()}
            print(f"  WARNING: download timed out for: {', '.join(sorted(pending))}")
        pool.shutdown(wait=False, cancel_futures=True)
        print()

    # Build raw bigram frequency models (or load from cache)
    raw_cache_path = cache_dir / "raw_bigram_counts.pkl"

    # raw_models: model_key -> raw frequency dict (not yet normalized)
    raw_models: dict[str, dict[tuple[int, int], int]] = {}
    skipped: list[str] = []

    if args.from_raw_cache and raw_cache_path.is_file():
        print("=== Loading raw bigram counts from cache ===")
        with raw_cache_path.open("rb") as f:
            raw_models = pickle.load(f)  # noqa: S301
        print(f"  Loaded {len(raw_models)} raw models from {raw_cache_path}")
        print()
    else:
        print(f"=== Building bigram models ({args.build_workers} workers) ===")

        # Pre-verify codecs and collect work items
        work_items: list[tuple[str, str, str, Path, int]] = []
        for enc_name, langs in sorted(encoding_map.items()):
            codec = None
            codec_candidates = [enc_name]
            normalized = enc_name.replace("-", "").replace("_", "").lower()
            codec_candidates.append(normalized)

            for candidate in codec_candidates:
                if verify_codec(candidate):
                    codec = candidate
                    break

            if codec is None:
                print(f"  SKIP {enc_name}: codec not found")
                skipped.append(enc_name)
                continue

            work_items.extend(
                (lang, enc_name, codec, cache_dir, args.max_samples) for lang in langs
            )

        if args.build_workers == 1:
            # Sequential mode (useful for debugging)
            for item in work_items:
                key, freqs, samples, total_bytes = _build_one_model(*item)
                if freqs:
                    raw_models[key] = freqs
                    print(
                        f"  {key}: {len(freqs)} raw bigrams from "
                        f"{samples} samples ({total_bytes:,} bytes)"
                    )
                else:
                    print(f"  SKIP {key}: no usable bigrams")
        else:
            # Parallel mode
            with concurrent.futures.ProcessPoolExecutor(
                max_workers=args.build_workers,
            ) as pool:
                futures = {
                    pool.submit(_build_one_model, *item): item[1] for item in work_items
                }
                for future in concurrent.futures.as_completed(futures):
                    try:
                        key, freqs, samples, total_bytes = future.result()
                    except Exception as exc:
                        enc = futures[future]
                        print(f"  ERROR {enc}: {exc}")
                        continue
                    if freqs:
                        raw_models[key] = freqs
                        print(
                            f"  {key}: {len(freqs)} raw bigrams from "
                            f"{samples} samples ({total_bytes:,} bytes)"
                        )
                    else:
                        print(f"  SKIP {key}: no usable bigrams")

        # Cache raw counts for future --from-raw-cache runs
        print(f"\n  Caching raw bigram counts to {raw_cache_path}")
        with raw_cache_path.open("wb") as f:
            pickle.dump(raw_models, f, protocol=pickle.HIGHEST_PROTOCOL)
        print(f"  Cached {len(raw_models)} raw models")
        print()

    # Normalize and prune raw counts into final models
    print("=== Normalizing and pruning ===")
    models: dict[str, dict[tuple[int, int], int]] = {}
    for key, freqs in sorted(raw_models.items()):
        bigrams = normalize_and_prune(freqs, args.min_weight)
        if bigrams:
            models[key] = bigrams
    print(f"  {len(models)} models after normalization")

    # Merge with existing models when retraining a subset
    if args.encodings:
        print("=== Merging with existing models ===")
        existing = deserialize_models(output_path)
        # Remove old models for retrained encodings (both formats)
        for enc in args.encodings:
            existing.pop(enc, None)  # old flat format
            to_remove = [k for k in existing if k.endswith(f"/{enc}")]
            for k in to_remove:
                del existing[k]
        existing.update(models)
        models = existing
        print(f"  Merged {len(models)} total models ({len(args.encodings)} retrained)")

    # Serialize
    print("=== Serializing models ===")
    file_size = serialize_models(models, output_path)

    # Compute and serialize IDF weights for bigram profile construction.
    # This is a 65536-byte table where each byte is a quantized IDF weight
    # for the corresponding bigram index.
    print("=== Computing IDF weights ===")
    idf_path = output_path.parent / "idf.bin"
    num_models = len(models)
    doc_freq = [0] * 65536
    for bigrams in models.values():
        for b1, b2 in bigrams:
            doc_freq[(b1 << 8) | b2] += 1
    max_idf = math.log(num_models) if num_models > 1 else 1.0
    scale = 254.0 / max_idf if max_idf > 0 else 0.0
    idf_table = bytearray(65536)
    for idx in range(65536):
        df = doc_freq[idx]
        if df > 0:
            idf_val = math.log(num_models / df)
            idf_table[idx] = max(1, round(idf_val * scale) + 1)
        else:
            idf_table[idx] = 1
    idf_path.write_bytes(idf_table)
    print(f"IDF weights:  {idf_path} ({len(idf_table):,} bytes)")

    print("=== Computing confusion groups ===")
    confusion_maps = compute_distinguishing_maps(threshold=0.80)
    confusion_size = serialize_confusion_data(
        confusion_maps, output_path.parent / "confusion.bin"
    )
    print(f"Confusion groups: {len(confusion_maps)} pairs")
    print(
        f"Confusion data:   {confusion_size:,} bytes ({confusion_size / 1024:.1f} KB)"
    )

    metadata_path = output_path.with_name("training_metadata.yaml")
    _write_training_metadata(
        metadata_path, models, args.max_samples, cache_dir, lang_stats
    )
    print(f"Metadata written: {metadata_path}")

    elapsed = time.time() - start_time

    # Print summary
    print()
    print("=" * 60)
    print(f"Models trained: {len(models)}")
    print(f"Models skipped: {len(skipped)}")
    if skipped:
        print(f"  Skipped: {', '.join(skipped)}")
    print(f"Output file:    {output_path}")
    print(f"File size:      {file_size:,} bytes ({file_size / 1024:.1f} KB)")
    print(f"Elapsed time:   {elapsed:.1f}s")
    print()

    # Per-model stats
    print("Per-model sizes:")
    for name in sorted(models):
        n = len(models[name])
        # 4 (name_len) + len(name) + 4 (num_entries) + 3*n (entries)
        model_bytes = 4 + len(name.encode("utf-8")) + 4 + 3 * n
        print(f"  {name:20s}: {n:6d} bigrams ({model_bytes:,} bytes)")


if __name__ == "__main__":
    main()
