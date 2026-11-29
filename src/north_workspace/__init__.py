"""north-workspace-agent: a North-style enterprise workspace agent.

One employee request at a fictional regulated bank (Meridian Bank) goes
through governed search over a synthetic corpus, a Plan-and-Execute /
ReAct planner, exactly three MCP-style tools, a deterministic
allow/hold/block gate, and two human gates before anything is filed.
Everything is synthetic, deterministic and offline: the model layer is
a stub, spend is $0.00, and no real Cohere (or any other) API is called.
"""

__all__ = ["__version__"]
__version__ = "0.1.0"
