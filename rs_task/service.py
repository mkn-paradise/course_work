from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from rs_task.rs import RS, InvalidParams, RSError, TooManyErrors

app = FastAPI(title="Reed-Solomon service")

_codecs: dict[tuple[int, int], RS] = {}


def get_codec(n: int, k: int, m: int) -> RS:
    if m != 8:
        raise InvalidParams("поддерживается только m = 8")
    if (n, k) not in _codecs:
        _codecs[(n, k)] = RS(n, k)
    return _codecs[(n, k)]


class EncodeRequest(BaseModel):
    message: list[int]
    n: int = 255
    k: int = 223
    m: int = 8


class DecodeRequest(BaseModel):
    received: list[int]
    n: int = 255
    k: int = 223
    m: int = 8


@app.exception_handler(TooManyErrors)
async def too_many_errors_handler(request: Request, exc: TooManyErrors):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(RSError)
async def rs_error_handler(request: Request, exc: RSError):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError):
    text = "; ".join(
        f"{'.'.join(str(x) for x in e['loc'])}: {e['msg']}" for e in exc.errors()
    )
    return JSONResponse(status_code=422, content={"detail": f"Некорректный запрос: {text}"})


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/encode")
def encode(req: EncodeRequest):
    codec = get_codec(req.n, req.k, req.m)
    codeword = codec.encode(req.message)
    return {"codeword": codeword, "codeword_hex": bytes(codeword).hex()}


@app.post("/decode")
def decode(req: DecodeRequest):
    codec = get_codec(req.n, req.k, req.m)
    codeword, positions = codec.decode(req.received)
    message = codeword[:codec.k]
    return {
        "message": message,
        "message_hex": bytes(message).hex(),
        "codeword": codeword,
        "codeword_hex": bytes(codeword).hex(),
        "errors_corrected": len(positions),
        "error_positions": positions,
    }
