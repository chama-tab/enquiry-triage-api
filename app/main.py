"""Enquiry Triage API.

POST /triage  -> classify an estate/letting agent enquiry, pull out the details, draft a reply.
GET  /health  -> liveness check.
Interactive docs at /docs.
"""
import logging
import os
from collections.abc import Callable

from fastapi import Depends, FastAPI, Header, HTTPException

from .models import Enquiry, Triage
from .rules import triage_rules

log = logging.getLogger("triage")
app = FastAPI(
    title="Enquiry Triage API",
    version="0.1.0",
    description="Sorts incoming estate and letting agent enquiries, pulls out the details and drafts a reply for a human to approve.",
)

Triager = Callable[[Enquiry], Triage]


def get_triager() -> Triager:
    """Claude if a key is configured, otherwise the offline rules engine."""
    if os.environ.get("ANTHROPIC_API_KEY"):
        from .llm import ClaudeTriager

        llm = ClaudeTriager()

        def with_fallback(e: Enquiry) -> Triage:
            try:
                return llm(e)
            except Exception:  # model down, bad output: never lose the enquiry
                log.exception("LLM triage failed, falling back to rules")
                return triage_rules(e)

        return with_fallback
    return triage_rules


def check_key(x_api_key: str | None = Header(default=None)) -> None:
    expected = os.environ.get("TRIAGE_API_KEY")
    if expected and x_api_key != expected:
        raise HTTPException(status_code=401, detail="Missing or wrong X-API-Key header")


@app.get("/health")
def health() -> dict:
    return {"ok": True, "engine": "claude" if os.environ.get("ANTHROPIC_API_KEY") else "rules"}


@app.post("/triage", response_model=Triage, dependencies=[Depends(check_key)])
def triage(enquiry: Enquiry, triager: Triager = Depends(get_triager)) -> Triage:
    return triager(enquiry)
