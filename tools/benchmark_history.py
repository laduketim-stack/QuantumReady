"""Time local reads against synthetic data. Run as python -m tools.benchmark_history."""

import platform
import sqlite3
from contextlib import closing
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from src.database import initialize_database
from src.domains import saved_domains
from src.inventory import latest_scans
from src.history import get_detailed_scan_history


def measure(read, expected):
    for _ in range(3):
        if len(read()) != expected:
            raise ValueError("Unexpected result count during warmup")
    times = []
    for _ in range(40):
        start = perf_counter_ns()
        result = read()
        times.append((perf_counter_ns() - start) / 1_000_000)
        if len(result) != expected:
            raise ValueError("Unexpected result count")
        del result
    return f"median {median(times):.3f} ms, p95 {sorted(times)[37]:.3f} ms"


def benchmark(path, total):
    initialize_database(db_path=path)
    with closing(sqlite3.connect(path)) as db:
        db.executemany("""
            INSERT INTO scans (hostname, scan_time, tls_version, public_key,
                key_size, certificate_risk, key_exchange, key_exchange_risk, issuer)
            VALUES (?, datetime('2026-01-01', ?), 'TLSv1.3', 'ECC',
                256, 'Vulnerable', 'X25519', 'Quantum-vulnerable', 'CN=Demo')
        """, ((f"host{i % 10}.test", f"+{i} seconds") for i in range(total)))
        db.commit()
    print(f"{total:,} rows across 10 domains")
    print("  Domain list  ", measure(lambda: saved_domains(path), 10))
    print("  Inventory    ", measure(lambda: latest_scans(path), 10))
    print("  One history  ", measure(
        lambda: get_detailed_scan_history("host0.test", db_path=path), total // 10
    ))


if __name__ == "__main__":
    print(f"Python {platform.python_version()} | SQLite {sqlite3.sqlite_version}")
    print("Local reads only | 3 warmups + 40 timed runs per operation")
    with TemporaryDirectory() as folder:
        for size in (100, 1000, 10000):
            benchmark(Path(folder) / f"{size}.db", size)
