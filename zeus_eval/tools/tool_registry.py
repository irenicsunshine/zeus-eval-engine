# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/tools/tool_registry.py
from zeus_eval.datamodel.rag import RagConfig
from zeus_eval.datamodel.task import Task
from zeus_eval.datamodel.tool_id import (
    ZEUS_TASK_TOOL_ID_PREFIX,
    MCP_LOCAL_TOOL_ID_PREFIX,
    MCP_REMOTE_TOOL_ID_PREFIX,
    RAG_TOOL_ID_PREFIX,
    SKILL_TOOL_ID_PREFIX,
    ZeusBuiltInToolId,
    zeus_task_server_id_from_tool_id,
    mcp_server_and_tool_name_from_id,
    rag_config_id_from_id,
)
from zeus_eval.tools.base_tool import ZeusToolInterface, ToolCallDefinition
from zeus_eval.tools.built_in_tools.zeus_api_call_tool import ZeusApiCallTool
from zeus_eval.tools.built_in_tools.math_tools import (
    AddTool,
    DivideTool,
    MultiplyTool,
    SubtractTool,
)
from zeus_eval.tools.zeus_task_tool import ZeusTaskTool
from zeus_eval.tools.mcp_server_tool import MCPServerTool
from zeus_eval.utils.config import Config
from zeus_eval.utils.exhaustive_error import raise_exhaustive_enum_error


def tool_from_id(tool_id: str, task: Task | None = None) -> ZeusToolInterface:
    """
    Get a tool from its ID.
    """
    # Check built-in tools
    if tool_id in [member.value for member in ZeusBuiltInToolId]:
        typed_tool_id = ZeusBuiltInToolId(tool_id)
        match typed_tool_id:
            case ZeusBuiltInToolId.ADD_NUMBERS:
                return AddTool()
            case ZeusBuiltInToolId.SUBTRACT_NUMBERS:
                return SubtractTool()
            case ZeusBuiltInToolId.MULTIPLY_NUMBERS:
                return MultiplyTool()
            case ZeusBuiltInToolId.DIVIDE_NUMBERS:
                return DivideTool()
            case ZeusBuiltInToolId.CALL_ZEUS_API:
                api_base_url = Config.shared().zeus_local_api_base_url()
                if not api_base_url:
                    raise ValueError(
                        "zeus_local_api_base_url is not configured. The server must set this before starting."
                    )
                return ZeusApiCallTool(api_base_url=api_base_url)
            case _:
                raise_exhaustive_enum_error(typed_tool_id)

    # Check if this looks like an MCP or Zeus Task tool ID that requires a project
    is_mcp_tool = is_mcp_tool_id(tool_id)
    is_zeus_task_tool = tool_id.startswith(ZEUS_TASK_TOOL_ID_PREFIX)

    if is_mcp_tool or is_zeus_task_tool:
        project = task.parent_project() if task is not None else None
        if project is None or project.id is None:
            raise ValueError(
                f"Unable to resolve tool from id: {tool_id}. Requires a parent project/task."
            )

        # Check MCP Server Tools
        if is_mcp_tool:
            # Get the tool server ID and tool name from the ID
            tool_server_id, tool_name = mcp_server_and_tool_name_from_id(
                tool_id
            )  # Fixed function name

            server = next(
                (
                    server
                    for server in project.external_tool_servers()
                    if server.id == tool_server_id
                ),
                None,
            )
            if server is None:
                raise ValueError(
                    f"External tool server not found: {tool_server_id} in project ID {project.id}"
                )

            return MCPServerTool(server, tool_name)

        # Check Zeus Task Tools
        if is_zeus_task_tool:
            server_id = zeus_task_server_id_from_tool_id(tool_id)

            server = next(
                (
                    server
                    for server in project.external_tool_servers()
                    if server.id == server_id
                ),
                None,
            )
            if server is None:
                raise ValueError(
                    f"Zeus Task External tool server not found: {server_id} in project ID {project.id}"
                )

            return ZeusTaskTool(project.id, tool_id, server)

    elif tool_id.startswith(RAG_TOOL_ID_PREFIX):
        project = task.parent_project() if task is not None else None
        if project is None:
            raise ValueError(
                f"Unable to resolve tool from id: {tool_id}. Requires a parent project/task."
            )

        rag_config_id = rag_config_id_from_id(tool_id)
        rag_config = RagConfig.from_id_and_parent_path(rag_config_id, project.path)
        if rag_config is None:
            raise ValueError(
                f"RAG config not found: {rag_config_id} in project {project.id} for tool {tool_id}"
            )

        # Lazy import to avoid circular dependency
        from zeus_eval.tools.rag_tools import RagTool

        return RagTool(tool_id, rag_config)

    elif tool_id.startswith(SKILL_TOOL_ID_PREFIX):
        raise ValueError(
            f"Skill tool IDs are resolved by the adapter, not tool_from_id: {tool_id}"
        )

    raise ValueError(f"Tool ID {tool_id} not found in tool registry")


async def tool_definitions_from_ids(
    tool_ids: list[str], task: Task | None = None
) -> list[ToolCallDefinition]:
    """
    Get OpenAI-compatible tool definitions from a list of tool IDs.
    """
    tool_definitions = []
    for tool_id in tool_ids:
        try:
            tool = tool_from_id(tool_id, task)
            tool_def = await tool.toolcall_definition()
            tool_definitions.append(tool_def)
        except Exception as e:
            raise ValueError(
                f"Failed to get tool definition for tool ID: {tool_id}. Original error: {e}"
            )
    return tool_definitions


def is_mcp_tool_id(tool_id: str) -> bool:
    return tool_id.startswith((MCP_REMOTE_TOOL_ID_PREFIX, MCP_LOCAL_TOOL_ID_PREFIX))
