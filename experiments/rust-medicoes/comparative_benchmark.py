"""Executa cada motor num processo próprio com amostragem de memória a 5 ms."""

import argparse
import asyncio
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import resource
from statistics import mean, median
import subprocess
import sys
import tempfile
from threading import Event, Thread
from time import perf_counter, process_time

import psutil

from benchmark import create_dataset
from comparison import pyo3_batched, read_input, summarize

SIZES = (10_000, 100_000, 500_000, 1_000_000, 5_000_000)
DIRECT = ("python", "numpy", "polars", "pyo3", "cli")
METHODS = (*DIRECT, *(f"asgi-{name}" for name in DIRECT[:-1]), "pyo3-attached", "pyo3-batches")
ROOT = Path(__file__).resolve().parent


def async_operation(backend, data, workers):
    import httpx
    from http_demo import app

    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://ensaio") as client:
            async def request():
                response = await client.post(f"/ensaio/{backend}", content=data)
                response.raise_for_status()
                return tuple(response.json().values())

            return await asyncio.gather(*(request() for _ in range(workers)))

    return asyncio.run(run())


def operation(method, data, workers, pool, phases=None, batch_bytes=262_144):
    if method.startswith("asgi-"):
        return async_operation(method.removeprefix("asgi-"), data, workers)

    def execute(_):
        if method == "cli":
            output = subprocess.run([ROOT / "target/release/sscix-medicoes"], input=data,
                                    check=True, capture_output=True).stdout
            return tuple(map(int, output.split(b",")))
        if method == "pyo3-batches":
            return pyo3_batched(data, batch_bytes)
        if method == "pyo3-attached":
            from sscix_medicoes_native import summarize_attached
            return summarize_attached(data)
        return summarize(data, method, timings=phases, batch_bytes=batch_bytes)

    return list(pool.map(execute, range(workers))) if pool else [execute(None)]


def cpu_seconds():
    children = resource.getrusage(resource.RUSAGE_CHILDREN)
    return process_time() + children.ru_utime + children.ru_stime


def sample_memory(stop, samples):
    process = psutil.Process()
    while not stop.is_set():
        rss = process.memory_info().rss
        for child in process.children():
            try:
                rss += child.memory_info().rss
            except psutil.NoSuchProcess:
                pass
        samples.append(rss / 2**20)
        stop.wait(0.005)


def run_measurement(method, data, rows, workers, repetitions, expected, batch_bytes=262_144):
    pool = ThreadPoolExecutor(max_workers=workers) if workers > 1 and not method.startswith("asgi-") else None
    try:
        if operation(method, data, workers, pool, batch_bytes=batch_bytes) != [expected] * workers:
            raise ValueError("Saída do aquecimento divergente")
        samples = []
        phases = []
        wall_times = []
        cpu_times = []
        stop = Event()
        sampler = Thread(target=sample_memory, args=(stop, samples))
        sampler.start()
        try:
            for _ in range(repetitions):
                stages = {}
                cpu = cpu_seconds()
                started = perf_counter()
                result = operation(method, data, workers, pool, stages if workers == 1 else None, batch_bytes)
                wall_times.append(perf_counter() - started)
                cpu_times.append(cpu_seconds() - cpu)
                if result != [expected] * workers:
                    raise ValueError("Resultado divergente")
                phases.append(stages)
        finally:
            stop.set()
            sampler.join()
    finally:
        if pool:
            pool.shutdown()
    wall_times.sort()
    return {
        "method": method, "rows": rows, "workers": workers, "n": repetitions, "batch_bytes": batch_bytes,
        "p50_ms": median(wall_times) * 1000,
        "p95_ms": wall_times[math.ceil(.95 * repetitions) - 1] * 1000 if repetitions >= 20 else None,
        "p99_ms": wall_times[math.ceil(.99 * repetitions) - 1] * 1000 if repetitions >= 100 else None,
        "rows_s": rows * workers / median(wall_times),
        "cpu_ms": median(cpu_times) * 1000,
        "rss_mean_mib": mean(samples), "rss_sample_peak_mib": max(samples),
        "phase_ms": {key: median(p[key] for p in phases) * 1000 for key in phases[0]},
    }


def overhead(path, data):
    from sscix_medicoes_native import input_length

    source = bytearray(data)
    result = summarize(data, "pyo3")
    payload = dict(zip(("count", "sum", "sum_squares", "min", "max"), result))
    timings = {}
    for label, func, repeat in [
        ("warm_file_read_ms", lambda: read_input_file(path), 9),
        ("python_to_rust_probe_ns", lambda: probe(input_length, data), 9),
        ("bytearray_to_bytes_ms", lambda: bytes(source), 9),
        ("json_serialization_us", lambda: serialize(payload), 9),
    ]:
        readings = []
        func()
        for _ in range(repeat):
            start = perf_counter()
            func()
            readings.append(perf_counter() - start)
        timings[label] = median(readings) * (1000 if not label.endswith("_ns") else 10_000)
    return timings


def probe(input_length, data):
    for _ in range(100_000):
        input_length(data)


def serialize(payload):
    for _ in range(1000):
        json.dumps(payload, separators=(",", ":"))


def read_input_file(path):
    with path.open("rb") as file:
        return read_input(file)


def run_lane(method, datasets):
    for rows in (1_000_000,) if method == "pyo3-batches" else SIZES:
        path = datasets / f"{rows}.csv"
        data = read_input_file(path)
        expected = tuple(map(int, path.with_suffix(".txt").read_text().split(",")))
        if method not in {"pyo3-attached", "pyo3-batches"}:
            repeats = 20 if rows <= 100_000 else 7 if rows <= 1_000_000 else 5
            print(json.dumps(run_measurement(method, data, rows, 1, repeats, expected)), flush=True)
        if rows == 1_000_000:
            if method != "pyo3-batches":
                print(json.dumps(run_measurement(method, data, rows, 4, 5, expected)), flush=True)
            if method in {"numpy", "polars", "pyo3-batches"}:
                sizes = (65_536, 262_144, 1_048_576) if method == "pyo3-batches" else (65_536, 1_048_576)
                for batch_size in sizes:
                    result = run_measurement(method, data, rows, 1, 5, expected, batch_size)
                    print(json.dumps(result), flush=True)
            if method == "pyo3":
                print(json.dumps({"overhead": overhead(path, data)}), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--lane", choices=METHODS)
    parser.add_argument("--datasets", type=Path)
    args = parser.parse_args()
    if args.lane:
        run_lane(args.lane, args.datasets)
        return

    with tempfile.TemporaryDirectory() as directory:
        datasets = Path(directory)
        for rows in SIZES:
            path = datasets / f"{rows}.csv"
            path.with_suffix(".txt").write_bytes(create_dataset(path, rows))
        for method in METHODS:
            subprocess.run([sys.executable, __file__, "--lane", method, "--datasets", directory], check=True)


if __name__ == "__main__":
    main()
