# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/datamodel/tool_id.py
from enum import Enum
from typing import Annotated

from pydantic import AfterValidator

from zeus_eval.datamodel.basemodel import ID_TYPE

ToolId = Annotated[
    str,
    AfterValidator(lambda v: _check_tool_id(v)),
]
"""
A pydantic type that validates strings containing a valid tool ID.

Tool IDs can be one of:
- A zeus built-in tool name: zeus_tool::add_numbers
- A remote MCP tool: mcp::remote::<server_id>::<tool_name>
- A local MCP tool: mcp::local::<server_id>::<tool_name>
- A Zeus task tool: zeus_task::<server_id>
- An SDK / adapter-injected unmanaged tool: zeus_unmanaged::<id> (single slug, not from the registry)
- More coming soon like zeus_project_tool::rag::RAG_CONFIG_ID
"""


class ZeusBuiltInToolId(str, Enum):
    """Built-in tool IDs for Zeus's demo tools."""

    ADD_NUMBERS = "zeus_tool::add_numbers"
    SUBTRACT_NUMBERS = "zeus_tool::subtract_numbers"
    MULTIPLY_NUMBERS = "zeus_tool::multiply_numbers"
    DIVIDE_NUMBERS = "zeus_tool::divide_numbers"
    CALL_ZEUS_API = "zeus_tool::call_zeus_api"


MCP_REMOTE_TOOL_ID_PREFIX = "mcp::remote::"
RAG_TOOL_ID_PREFIX = "zeus_tool::rag::"
MCP_LOCAL_TOOL_ID_PREFIX = "mcp::local::"
ZEUS_TASK_TOOL_ID_PREFIX = "zeus_task::"
SKILL_TOOL_ID_PREFIX = "zeus_tool::skill::"
ZEUS_UNMANAGED_TOOL_ID_PREFIX = "zeus_unmanaged::"


def zeus_unmanaged_tool_slug_from_id(id: str) -> str:
    """
    Parse ``zeus_unmanaged::<slug>`` and return ``slug``.

    Use a unique slug per tool (e.g. ``model_info``, ``myapp_get_user``). Not used by ``tool_from_id``.
    """
    parts = id.split("::")
    if len(parts) != 2 or parts[0] != "zeus_unmanaged":
        raise ValueError(
            f"Invalid zeus_unmanaged tool ID: {id}. Expected format: 'zeus_unmanaged::<slug>'."
        )
    slug = parts[1]
    if not slug.strip():
        raise ValueError(
            f"Invalid zeus_unmanaged tool ID: {id}. Expected format: 'zeus_unmanaged::<slug>'."
        )
    return slug.strip()


def build_zeus_unmanaged_tool_id(unique_id: str) -> str:
    """Construct a tool ID for :class:`zeus_eval.tools.base_tool.UnmanagedZeusTool` and similar."""
    if not unique_id.strip():
        raise ValueError("unique_id must be non-empty")
    if "::" in unique_id:
        raise ValueError("unique_id must not contain '::'")
    return f"{ZEUS_UNMANAGED_TOOL_ID_PREFIX}{unique_id}"


def _check_tool_id(id: str) -> str:
    """
    Check that the tool ID is valid.
    """
    if not id or not isinstance(id, str):
        raise ValueError(f"Invalid tool ID: {id}")

    # Build in tools
    if id in ZeusBuiltInToolId.__members__.values():
        return id

    # MCP remote tools must have format: mcp::remote::<server_id>::<tool_name>
    if id.startswith(MCP_REMOTE_TOOL_ID_PREFIX):
        server_id, tool_name = mcp_server_and_tool_name_from_id(id)
        if not server_id or not tool_name:
            raise ValueError(
                f"Invalid remote MCP tool ID: {id}. Expected format: 'mcp::remote::<server_id>::<tool_name>'."
            )
        return id

    # MCP local tools must have format: mcp::local::<server_id>::<tool_name>
    if id.startswith(MCP_LOCAL_TOOL_ID_PREFIX):
        server_id, tool_name = mcp_server_and_tool_name_from_id(id)
        if not server_id or not tool_name:
            raise ValueError(
                f"Invalid local MCP tool ID: {id}. Expected format: 'mcp::local::<server_id>::<tool_name>'."
            )
        return id

    # RAG tools must have format: zeus_tool::rag::<rag_config_id>
    if id.startswith(RAG_TOOL_ID_PREFIX):
        rag_config_id = rag_config_id_from_id(id)
        if not rag_config_id:
            raise ValueError(
                f"Invalid RAG tool ID: {id}. Expected format: 'zeus_tool::rag::<rag_config_id>'."
            )
        return id

    # Zeus task tools must have format: zeus_task::<server_id>
    if id.startswith(ZEUS_TASK_TOOL_ID_PREFIX):
        server_id = zeus_task_server_id_from_tool_id(id)
        if not server_id:
            raise ValueError(
                f"Invalid Zeus task tool ID: {id}. Expected format: 'zeus_task::<server_id>'."
            )
        return id

    # Skill tools must have format: zeus_tool::skill::<skill_id>
    if id.startswith(SKILL_TOOL_ID_PREFIX):
        skill_id = skill_id_from_tool_id(id)
        if not skill_id:
            raise ValueError(
                f"Invalid skill tool ID: {id}. Expected format: 'zeus_tool::skill::<skill_id>'."
            )
        return id

    # SDK / AdapterConfig.unmanaged_tools — not resolved by tool_from_id
    if id.startswith(ZEUS_UNMANAGED_TOOL_ID_PREFIX):
        zeus_unmanaged_tool_slug_from_id(id)
        return id

    raise ValueError(f"Invalid tool ID: {id}")


