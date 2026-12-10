"""Benchmark Linux em processos novos, com ficheiros sintéticos partilhados."""

import argparse
import math
import os
from pathlib import Path
import platform
from concurrent.futures import ThreadPoolExecutor
from statistics import median
import subprocess
import sys
import tempfile
from time import perf_counter


def measure(command, dataset):
    with dataset.open("rb") as source, tempfile.TemporaryFile() as output:
        started = perf_counter()
        with subprocess.Popen(command, stdin=source, stdout=output) as process:
            _, status, usage = os.wait4(process.pid, 0)
            process.returncode = os.waitstatus_to_exitcode(status)
            duration = perf_counter() - started
            if process.returncode:
                raise RuntimeError(f"processo terminou com código {process.returncode}")
        output.seek(0)
        return duration, usage.ru_utime + usage.ru_stime, usage.ru_maxrss, output.read()


def check_contract(commands):
    fixtures = [
        (b"100\r\n-200\n50", b"3,-50,52500,-200,100\n"),
        (b"-1000000\n1000000\n", b"2,0,2000000000000,-1000000,1000000\n"),
        (b"0" * 31 + b"\n", b"1,0,0,0,0\n"),
        (b"", None),
        (b"\n", None),
        (b"+3\n", None),
        (b" 3\n", None),
        (b"3.1\n", None),
        (b"3,1\n", None),
        (b"\xff\n", None),
        (b"1000001\n", None),
        (b"0" * 32 + b"\n", None),
    ]
    for name, command in commands.items():
        for data, expected in fixtures:
            result = subprocess.run(command, input=data, capture_output=True, timeout=5)
            code = 0 if expected is not None else 2
            if result.returncode != code or result.stdout != (expected or b""):
                raise RuntimeError(f"{name}: contrato divergente para a amostra {data!r}")
    print(f"Contrato: {len(fixtures)} casos validados por implementação", file=sys.stderr)


def values(rows):
    return ((index * 104_729 + 17) % 2_000_001 - 1_000_000 for index in range(rows))


def create_dataset(dataset, rows):
    total = squares = 0
    minimum, maximum = 1_000_000, -1_000_000
    with dataset.open("w", encoding="ascii", newline="\n") as stream:
        for value in values(rows):
            stream.write(f"{value}\n")
            total += value
            squares += value * value
            minimum = min(minimum, value)
            maximum = max(maximum, value)
    return f"{rows},{total},{squares},{minimum},{maximum}\n".encode("ascii")


def benchmark(commands, dataset, rows, workers, rounds, expected):
    batches = {name: [] for name in commands}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for step in range(rounds + 1):
            names = list(commands)
            if step % 2:
                names.reverse()
            for name in names:
                started = perf_counter()
                trials = list(pool.map(lambda _: measure(commands[name], dataset), range(workers)))
                wall = perf_counter() - started
                if any(trial[3] != expected for trial in trials):
                    raise RuntimeError(f"resultado incorrecto em {name}")
                if step:
                    batches[name].append((wall, trials))

    for name, batch in batches.items():
        latencies = sorted(trial[0] for _, trials in batch for trial in trials)
        cpu = median(trial[1] for _, trials in batch for trial in trials)
        rss = max(trial[2] for _, trials in batch for trial in trials)
        throughput = median(workers * rows / wall for wall, _ in batch)
        p95 = latencies[math.ceil(0.95 * len(latencies)) - 1]
        print(f"{rows},{workers},{name},{len(latencies)},{median(latencies)*1000:.2f},"
              f"{p95*1000:.2f},{cpu*1000:.2f},{rss},{throughput:.0f}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("rust_binary", type=Path)
    args = parser.parse_args()
    commands = {
        "Python": [sys.executable, str(Path(__file__).with_name("baseline.py"))],
        "Rust": [str(args.rust_binary.resolve())],
    }
    check_contract(commands)
    print(f"Python {platform.python_version()}, {platform.system()} {platform.machine()}, "
          f"{len(os.sched_getaffinity(0))} CPUs disponíveis", file=sys.stderr)
    print("linhas,processos,implementacao,amostras,p50_ms,p95_ms,cpu_p50_ms,rss_max_kib,linhas_segundo")
    with tempfile.TemporaryDirectory() as folder:
        dataset = Path(folder) / "medicoes.csv"
        for rows in (1_000, 100_000, 1_000_000):
            expected = create_dataset(dataset, rows)
            benchmark(commands, dataset, rows, 1, 11, expected)
        benchmark(commands, dataset, rows, 4, 5, expected)


if __name__ == "__main__":
    main()
