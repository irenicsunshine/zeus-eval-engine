# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/adapters/reranker_list.py
from enum import Enum
from typing import List

from pydantic import BaseModel, Field

from zeus_eval.datamodel.datamodel_enums import ModelProviderName


class ZeusRerankerModelFamily(str, Enum):
    """
    Enumeration of supported reranker model families.
    """

    llama_rank = "llama_rank"
    vertex_reranker = "vertex_reranker"
    amazon_rerank = "amazon_rerank"


class RerankerModelName(str, Enum):
    """
    Enumeration of specific model versions supported by the system.
    """

    llama_rank = "llama_rank"
    semantic_ranker_default_004 = "semantic_ranker_default_004"
    semantic_ranker_fast_004 = "semantic_ranker_fast_004"
    amazon_rerank_1_0 = "amazon_rerank_1_0"


class ZeusRerankerModelProvider(BaseModel):
    name: ModelProviderName

    model_id: str = Field(
        description="The model ID for the reranker model. This is the ID used to identify the model in the provider's API.",
        min_length=1,
    )


class ZeusRerankerModel(BaseModel):
    """
    Configuration for a specific reranker model.
    """

    family: str
    name: str
    friendly_name: str
    providers: List[ZeusRerankerModelProvider]


built_in_rerankers: List[ZeusRerankerModel] = [
    # LlamaRank
    ZeusRerankerModel(
        family=ZeusRerankerModelFamily.llama_rank,
        name=RerankerModelName.llama_rank,
        friendly_name="LlamaRank",
        providers=[
            ZeusRerankerModelProvider(
                name=ModelProviderName.together_ai,
                model_id="Salesforce/Llama-Rank-V1",
            ),
        ],
    ),
    # semantic-ranker-default-004 (Vertex AI)
    ZeusRerankerModel(
        family=ZeusRerankerModelFamily.vertex_reranker,
        name=RerankerModelName.semantic_ranker_default_004,
        friendly_name="Semantic Ranker Default 004",
        providers=[
            ZeusRerankerModelProvider(
                name=ModelProviderName.vertex,
                model_id="semantic-ranker-default-004",
            ),
        ],
    ),
    # semantic-ranker-fast-004 (Vertex AI)
    ZeusRerankerModel(
        family=ZeusRerankerModelFamily.vertex_reranker,
        name=RerankerModelName.semantic_ranker_fast_004,
        friendly_name="Semantic Ranker Fast 004",
        providers=[
            ZeusRerankerModelProvider(
                name=ModelProviderName.vertex,
                model_id="semantic-ranker-fast-004",
            ),
        ],
    ),
    # Amazon Rerank 1.0
    ZeusRerankerModel(
        family=ZeusRerankerModelFamily.amazon_rerank,
        name=RerankerModelName.amazon_rerank_1_0,
        friendly_name="Amazon Rerank 1.0",
        providers=[
            ZeusRerankerModelProvider(
                name=ModelProviderName.amazon_bedrock,
                model_id="arn:aws:bedrock:us-west-2::foundation-model/amazon.rerank-v1:0",
            ),
        ],
    ),
]


def get_model_by_name(name: str | RerankerModelName) -> ZeusRerankerModel:
    for model in built_in_rerankers:
        if model.name == name:
            return model
    raise ValueError(f"Reranker model {name} not found in the list of built-in models")


def built_in_reranker_models_from_provider(
    provider_name: ModelProviderName, model_name: str | RerankerModelName
) -> ZeusRerankerModelProvider | None:
    for model in built_in_rerankers:
        if model.name == model_name:
            for p in model.providers:
                if p.name == provider_name:
                    return p
    return None
