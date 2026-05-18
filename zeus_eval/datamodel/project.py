# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/datamodel/project.py
from pydantic import Field

from zeus_eval.datamodel.basemodel import FilenameString, ZeusParentModel
from zeus_eval.datamodel.chunk import ChunkerConfig
from zeus_eval.datamodel.embedding import EmbeddingConfig
from zeus_eval.datamodel.external_tool_server import ExternalToolServer
from zeus_eval.datamodel.extraction import Document, ExtractorConfig
from zeus_eval.datamodel.rag import RagConfig
from zeus_eval.datamodel.reranker import RerankerConfig
from zeus_eval.datamodel.skill import Skill
from zeus_eval.datamodel.task import Task
from zeus_eval.datamodel.vector_store import VectorStoreConfig


class Project(
    ZeusParentModel,
    parent_of={
        "tasks": Task,
        "documents": Document,
        "extractor_configs": ExtractorConfig,
        "chunker_configs": ChunkerConfig,
        "embedding_configs": EmbeddingConfig,
        "rag_configs": RagConfig,
        "vector_store_configs": VectorStoreConfig,
        "external_tool_servers": ExternalToolServer,
        "reranker_configs": RerankerConfig,
        "skills": Skill,
    },
):
    """
    A collection of related tasks.

    Projects organize tasks into logical groups and provide high-level descriptions
    of the overall goals.
    """

    name: FilenameString = Field(description="The name of the project.")
    description: str | None = Field(
        default=None,
        description="A description of the project for you and your team. Will not be used in prompts/training/validation.",
    )

    # Needed for typechecking. We should fix this in ZeusParentModel
    def tasks(self, readonly: bool = False) -> list[Task]:
        return super().tasks(readonly=readonly)  # type: ignore

    def documents(self, readonly: bool = False) -> list[Document]:
        return super().documents(readonly=readonly)  # type: ignore

    def extractor_configs(self, readonly: bool = False) -> list[ExtractorConfig]:
        return super().extractor_configs(readonly=readonly)  # type: ignore

    def chunker_configs(self, readonly: bool = False) -> list[ChunkerConfig]:
        return super().chunker_configs(readonly=readonly)  # type: ignore

    def embedding_configs(self, readonly: bool = False) -> list[EmbeddingConfig]:
        return super().embedding_configs(readonly=readonly)  # type: ignore

    def vector_store_configs(self, readonly: bool = False) -> list[VectorStoreConfig]:
        return super().vector_store_configs(readonly=readonly)  # type: ignore

    def rag_configs(self, readonly: bool = False) -> list[RagConfig]:
        return super().rag_configs(readonly=readonly)  # type: ignore

    def external_tool_servers(self, readonly: bool = False) -> list[ExternalToolServer]:
        return super().external_tool_servers(readonly=readonly)  # type: ignore

    def reranker_configs(self, readonly: bool = False) -> list[RerankerConfig]:
        return super().reranker_configs(readonly=readonly)  # type: ignore

    def skills(self, readonly: bool = False) -> list[Skill]:
        return super().skills(readonly=readonly)  # type: ignore
