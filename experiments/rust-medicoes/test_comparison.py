from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import subprocess
import sys
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

import comparison
from http_demo import app
import sscix_medicoes_native as native


BACKENDS = ("python", "numpy", "polars", "pyo3")
ROOT = Path(__file__).parent


@pytest.mark.parametrize("backend", BACKENDS)
@pytest.mark.parametrize(("data", "expected"), [
    (b"100\r\n-200\n50", (3, -50, 52500, -200, 100)),
    (b"-1000000\r\n1000000\r", (2, 0, 2_000_000_000_000, -1_000_000, 1_000_000)),
    (b"0" * 30 + b"1\n", (1, 1, 1, 1, 1)),
    (b"-0000000000000\n", (1, 0, 0, 0, 0)),
    (b"1\n" * 200_000, (200_000, 200_000, 200_000, 1, 1)),
])
def test_equivalence(backend, data, expected):
    assert comparison.summarize(data, backend) == expected


@pytest.mark.parametrize("backend", BACKENDS)
@pytest.mark.parametrize("data", [
    b"", b"1\n\n2", b"-", b"+1", b"1,2", b" 3", b"2.0",
    b"1\r2", b"\xff", b"1000001", b"-1000001", b"0" * 32 + b"\n",
])
def test_invalid(backend, data):
    with pytest.raises(ValueError):
        comparison.summarize(data, backend)


def test_bounds_and_io(monkeypatch):
    monkeypatch.setattr(comparison, "MAX_BYTES", 4)
    assert comparison.read_input(BytesIO(b"1\n")) == b"1\n"
    with pytest.raises(ValueError):
        comparison.read_input(BytesIO(b"1\n" * 3))

    class Broken:
        def read(self, limit):
            raise OSError("erro de leitura")

    with pytest.raises(OSError, match="erro de leitura"):
        comparison.read_input(Broken())
    with pytest.raises(ValueError):
        native.summarize(b"0\n" * 5_000_001)


def test_conversion_and_concurrency():
    with pytest.raises(TypeError):
        native.summarize(bytearray(b"1"))
    data = b"12\n" * 100_000
    assert native.input_length(data) == len(data)
    expected = (100_000, 1_200_000, 14_400_000, 12, 12)
    assert native.summarize_attached(data) == expected
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(native.summarize, [data] * 8)) == [expected] * 8


@pytest.mark.parametrize("backend", BACKENDS)
def test_fastapi(backend):
    with TestClient(app) as client:
        route = f"/ensaio/{backend}"
        res = client.post(route, content=b"1\n2")
        assert res.status_code == 200
        assert res.json() == {"count": 2, "sum": 3, "sum_squares": 5, "min": 1, "max": 2}
        assert client.post(route, content=b"1,2").status_code == 422


def test_unavailable_is_explicit(monkeypatch):
    monkeypatch.setitem(sys.modules, "sscix_medicoes_native", None)
    with TestClient(app) as client:
        assert client.post("/ensaio/pyo3", content=b"1").status_code == 503
        assert client.post("/ensaio/python", content=b"1").status_code == 200


def test_original_cli():
    cli = ROOT / "target/release/sscix-medicoes"
    valid = subprocess.run([cli], input=b"100\r\n-200\n50", capture_output=True, check=True)
    assert valid.stdout == b"3,-50,52500,-200,100\n"
    invalid = subprocess.run([cli], input=b"1,2", capture_output=True)
    assert invalid.returncode == 2 and invalid.stdout == b""


def test_pyo3_batches():
    data = b"12\r\n" * 23 + b"-11"
    assert comparison.pyo3_batched(data, 32) == comparison.summarize(data, "python")
    with pytest.raises(ValueError):
        comparison.pyo3_batched(data + b",2", 32)


def test_fastapi_upload_cap(monkeypatch):
    import http_demo

    monkeypatch.setattr(http_demo, "MAX_BYTES", 3)
    with TestClient(app) as client:
        response = client.post("/ensaio/pyo3", content=b"1\n2\n")
    assert response.status_code == 413
