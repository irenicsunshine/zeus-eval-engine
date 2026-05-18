# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/adapters/model_adapters/__init__.py
"""
# Model Adapters

Model adapters are used to call AI models, like Ollama, OpenAI, etc.

"""

from . import (
    base_adapter,
    litellm_adapter,
)

__all__ = [
    "base_adapter",
    "litellm_adapter",
]
