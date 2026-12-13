"""MOZHI 9.0.0: the 8.2.0 pipeline as a LangGraph graph, with fallbacks and one response format for the dashboard.

Imports mozhi_hybrid 8.2.0 without changing it. While every component works, `response["result"]` is exactly the
8.2.0 output (mozhi.output/3); tests and parity.py check this.
"""
__version__ = "9.0.0"
PIPELINE_VERSION = "8.2.0"
