"""Comparação experimental com o contrato do CLI de medições."""

from io import BytesIO
import re
from time import perf_counter

import baseline

MAX_ROWS = 5_000_000
MAX_BYTES = MAX_ROWS * 32
BATCH_BYTES = 262_144
INTEGER = re.compile(rb"-?0*[0-9]{1,7}")
COMPLETE_ROWS = re.compile(rb"(?:(?=[^\n]{1,31}\n)-?0*[0-9]{1,7}\r?\n)+")


def read_input(source):
    data = source.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("ficheiro demasiado grande")
    return data


def blocks(data, batch_bytes):
    if batch_bytes < 32:
        raise ValueError("lote demasiado pequeno")
    start = 0
    while start < len(data):
        end = min(start + batch_bytes, len(data))
        if end < len(data):
            end = data.rfind(b"\n", start, end) + 1
            if end <= start:
                raise ValueError("linha demasiado longa")
        yield data[start:end]
        start = end


def validated_blocks(data, batch_bytes):
    count = 0
    for block in blocks(data, batch_bytes):
        complete = block
        tail = b""
        if not block.endswith(b"\n"):
            head, separator, tail = block.rpartition(b"\n")
            complete = head + separator
        if (complete and not COMPLETE_ROWS.fullmatch(complete)) or (
            tail and (len(tail) > 32 or not INTEGER.fullmatch(tail.removesuffix(b"\r")))
        ):
            raise ValueError("medição inválida ou linha demasiado longa")
        count += complete.count(b"\n") + bool(tail)
        if count > MAX_ROWS:
            raise ValueError("limite de medições excedido")
        yield block


def vectorized(data, backend, timings=None, batch_bytes=BATCH_BYTES):
    if backend == "numpy":
        import numpy as np

        def reduce_batch(values):
            return int(values.sum()), int(np.dot(values, values))

        def parse(block):
            return np.fromstring(block, dtype=np.int64, sep=" ")

    else:
        import polars as pl

        def parse(block):
            return pl.read_csv(block, has_header=False, schema={"value": pl.Int64})["value"]

        def reduce_batch(values):
            return values.sum(), (values * values).sum()

    count = total = squares = 0
    minimum, maximum = 1_000_000, -1_000_000
    chunks = validated_blocks(data, batch_bytes)
    while True:
        started = perf_counter()
        block = next(chunks, None)
        if block is None:
            break
        validated = perf_counter()
        values = parse(block)
        parsed = perf_counter()
        low, high = int(values.min()), int(values.max())
        if low < -1_000_000 or high > 1_000_000:
            raise ValueError("medição fora do intervalo")
        ranged = perf_counter()
        subtotal, subsquares = reduce_batch(values)
        calculated = perf_counter()
        if timings is not None:
            for key, elapsed in (
                ("validation", validated - started + ranged - parsed),
                ("conversion", parsed - validated),
                ("calculation", calculated - ranged),
            ):
                timings[key] = timings.get(key, 0) + elapsed
        count += len(values)
        total += subtotal
        squares += subsquares
        minimum = min(minimum, low)
        maximum = max(maximum, high)

    if not count:
        raise ValueError("ficheiro vazio")
    return count, total, squares, minimum, maximum


def summarize(data, backend, *, timings=None, batch_bytes=BATCH_BYTES):
    if not isinstance(data, bytes):
        raise TypeError("a entrada deve ser bytes")
    if len(data) > MAX_BYTES:
        raise ValueError("ficheiro demasiado grande")
    if backend == "python":
        return tuple(map(int, baseline.summarize(BytesIO(data)).split(",")))
    if backend in {"numpy", "polars"}:
        return vectorized(data, backend, timings, batch_bytes)
    if backend == "pyo3":
        try:
            from sscix_medicoes_native import summarize as native
        except ImportError as error:
            raise RuntimeError("extensão nativa indisponível") from error
        return native(data)
    raise ValueError("processador desconhecido")


def pyo3_batched(data, batch_bytes):
    """Compara chamadas repetidas à extensão com uma única chamada."""
    count = total = squares = 0
    minimum, maximum = 1_000_000, -1_000_000
    for block in blocks(data, batch_bytes):
        length, subtotal, subsquares, low, high = summarize(block, "pyo3")
        count += length
        if count > MAX_ROWS:
            raise ValueError("limite de medições excedido")
        total += subtotal
        squares += subsquares
        minimum = min(minimum, low)
        maximum = max(maximum, high)
    if not count:
        raise ValueError("ficheiro vazio")
    return count, total, squares, minimum, maximum
