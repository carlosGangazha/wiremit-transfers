from typing import Optional

import psycopg
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .db import database_url, get_conn
from .fees import calculate_fee
from .schemas import (
    CreateTransferRequest,
    ErrorResponse,
    HealthResponse,
    TransferResponse,
    TransferStatus,
)

app = FastAPI(title="Wiremit Transfers Service")


# ---------- error handlers ----------

@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    if any(e["type"] == "json_invalid" for e in exc.errors()):
        return JSONResponse(status_code=400, content={"error": "request body is not valid JSON"})
    messages = []
    for e in exc.errors():
        field = ".".join(str(p) for p in e["loc"] if p not in ("body", "path", "query"))
        msg = e["msg"].removeprefix("Value error, ")
        messages.append(f"{field or 'request'}: {msg}")
    return JSONResponse(status_code=400, content={"error": "; ".join(messages)})


@app.exception_handler(StarletteHTTPException)
async def http_handler(request: Request, exc: StarletteHTTPException):
    return JSONResponse(status_code=exc.status_code, content={"error": exc.detail})


@app.exception_handler(psycopg.OperationalError)
async def db_unavailable_handler(request: Request, exc: psycopg.OperationalError):
    return JSONResponse(status_code=503, content={"error": "database unavailable"})


# ---------- health ----------

@app.get("/health", response_model=HealthResponse, tags=["health"])
def health():
    try:
        with psycopg.connect(database_url(), connect_timeout=3) as conn:
            conn.execute("SELECT 1")
    except Exception:
        raise HTTPException(503, "database unreachable")
    return {"status": "ok"}


# ---------- transfers ----------

@app.post(
    "/transfers",
    status_code=201,
    response_model=TransferResponse,
    responses={400: {"model": ErrorResponse}},
    tags=["transfers"],
)
def create_transfer(body: CreateTransferRequest, conn=Depends(get_conn)):
    if not conn.execute(
        "SELECT 1 FROM customers WHERE id = %s", (body.customer_id,)
    ).fetchone():
        raise HTTPException(400, f"customer {body.customer_id} does not exist")

    if not conn.execute(
        "SELECT 1 FROM recipients WHERE id = %s AND customer_id = %s",
        (body.recipient_id, body.customer_id),
    ).fetchone():
        raise HTTPException(
            400,
            f"recipient {body.recipient_id} does not belong to customer {body.customer_id}",
        )

    fee = calculate_fee(body.amount)
    row = conn.execute(
        """
        INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status)
        VALUES (%s, %s, %s, %s, %s, 'PENDING')
        RETURNING *
        """,
        (body.customer_id, body.recipient_id, body.amount, fee, body.amount + fee),
    ).fetchone()
    conn.commit()
    return row


@app.get(
    "/transfers/{transfer_id}",
    response_model=TransferResponse,
    responses={404: {"model": ErrorResponse}},
    tags=["transfers"],
)
def get_transfer(transfer_id: int, conn=Depends(get_conn)):
    row = conn.execute("SELECT * FROM transfers WHERE id = %s", (transfer_id,)).fetchone()
    if not row:
        raise HTTPException(404, f"transfer {transfer_id} not found")
    return row


@app.patch(
    "/transfers/{transfer_id}/cancel",
    response_model=TransferResponse,
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
    tags=["transfers"],
)
def cancel_transfer(transfer_id: int, conn=Depends(get_conn)):
    # One atomic conditional UPDATE: two concurrent cancels can't both succeed.
    row = conn.execute(
        """
        UPDATE transfers SET status = 'CANCELLED'
        WHERE id = %s AND status = 'PENDING'
        RETURNING *
        """,
        (transfer_id,),
    ).fetchone()
    if row:
        conn.commit()
        return row

    existing = conn.execute(
        "SELECT status FROM transfers WHERE id = %s", (transfer_id,)
    ).fetchone()
    if not existing:
        raise HTTPException(404, f"transfer {transfer_id} not found")
    raise HTTPException(
        409, f"only PENDING transfers can be cancelled (current status: {existing['status']})"
    )


# ---------- customers ----------

@app.get(
    "/customers/{customer_id}/transfers",
    response_model=list[TransferResponse],
    responses={400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    tags=["customers"],
)
def list_customer_transfers(
    customer_id: int,
    status: Optional[TransferStatus] = None,
    conn=Depends(get_conn),
):
    if not conn.execute("SELECT 1 FROM customers WHERE id = %s", (customer_id,)).fetchone():
        raise HTTPException(404, f"customer {customer_id} not found")

    sql = "SELECT * FROM transfers WHERE customer_id = %s"
    params: list = [customer_id]
    if status:
        sql += " AND status = %s"
        params.append(status.value)
    sql += " ORDER BY created_at DESC, id DESC"

    return conn.execute(sql, params).fetchall()