# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/tools/__init__.py
from zeus_eval.tools.base_tool import ZeusTool, ZeusToolInterface, UnmanagedZeusTool

# tool_from_id pulls in ZeusApiCallTool which requires `jq` — not needed in eval-only mode
try:
    from zeus_eval.tools.tool_registry import tool_from_id
except (ImportError, ModuleNotFoundError):
    tool_from_id = None  # type: ignore[assignment]

__all__ = [
    "ZeusTool",
    "ZeusToolInterface",
    "UnmanagedZeusTool",
    "tool_from_id",
]
