"""RFC 9457 problem details (API §11). Error responses use ``application/problem+json``."""

from __future__ import annotations

from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

PROBLEMS: dict[str, tuple[str, int, str]] = {
    "validation-error": (
        "Request or data validation failed",
        422,
        "The request or the planning data failed validation. `errors[]` lists rule IDs and fields.",
    ),
    "not-assessable": (
        "Insufficient evidence to run",
        422,
        "The planning scenario has blocking data-quality issues or has not been validated.",
    ),
    "comparison-input-mismatch": (
        "Plans built from different inputs",
        409,
        "Only runs with identical input snapshot hashes can be compared (fair comparison).",
    ),
    "not-found": ("Resource not found", 404, "The resource does not exist or is not visible to the caller."),
    "conflict": ("State conflict", 409, "The resource is not in a state that allows this action."),
    "rate-limited": ("Too many requests", 429, "Demo runs are rate limited. Retry after a short pause."),
    "dependency-unavailable": ("Database unavailable", 503, "The database could not be reached."),
    "not-implemented-in-m1": (
        "Not implemented in M1",
        501,
        "This capability is specified but not implemented in the M1 vertical slice.",
    ),
}


class Problem(Exception):
    def __init__(self, code: str, detail: str | None = None, **extra: Any):
        title, status, default_detail = PROBLEMS[code]
        super().__init__(detail or default_detail)
        self.code, self.title, self.status = code, title, status
        self.detail = detail or default_detail
        self.extra = extra


def _body(request: Request, code: str, title: str, status: int, detail: str, extra: dict[str, Any]) -> dict[str, Any]:
    return {
        "type": f"/api/v1/problems/{code}",
        "title": title,
        "status": status,
        "detail": detail,
        "instance": request.url.path,
        "request_id": getattr(request.state, "request_id", None),
        **extra,
    }


async def problem_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, Problem)
    return JSONResponse(
        _body(request, exc.code, exc.title, exc.status, exc.detail, exc.extra),
        status_code=exc.status,
        media_type="application/problem+json",
    )


async def request_validation_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    errors = [
        {"rule_id": "REQUEST", "field": ".".join(str(p) for p in e.get("loc", [])), "message": e.get("msg")}
        for e in exc.errors()
    ]
    title, status, detail = PROBLEMS["validation-error"]
    return JSONResponse(
        _body(request, "validation-error", title, status, detail, {"errors": errors}),
        status_code=status,
        media_type="application/problem+json",
    )


def problem_doc(code: str) -> dict[str, Any]:
    if code not in PROBLEMS:
        raise Problem("not-found", f"No problem type '{code}'")
    title, status, detail = PROBLEMS[code]
    return {"type": f"/api/v1/problems/{code}", "title": title, "status": status, "description": detail}
