# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/tools/built_in_tools/math_tools.py
from typing import TypedDict, Union

from zeus_eval.datamodel.tool_id import ZeusBuiltInToolId
from zeus_eval.tools.base_tool import ZeusTool, ToolCallResult


class AddParams(TypedDict):
    a: Union[int, float]
    b: Union[int, float]


class AddTool(ZeusTool):
    """
    A concrete tool that adds two numbers together.
    Demonstrates how to use the ZeusTool base class.
    """

    def __init__(self):
        parameters_schema = {
            "type": "object",
            "properties": {
                "a": {"type": "number", "description": "The first number to add"},
                "b": {"type": "number", "description": "The second number to add"},
            },
            "required": ["a", "b"],
        }

        super().__init__(
            tool_id=ZeusBuiltInToolId.ADD_NUMBERS,
            name="add",
            description="Add two numbers together and return the result",
            parameters_schema=parameters_schema,
        )

    async def run(self, context=None, **kwargs) -> ToolCallResult:
        """Add two numbers and return the result."""
        kwargs = AddParams(**kwargs)  # type: ignore[missing-typed-dict-key]
        a = kwargs["a"]
        b = kwargs["b"]
        return ToolCallResult(output=str(a + b))


class SubtractParams(TypedDict):
    a: Union[int, float]
    b: Union[int, float]


class SubtractTool(ZeusTool):
    """
    A concrete tool that subtracts two numbers.
    """

    def __init__(self):
        parameters_schema = {
            "type": "object",
            "properties": {
                "a": {"type": "number", "description": "The first number (minuend)"},
                "b": {
                    "type": "number",
                    "description": "The second number to subtract (subtrahend)",
                },
            },
            "required": ["a", "b"],
        }

        super().__init__(
            tool_id=ZeusBuiltInToolId.SUBTRACT_NUMBERS,
            name="subtract",
            description="Subtract the second number from the first number and return the result",
            parameters_schema=parameters_schema,
        )

    async def run(self, context=None, **kwargs) -> ToolCallResult:
        """Subtract b from a and return the result."""
        kwargs = SubtractParams(**kwargs)  # type: ignore[missing-typed-dict-key]
        a = kwargs["a"]
        b = kwargs["b"]
        return ToolCallResult(output=str(a - b))


class MultiplyParams(TypedDict):
    a: Union[int, float]
    b: Union[int, float]


class MultiplyTool(ZeusTool):
    """
    A concrete tool that multiplies two numbers together.
    """

    def __init__(self):
        parameters_schema = {
            "type": "object",
            "properties": {
                "a": {"type": "number", "description": "The first number to multiply"},
                "b": {"type": "number", "description": "The second number to multiply"},
            },
            "required": ["a", "b"],
        }

        super().__init__(
            tool_id=ZeusBuiltInToolId.MULTIPLY_NUMBERS,
            name="multiply",
            description="Multiply two numbers together and return the result",
            parameters_schema=parameters_schema,
        )

    async def run(self, context=None, **kwargs) -> ToolCallResult:
        """Multiply two numbers and return the result."""
        kwargs = MultiplyParams(**kwargs)  # type: ignore[missing-typed-dict-key]
        a = kwargs["a"]
        b = kwargs["b"]
        return ToolCallResult(output=str(a * b))


class DivideParams(TypedDict):
    a: Union[int, float]
    b: Union[int, float]


class DivideTool(ZeusTool):
    """
    A concrete tool that divides two numbers.
    """

    def __init__(self):
        parameters_schema = {
            "type": "object",
            "properties": {
                "a": {
                    "type": "number",
                    "description": "The dividend (number to be divided)",
                },
                "b": {
                    "type": "number",
                    "description": "The divisor (number to divide by)",
                },
            },
            "required": ["a", "b"],
        }

        super().__init__(
            tool_id=ZeusBuiltInToolId.DIVIDE_NUMBERS,
            name="divide",
            description="Divide the first number by the second number and return the result",
            parameters_schema=parameters_schema,
        )

    async def run(self, context=None, **kwargs) -> ToolCallResult:
        """Divide a by b and return the result."""
        kwargs = DivideParams(**kwargs)  # type: ignore[missing-typed-dict-key]
        a = kwargs["a"]
        b = kwargs["b"]
        if b == 0:
            raise ZeroDivisionError("Cannot divide by zero")
        return ToolCallResult(output=str(a / b))
