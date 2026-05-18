# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/tools/base_tool.py
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, TypedDict

from pydantic import BaseModel, Field

from zeus_eval.datamodel.json_schema import validate_schema_dict
from zeus_eval.datamodel.tool_id import ZeusBuiltInToolId, ToolId


class ToolFunction(TypedDict):
    """Typed dict for the function definition within a tool call definition."""

    name: str
    description: str
    parameters: Dict[str, Any]


class ToolCallDefinition(TypedDict):
    """Typed dict for OpenAI-compatible tool call definitions."""

    type: str  # Must be "function"
    function: ToolFunction


@dataclass
class ToolCallContext:
    """Context passed to tools when they are called, containing information from the calling task."""

    """Used for Zeus Tasks as Tools, to know if the tool call should save the task run it invoked to that task's Dataset."""
    allow_saving: bool = True


class ToolCallResult(BaseModel):
    output: str
    is_error: bool = Field(
        default=False,
        description="Whether the tool call returned an error. When True, output contains the error text for model consumption.",
    )
    error_message: str | None = Field(
        default=None,
        description="Human-readable error message, set when is_error is True.",
    )


class ZeusToolInterface(ABC):
    """
    Abstract interface defining the core API that all Zeus tools must implement.
    This ensures consistency across all tool implementations.
    """

    @abstractmethod
    async def run(
        self, context: ToolCallContext | None = None, **kwargs
    ) -> ToolCallResult:
        """Execute the tool with the given parameters and calling context if provided."""
        pass

    @abstractmethod
    async def toolcall_definition(self) -> ToolCallDefinition:
        """Return the OpenAI-compatible tool definition for this tool."""
        pass

    @abstractmethod
    async def id(self) -> ToolId:
        """Return a unique identifier for this tool."""
        pass

    @abstractmethod
    async def name(self) -> str:
        """Return the tool name (function name) of this tool."""
        pass

    @abstractmethod
    async def description(self) -> str:
        """Return a description of what this tool does."""
        pass


class UnmanagedZeusTool(ZeusToolInterface):
    """
    Helper for tools passed via ``AdapterConfig.unmanaged_tools`` (SDK-injected, not from the
    Zeus tool registry). Use a :class:`~zeus_eval.datamodel.tool_id.ToolId` with prefix
    ``zeus_unmanaged::<id>`` (see :func:`~zeus_eval.datamodel.tool_id.build_zeus_unmanaged_tool_id`).
    Subclass and override :meth:`run` for in-adapter execution when ``return_on_tool_call`` is
    False; default :meth:`run` raises (use ``return_on_tool_call`` and resume with tool results
    in ``prior_trace``, or provide a subclass that implements :meth:`run`).
    """

    def __init__(
        self,
        tool_id: ToolId,
        name: str,
        description: str,
        parameters_schema: Dict[str, Any],
    ):
        validate_schema_dict(parameters_schema)
        self._tool_id = tool_id
        self._name = name
        self._description = description
        self._parameters_schema = parameters_schema

    async def id(self) -> ToolId:
        return self._tool_id

    async def name(self) -> str:
        return self._name

    async def description(self) -> str:
        return self._description

    async def toolcall_definition(self) -> ToolCallDefinition:
        return {
            "type": "function",
            "function": {
                "name": await self.name(),
                "description": await self.description(),
                "parameters": self._parameters_schema,
            },
        }

    async def run(
        self, context: ToolCallContext | None = None, **kwargs
    ) -> ToolCallResult:
        raise RuntimeError(
            "This tool is supplied as an unmanaged ZeusTool for API tool definitions only; "
            "the Zeus adapter does not execute it when return_on_tool_call is True."
        )


class ZeusTool(ZeusToolInterface):
    """
    Base helper class that provides common functionality for tool implementations.
    Subclasses only need to implement run() and provide tool configuration.
    """

    def __init__(
        self,
        tool_id: ZeusBuiltInToolId,
        name: str,
        description: str,
        parameters_schema: Dict[str, Any],
    ):
        self._id = tool_id
        self._name = name
        self._description = description
        validate_schema_dict(parameters_schema)
        self._parameters_schema = parameters_schema

    async def id(self) -> ZeusBuiltInToolId:
        return self._id

    async def name(self) -> str:
        return self._name

    async def description(self) -> str:
        return self._description

    async def toolcall_definition(self) -> ToolCallDefinition:
        """Generate OpenAI-compatible tool definition."""
        return {
            "type": "function",
            "function": {
                "name": await self.name(),
                "description": await self.description(),
                "parameters": self._parameters_schema,
            },
        }

    @abstractmethod
    async def run(
        self, context: ToolCallContext | None = None, **kwargs
    ) -> ToolCallResult:
        """Subclasses must implement the actual tool logic."""
        pass
