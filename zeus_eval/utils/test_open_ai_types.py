# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/utils/test_open_ai_types.py
"""Tests for OpenAI types wrapper to ensure compatibility."""

from typing import get_args, get_origin

from openai.types.chat import (
    ChatCompletionAssistantMessageParam as OpenAIChatCompletionAssistantMessageParam,
)
from openai.types.chat import (
    ChatCompletionMessageParam as OpenAIChatCompletionMessageParam,
)
from openai.types.chat import (
    ChatCompletionToolMessageParam as OpenAIChatCompletionToolMessageParam,
)

from zeus_eval.datamodel.usage import MessageUsage
from zeus_eval.utils.open_ai_types import (
    ZEUS_ONLY_MESSAGE_FIELDS,
    ChatCompletionAssistantMessageParamWrapper,
    ChatCompletionToolMessageParamWrapper,
    sanitize_messages_for_provider,
    trace_has_pending_client_tool_calls,
)
from zeus_eval.utils.open_ai_types import (
    ChatCompletionMessageParam as ZeusChatCompletionMessageParam,
)


def test_assistant_message_param_properties_match():
    """
    Test that ChatCompletionAssistantMessageParamWrapper has all the same properties
    as OpenAI's ChatCompletionAssistantMessageParam, except for the known tool_calls type difference.

    This will catch any changes to the OpenAI types that we haven't updated our wrapper for.
    """
    # Get annotations for both types
    openai_annotations = OpenAIChatCompletionAssistantMessageParam.__annotations__
    zeus_annotations = ChatCompletionAssistantMessageParamWrapper.__annotations__

    # Check that both have the same property names
    openai_properties = set(openai_annotations.keys())
    zeus_properties = set(zeus_annotations.keys())

    # Reasoning content is an added property. Confirm it's there and remove it from the comparison.
    assert "reasoning_content" in zeus_properties, "Zeus should have reasoning_content"
    zeus_properties.remove("reasoning_content")

    # latency_ms is a Zeus-added property for LLM call timing. Confirm it's there and remove it.
    assert "latency_ms" in zeus_properties, "Zeus should have latency_ms"
    zeus_properties.remove("latency_ms")

    # usage is a Zeus-added property for per-LLM-call token usage and cost.
    assert "usage" in zeus_properties, "Zeus should have usage"
    zeus_properties.remove("usage")

    assert openai_properties == zeus_properties, (
        f"Property names don't match. "
        f"OpenAI has: {openai_properties}, "
        f"Zeus has: {zeus_properties}, "
        f"Missing from Zeus: {openai_properties - zeus_properties}, "
        f"Extra in Zeus: {zeus_properties - openai_properties}"
    )


def test_tool_message_param_properties_match():
    """
    Test that ChatCompletionToolMessageParamWrapper has all the same properties
    as OpenAI's ChatCompletionToolMessageParam, plus the zeus_task_tool_data property.

    This will catch any changes to the OpenAI types that we haven't updated our wrapper for.
    """
    # Get annotations for both types
    openai_annotations = OpenAIChatCompletionToolMessageParam.__annotations__
    zeus_annotations = ChatCompletionToolMessageParamWrapper.__annotations__

    # Check that both have the same property names
    openai_properties = set(openai_annotations.keys())
    zeus_properties = set(zeus_annotations.keys())

    zeus_extra_properties = {"zeus_task_tool_data", "is_error", "error_message"}
    for prop in zeus_extra_properties:
        assert prop in zeus_properties, f"Zeus should have {prop}"
        zeus_properties.remove(prop)

    assert openai_properties == zeus_properties, (
        f"Property names don't match. "
        f"OpenAI has: {openai_properties}, "
        f"Zeus has: {zeus_properties}, "
        f"Missing from Zeus: {openai_properties - zeus_properties}, "
        f"Extra in Zeus: {zeus_properties - openai_properties}"
    )


