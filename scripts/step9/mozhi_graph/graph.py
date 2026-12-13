"""The graph and the entry point.

    from mozhi_hybrid import flow
    app = MozhiGraph(flow.from_phase8(phase8_services))     # full pipeline
    app = MozhiGraph(rules_only_services(kb))               # laptop: built-in rules and templates only
    response = app.check("...")                             # mozhi.response/1; errors are returned, not raised
"""
from __future__ import annotations

import threading
import uuid

from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context

from mozhi_hybrid import flow as FL

from . import nodes as N
from . import response as R
from .state import GraphContext, Limits, MozhiState
from .worker import LLMWorker


def build_graph():
    g = StateGraph(MozhiState, context_schema=GraphContext)
    for f in (N.validate_input, N.classify, N.apply_rules, N.reclassify, N.retrieve, N.correct_llm, N.rules_only, N.merge_validate,
              N.explain, N.assemble, N.respond):
        g.add_node(f.__name__, f)
    g.add_edge(START, "validate_input")
    g.add_conditional_edges("validate_input", N.route_after_input, ["classify", "respond"])
    g.add_edge("classify", "apply_rules")
    g.add_conditional_edges("apply_rules", N.route_after_rules, ["reclassify", "retrieve"])
    g.add_edge("reclassify", "retrieve")
    g.add_conditional_edges("retrieve", N.route_after_retrieval, ["correct_llm", "rules_only"])
    g.add_conditional_edges("correct_llm", N.route_after_llm, ["merge_validate", "rules_only"])
    g.add_edge("rules_only", "merge_validate")
    g.add_conditional_edges("merge_validate", N.route_after_merge, ["explain", "assemble"])
    g.add_edge("explain", "assemble")
    g.add_edge("assemble", "respond")
    g.add_edge("respond", END)
    return g.compile(name="mozhi")                                    # no checkpointer: user sentences are not stored


def rules_only_services(kb) -> FL.Services:
    return FL.Services(None, None, None, None, kb, None)


class MozhiGraph:
    def __init__(self, services, limits: Limits | None = None, worker: LLMWorker | None = None):
        self.context = GraphContext(services, worker or LLMWorker(), limits or Limits())
        self.graph, self._lock = build_graph(), threading.Lock()

    def check(self, text, request_id: str | None = None) -> dict:
        rid = request_id or uuid.uuid4().hex
        with self._lock:                                              # the models are shared: one request at a time
            try:
                with tracing_context(enabled=False):                  # never send user text to LangSmith, whatever the environment says
                    s = self.graph.invoke({"text": text, "request_id": rid}, config={"recursion_limit": 25}, context=self.context)
                return s["response"]
            except Exception as e:  # noqa: BLE001
                return R.failed(rid, text, "internal_error", N.failure("graph", e), self.context.services)