def mcp_server_and_tool_name_from_id(id: str) -> tuple[str, str]:
    """
    Get the tool server ID and tool name from the ID.
    """
    parts = id.split("::")
    if len(parts) != 4:
        # Determine if it's remote or local for the error message
        if id.startswith(MCP_REMOTE_TOOL_ID_PREFIX):
            raise ValueError(
                f"Invalid remote MCP tool ID: {id}. Expected format: 'mcp::remote::<server_id>::<tool_name>'."
            )
        elif id.startswith(MCP_LOCAL_TOOL_ID_PREFIX):
            raise ValueError(
                f"Invalid local MCP tool ID: {id}. Expected format: 'mcp::local::<server_id>::<tool_name>'."
            )
        else:
            raise ValueError(
                f"Invalid MCP tool ID: {id}. Expected format: 'mcp::(remote|local)::<server_id>::<tool_name>'."
            )
    return parts[2], parts[3]  # server_id, tool_name


def rag_config_id_from_id(id: str) -> str:
    """
    Get the RAG config ID from the ID.
    """
    parts = id.split("::")
    if not id.startswith(RAG_TOOL_ID_PREFIX) or len(parts) != 3:
        raise ValueError(
            f"Invalid RAG tool ID: {id}. Expected format: 'zeus_tool::rag::<rag_config_id>'."
        )
    return parts[2]


def build_rag_tool_id(rag_config_id: ID_TYPE) -> str:
    """Construct the tool ID for a RAG configuration."""

    return f"{RAG_TOOL_ID_PREFIX}{rag_config_id}"


def build_zeus_task_tool_id(server_id: ID_TYPE) -> str:
    """Construct the tool ID for a Zeus task server."""
    return f"{ZEUS_TASK_TOOL_ID_PREFIX}{server_id}"


def skill_id_from_tool_id(id: str) -> str:
    """Get the skill ID from a skill tool ID."""
    parts = id.split("::")
    if not id.startswith(SKILL_TOOL_ID_PREFIX) or len(parts) != 3:
        raise ValueError(
            f"Invalid skill tool ID: {id}. Expected format: 'zeus_tool::skill::<skill_id>'."
        )
    return parts[2]


def build_skill_tool_id(skill_id: str) -> str:
    """Construct the tool ID for a skill."""
    return f"{SKILL_TOOL_ID_PREFIX}{skill_id}"


def zeus_task_server_id_from_tool_id(tool_id: str) -> str:
    """
    Get the server ID from the tool ID.
    """
    if not tool_id.startswith(ZEUS_TASK_TOOL_ID_PREFIX):
        raise ValueError(
            f"Invalid Zeus task tool ID format: {tool_id}. Expected format: 'zeus_task::<server_id>'."
        )

    # Remove prefix and split on ::
    remaining = tool_id[len(ZEUS_TASK_TOOL_ID_PREFIX) :]
    if not remaining:
        raise ValueError(
            f"Invalid Zeus task tool ID format: {tool_id}. Expected format: 'zeus_task::<server_id>'."
        )
    parts = remaining.split("::")

    if len(parts) != 1 or not parts[0].strip():
        raise ValueError(
            f"Invalid Zeus task tool ID format: {tool_id}. Expected format: 'zeus_task::<server_id>'."
        )

    return parts[0]  # server_id
