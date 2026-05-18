# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/adapters/embedding/base_embedding_adapter.py
import logging
from abc import ABC, abstractmethod
from typing import List

from litellm import Usage
from pydantic import BaseModel, Field

from zeus_eval.datamodel.embedding import EmbeddingConfig

logger = logging.getLogger(__name__)


class Embedding(BaseModel):
    vector: list[float] = Field(description="The vector of the embedding.")


class EmbeddingResult(BaseModel):
    embeddings: list[Embedding] = Field(description="The embeddings of the text.")

    usage: Usage | None = Field(default=None, description="The usage of the embedding.")


class BaseEmbeddingAdapter(ABC):
    """
    Base class for all embedding adapters.

    Should be subclassed by each embedding adapter.
    """

    def __init__(self, embedding_config: EmbeddingConfig):
        self.embedding_config = embedding_config

    async def generate_embeddings(self, input_texts: List[str]) -> EmbeddingResult:
        if not input_texts:
            return EmbeddingResult(
                embeddings=[],
                usage=None,
            )

        return await self._generate_embeddings(input_texts)

    @abstractmethod
    async def _generate_embeddings(self, input_texts: List[str]) -> EmbeddingResult:
        pass
