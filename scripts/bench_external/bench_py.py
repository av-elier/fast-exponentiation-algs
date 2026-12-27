"""Reproducible external stdlib benchmark: Python pow(b, e, p) (2048-bit, 25 pairs).

Usage:
    python scripts/bench_external/bench_py.py
    python scripts/bench_external/bench_py.py --vectors path/to/vectors.json
"""

from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
import time
from pathlib import Path


def _is_probable_prime(n: int, k: int = 24, rng: random.Random | None = None) -> bool:
    if n < 2:
        return False
    small = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
    for sp in small:
        if n == sp:
            return True
        if n % sp == 0:
            return False
    r = 0
    d = n - 1
    while d % 2 == 0:
        d //= 2
        r += 1
    gen = rng or random.Random(42)
    for _ in range(k):
        a = gen.randrange(2, n - 1)
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(r - 1):
            x = pow(x, 2, n)
            if x == n - 1:
                break
        else:
            return False
    return True


def _load_or_generate(vectors_path: str | None) -> tuple[int, list[int], list[int], str]:
    if vectors_path:
        data = json.loads(Path(vectors_path).read_text(encoding="utf-8"))
        p = int(data["p"], 10)
        bases = [int(s, 10) for s in data["bases"]]
        exps = [int(s, 10) for s in data["exponents"]]
        return p, bases, exps, "shared_vectors"

    rng = random.Random(42)
    while True:
        cand = rng.getrandbits(2048) | (1 << 2047) | 1
        if _is_probable_prime(cand, rng=rng):
            p = cand
            break
    bases = [rng.randrange(1, p) for _ in range(5)]
    exps = [rng.getrandbits(2048) for _ in range(5)]
    return p, bases, exps, "standalone_seed_42"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--vectors", default="", help="Optional JSON file with shared p, bases, exponents")
    parser.add_argument("--rounds", type=int, default=10, help="Number of timed rounds after warmup")
    args = parser.parse_args()

    p, bases, exps, source = _load_or_generate(args.vectors or None)
    pairs = len(bases) * len(exps)

    def run_once() -> tuple[float, int]:
        t0 = time.perf_counter()
        acc = 0
        for b in bases:
            for e in exps:
                acc ^= pow(b, e, p)
        return time.perf_counter() - t0, acc

    # Warmup
    _, sink = run_once()

    samples: list[float] = []
    for _ in range(args.rounds):
        dt, acc = run_once()
        sink ^= acc
        samples.append(dt)

    median_sec = statistics.median(samples)
    out = {
        "python_version": f"Python {sys.version.split()[0]}",
        "pairs": pairs,
        "rounds": args.rounds,
        "source": source,
        "median_sec": median_sec,
        "mean_sec": statistics.fmean(samples),
        "min_sec": min(samples),
        "max_sec": max(samples),
        "ms_per_call": (median_sec / pairs) * 1000.0,
        "sink_bit_len": sink.bit_length(),
    }
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
