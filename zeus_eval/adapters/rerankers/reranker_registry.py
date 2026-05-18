# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/adapters/rerankers/reranker_registry.py
from zeus_eval.adapters.provider_tools import lite_llm_core_config_for_provider
from zeus_eval.adapters.rerankers.base_reranker import BaseReranker
from zeus_eval.adapters.rerankers.litellm_reranker_adapter import LitellmRerankerAdapter
from zeus_eval.datamodel.datamodel_enums import ModelProviderName
from zeus_eval.datamodel.reranker import RerankerConfig, RerankerType
from zeus_eval.utils.exhaustive_error import raise_exhaustive_enum_error


def reranker_adapter_from_config(
    reranker_config: RerankerConfig,
) -> BaseReranker:
    match reranker_config.properties["type"]:
        case RerankerType.COHERE_COMPATIBLE:
            litellm_provider_config = lite_llm_core_config_for_provider(
                ModelProviderName(reranker_config.model_provider_name)
            )
            if litellm_provider_config is None:
                raise ValueError(
                    f"No configuration found for core provider: {reranker_config.model_provider_name}. "
                )
            return LitellmRerankerAdapter(
                reranker_config,
                litellm_provider_config,
            )
        case _:
            raise_exhaustive_enum_error(reranker_config.properties["type"])