def test_chat_completion_message_param_union_compatibility():
    """
    Test that our ChatCompletionMessageParam union contains the same types as OpenAI's,
    except with our wrappers instead of the original assistant and tool message params.
    """
    # Get the union members for both types
    openai_union_args = get_args(OpenAIChatCompletionMessageParam)
    zeus_union_args = get_args(ZeusChatCompletionMessageParam)

    # Both should be unions with the same number of members
    assert get_origin(OpenAIChatCompletionMessageParam) == get_origin(
        ZeusChatCompletionMessageParam
    ), (
        f"Both should be Union types. OpenAI: {get_origin(OpenAIChatCompletionMessageParam)}, "
        f"Zeus: {get_origin(ZeusChatCompletionMessageParam)}"
    )
    assert len(openai_union_args) == len(zeus_union_args), (
        f"Union member count mismatch. OpenAI has {len(openai_union_args)} members, "
        f"Zeus has {len(zeus_union_args)} members"
    )

    # Convert to sets of type names for easier comparison
    openai_type_names = {arg.__name__ for arg in openai_union_args}
    zeus_type_names = {arg.__name__ for arg in zeus_union_args}

    # Expected differences: OpenAI has ChatCompletionAssistantMessageParam and ChatCompletionToolMessageParam,
    # Zeus has ChatCompletionAssistantMessageParamWrapper and ChatCompletionToolMessageParamWrapper
    expected_openai_only = {
        "ChatCompletionAssistantMessageParam",
        "ChatCompletionToolMessageParam",
    }
    expected_zeus_only = {
        "ChatCompletionAssistantMessageParamWrapper",
        "ChatCompletionToolMessageParamWrapper",
    }

    openai_only = openai_type_names - zeus_type_names
    zeus_only = zeus_type_names - openai_type_names

    assert openai_only == expected_openai_only, (
        f"Unexpected types only in OpenAI union: {openai_only - expected_openai_only}"
    )
    assert zeus_only == expected_zeus_only, (
        f"Unexpected types only in Zeus union: {zeus_only - expected_zeus_only}"
    )

    # All other types should be identical
    common_types = openai_type_names & zeus_type_names
    expected_common_types = {
        "ChatCompletionDeveloperMessageParam",
        "ChatCompletionSystemMessageParam",
        "ChatCompletionUserMessageParam",
        "ChatCompletionFunctionMessageParam",
    }

    assert common_types == expected_common_types, (
        f"Common types mismatch. Expected: {expected_common_types}, Got: {common_types}"
    )


def test_assistant_message_wrapper_can_be_instantiated():
    """Test that our assistant message wrapper can be instantiated with the same data as the original."""
    # Test basic assistant message
    sample_assistant_message: ChatCompletionAssistantMessageParamWrapper = {
        "role": "assistant",
        "content": "Hello, world!",
    }

    # This should work without type errors (runtime test)
    assert sample_assistant_message["role"] == "assistant"
    assert sample_assistant_message.get("content") == "Hello, world!"

    # Test with tool calls using List instead of Iterable
    sample_with_tools: ChatCompletionAssistantMessageParamWrapper = {
        "role": "assistant",
        "content": "I'll help you with that.",
        "tool_calls": [
            {
                "id": "call_123",
                "type": "function",
                "function": {"name": "test_function", "arguments": '{"arg": "value"}'},
            }
        ],
    }

    assert len(sample_with_tools.get("tool_calls", [])) == 1
    tool_calls = sample_with_tools.get("tool_calls", [])
    if tool_calls:
        assert tool_calls[0]["id"] == "call_123"


def test_tool_message_wrapper_can_be_instantiated():
    """Test that our tool message wrapper can be instantiated with the same data as the original."""
    # Test basic tool message
    sample_tool_message: ChatCompletionToolMessageParamWrapper = {
        "role": "tool",
        "content": "Tool response",
        "tool_call_id": "call_123",
    }

    assert sample_tool_message["role"] == "tool"
    assert sample_tool_message.get("content") == "Tool response"
    assert sample_tool_message.get("tool_call_id") == "call_123"

    # Test with zeus_task_tool_data
    sample_with_zeus_data: ChatCompletionToolMessageParamWrapper = {
        "role": "tool",
        "content": "Tool response",
        "tool_call_id": "call_123",
        "zeus_task_tool_data": "project_123:::tool_456:::task_789:::run_101",
    }

    assert (
        sample_with_zeus_data.get("zeus_task_tool_data")
        == "project_123:::tool_456:::task_789:::run_101"
    )

    # Test with zeus_task_tool_data as None
    sample_with_none_zeus_data: ChatCompletionToolMessageParamWrapper = {
        "role": "tool",
        "content": "Tool response",
        "tool_call_id": "call_123",
        "zeus_task_tool_data": None,
    }

    assert sample_with_none_zeus_data.get("zeus_task_tool_data") is None


def test_zeus_only_message_fields_set():
    assert ZEUS_ONLY_MESSAGE_FIELDS == frozenset(
        {"latency_ms", "is_error", "error_message", "zeus_task_tool_data", "usage"}
    )


