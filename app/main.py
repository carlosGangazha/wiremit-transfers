import psycopg
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from .db import database_url

app = FastAPI(title="Wiremit Transfers Service")

@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    # FastAPI returns 422 by default; the brief asks for 400 with a clear message.
    messages = []
    for e in exc.errors():
        field = ".".join(str(p) for p in e["loc"] if p not in ("body", "path", "query"))
        messages.append(f"{field or 'request'}: {e['msg']}")
    return JSONResponse(status_code=400, content={"error": "; ".join(messages)})


@app.exception_handler(HTTPException)
async def http_handler(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"error": exc.detail})


@app.get("/health")
def health():
    try:
        with psycopg.connect(database_url(), connect_timeout=3) as conn:
            conn.execute("SELECT 1")
    except Exception:
        raise HTTPException(503, "database unreachable")
    return {"status": "ok"}