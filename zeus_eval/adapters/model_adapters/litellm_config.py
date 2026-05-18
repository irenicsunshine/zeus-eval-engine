# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/adapters/model_adapters/litellm_config.py
from dataclasses import dataclass, field
from typing import Any

from zeus_eval.datamodel.run_config import ZeusAgentRunConfigProperties


@dataclass
class LiteLlmConfig:
    run_config_properties: ZeusAgentRunConfigProperties
    # If set, over rides the provider-name based URL from litellm
    base_url: str | None = None
    # Headers to send with every request
    default_headers: dict[str, str] | None = None
    # Extra body to send with every request
    additional_body_options: dict[str, Any] = field(default_factory=dict)