def test_sanitize_messages_strips_zeus_only_fields():
    messages = [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": "hi"},
        {
            "role": "assistant",
            "content": "hello",
            "latency_ms": 200,
            "usage": MessageUsage(input_tokens=10, output_tokens=5, cost=0.001),
        },
        {
            "role": "tool",
            "content": "{}",
            "tool_call_id": "c1",
            "is_error": True,
            "error_message": "boom",
            "zeus_task_tool_data": "p:::t:::ta:::r",
        },
    ]

    sanitized = sanitize_messages_for_provider(messages)

    assert sanitized == [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": "hi"},
        {"role": "assistant", "content": "hello"},
        {"role": "tool", "content": "{}", "tool_call_id": "c1"},
    ]


def test_sanitize_messages_strips_usage_from_assistant():
    messages = [
        {
            "role": "assistant",
            "content": "hi",
            "usage": MessageUsage(input_tokens=42, output_tokens=7, cost=0.005),
        }
    ]

    sanitized = sanitize_messages_for_provider(messages)

    assert sanitized == [{"role": "assistant", "content": "hi"}]
    assert "usage" not in sanitized[0]


def test_assistant_wrapper_accepts_usage_field():
    usage = MessageUsage(input_tokens=10, output_tokens=20, total_tokens=30, cost=0.01)
    message: ChatCompletionAssistantMessageParamWrapper = {
        "role": "assistant",
        "content": "ok",
        "latency_ms": 123,
        "usage": usage,
    }

    assert message["role"] == "assistant"
    assert message.get("latency_ms") == 123
    assert message.get("usage") is usage


def test_sanitize_messages_does_not_mutate_input():
    original = [
        {
            "role": "tool",
            "content": "{}",
            "tool_call_id": "c1",
            "is_error": True,
            "error_message": "boom",
        }
    ]
    snapshot = [dict(m) for m in original]

    sanitize_messages_for_provider(original)

    assert original == snapshot


def test_sanitize_messages_passes_non_dicts_through_unchanged():
    class Sentinel:
        pass

    sentinel = Sentinel()
    messages = [
        sentinel,
        {"role": "user", "content": "hi", "latency_ms": 5},
    ]

    sanitized = sanitize_messages_for_provider(messages)

    assert sanitized[0] is sentinel
    assert sanitized[1] == {"role": "user", "content": "hi"}


def test_sanitize_messages_preserves_other_extension_fields():
    messages = [
        {
            "role": "assistant",
            "content": "hi",
            "reasoning_content": "thinking...",
            "latency_ms": 50,
        }
    ]

    sanitized = sanitize_messages_for_provider(messages)

    assert sanitized == [
        {
            "role": "assistant",
            "content": "hi",
            "reasoning_content": "thinking...",
        }
    ]


def test_trace_has_pending_client_tool_calls_empty_trace():
    assert trace_has_pending_client_tool_calls(None) is False
    assert trace_has_pending_client_tool_calls([]) is False


def test_trace_has_pending_client_tool_calls_last_not_assistant():
    trace: list[ZeusChatCompletionMessageParam] = [
        {"role": "assistant", "content": "x"},
        {"role": "user", "content": "y"},
    ]
    assert trace_has_pending_client_tool_calls(trace) is False


def test_trace_has_pending_client_tool_calls_only_task_response():
    trace: list[ZeusChatCompletionMessageParam] = [
        {"role": "user", "content": "hi"},
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "c1",
                    "type": "function",
                    "function": {"name": "task_response", "arguments": "{}"},
                }
            ],
        },
    ]
    assert trace_has_pending_client_tool_calls(trace) is False


def test_trace_has_pending_client_tool_calls_external_only():
    trace: list[ZeusChatCompletionMessageParam] = [
        {"role": "user", "content": "hi"},
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "c1",
                    "type": "function",
                    "function": {"name": "add", "arguments": "{}"},
                }
            ],
        },
    ]
    assert trace_has_pending_client_tool_calls(trace) is True


def test_trace_has_pending_client_tool_calls_mixed_task_response_and_external():
    trace: list[ZeusChatCompletionMessageParam] = [
        {"role": "user", "content": "hi"},
        {
            "role": "assistant",
            "content": None,
            "tool_calls": [
                {
                    "id": "c1",
                    "type": "function",
                    "function": {"name": "task_response", "arguments": "{}"},
                },
                {
                    "id": "c2",
                    "type": "function",
                    "function": {"name": "add", "arguments": "{}"},
                },
            ],
        },
    ]
    assert trace_has_pending_client_tool_calls(trace) is True
