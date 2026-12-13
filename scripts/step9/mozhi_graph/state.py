"""Shared state and run-time context. Models and indexes live in the context, never in the state."""
from __future__ import annotations

import operator
from dataclasses import dataclass, field
from typing import Annotated, TypedDict


class MozhiState(TypedDict, total=False):
    request_id: str
    text: str                     # raw input
    invalid: str | None           # reason code when the input is refused
    normalized: str
    classifier: dict | None       # prediction for the input sentence
    ruled: str                    # sentence after the sandhi rules
    hits: list                    # rule corrections
    remaining: dict | None        # prediction after the rules (what is left for the LLM)
    evidence: dict | None         # retrieval record
    rules: list                   # retrieved rules shown to the LLM
    llm_state: str                # ready | busy | unavailable | not_loaded (decides the route before the LLM)
    llm: dict                     # corrected_text, edits, ok, attempts ...
    merged: dict                  # corrected_text, changes, rejected
    output: dict                  # mozhi.output/3, as 8.2.0 builds it
    response: dict                # mozhi.response/1
    trace: list                   # 8.2.0 node trace (part of mozhi.output/3)
    failures: Annotated[list, operator.add]      # {component, kind, detail}
    path: Annotated[list, operator.add]          # graph nodes in the order they ran
    timings: Annotated[list, operator.add]       # {node, seconds}


@dataclass(frozen=True)
class Limits:
    correct_s: float = 240.0      # one correction (with its single repair)
    explain_s: float = 240.0      # one explanation (with its single repair)
    max_chars: int = 300          # one sentence; longer input was never evaluated


@dataclass
class GraphContext:
    services: object              # mozhi_hybrid.flow.Services; a component that is None counts as not loaded
    worker: object                # worker.LLMWorker
    limits: Limits = field(default_factory=Limits)
