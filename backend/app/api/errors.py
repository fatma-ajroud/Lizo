"""Turn a refused file into an answer that programs and people can read."""

from fastapi import Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.extraction.intake import RejectedFile, Rejection

STATUS_CODES = {
    Rejection.NOT_A_PDF: 415,
    Rejection.LOCKED: 422,
    Rejection.DAMAGED: 422,
    Rejection.TOO_LARGE: 413,
    Rejection.TOO_MANY_PAGES: 422,
}


class RejectionBody(BaseModel):
    code: Rejection
    message: str


def answer_rejected_file(_: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, RejectedFile)
    body = RejectionBody(code=error.code, message=error.message)
    return JSONResponse(body.model_dump(mode="json"), STATUS_CODES[error.code])
