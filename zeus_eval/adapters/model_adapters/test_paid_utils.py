# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/adapters/model_adapters/test_paid_utils.py
import pytest

from zeus_eval.adapters.provider_tools import provider_warnings
from zeus_eval.utils.config import Config


def skip_if_missing_provider_keys(provider_name) -> None:
    warning = provider_warnings.get(provider_name)
    if warning is None:
        return
    missing = [
        key
        for key in warning.required_config_keys
        if not Config.shared().get_value(key)
    ]
    if missing:
        missing_list = ", ".join(missing)
        pytest.skip(
            f"Missing config keys for {provider_name}: {missing_list}. "
            "Set env vars or .env before running paid tests."
        )
