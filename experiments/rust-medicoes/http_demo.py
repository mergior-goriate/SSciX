"""Aplicação ASGI de ensaio. Não é importada pela SSciX."""

from functools import partial
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from starlette.concurrency import run_in_threadpool

from comparison import MAX_BYTES, summarize

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
FIELDS = ("count", "sum", "sum_squares", "min", "max")


@app.post("/ensaio/{backend}")
async def measurements(backend: Literal["python", "numpy", "polars", "pyo3"], request: Request):
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > MAX_BYTES:
            raise HTTPException(413, "Ficheiro demasiado grande")
        body.extend(chunk)
    try:
        summary = await run_in_threadpool(partial(summarize, bytes(body), backend))
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    except RuntimeError as error:
        raise HTTPException(503, "Processador indisponível") from error
    return dict(zip(FIELDS, summary, strict=True))
