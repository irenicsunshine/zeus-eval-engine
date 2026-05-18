# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/adapters/__init__.py
"""
# Adapters

Adapters are used to connect Zeus to external systems, or to add new functionality to Zeus.

Model adapters are used to call AI models, like Ollama, OpenAI, etc.

The ml_model_list submodule contains a list of models that can be used for machine learning tasks. More can easily be added, but we keep a list here of models that are known to work well with Zeus's structured data and tool calling systems.

The prompt_builders submodule contains classes that build prompts for use with the AI agents.

The repair submodule contains an adapter for the repair task.

The parser submodule contains parsers for the output of the AI models.

The eval submodule contains the code for evaluating the performance of a model.
"""

# Only `eval` is required for the Zeus Eval Engine.
# All other submodules are wrapped in try/except — their optional
# dependencies (llama_index, boto3, google-cloud, etc.) are not installed
# in the eval-engine environment and are not needed.

from . import eval  # noqa: F401  ← required

_optional = [
    "chat", "chunkers", "data_gen", "extractors",
    "fine_tune", "ml_embedding_model_list", "ml_model_list",
    "model_adapters", "prompt_builders", "remote_config", "repair",
]

for _mod in _optional:
    try:
        __import__(f"zeus_eval.adapters.{_mod}")
    except (ImportError, ModuleNotFoundError):
        pass  # optional — skip silently if deps are missing

__all__ = ["eval"] + _optional
