# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/adapters/vector_store/vector_store_registry.py
import logging
from typing import Dict

from zeus_eval.adapters.vector_store.base_vector_store_adapter import (
    BaseVectorStoreAdapter,
)
from zeus_eval.adapters.vector_store.lancedb_adapter import LanceDBAdapter
from zeus_eval.datamodel.rag import RagConfig
from zeus_eval.datamodel.vector_store import VectorStoreConfig, VectorStoreType
from zeus_eval.utils.exhaustive_error import raise_exhaustive_enum_error
from zeus_eval.utils.lock import AsyncLockManager

logger = logging.getLogger(__name__)


# we cache the adapters because LanceDB requires state to persist between queries
# or it does some heavy ops, like recreating the FTS index once after instantiation
_adapter_cache: Dict[str, BaseVectorStoreAdapter] = {}
_creation_locks = AsyncLockManager()


async def vector_store_adapter_for_config(
    rag_config: RagConfig,
    vector_store_config: VectorStoreConfig,
) -> BaseVectorStoreAdapter:
    vector_store_config_id = vector_store_config.id
    if vector_store_config_id is None:
        raise ValueError("Vector store config ID is required")
    if rag_config.id is None:
        raise ValueError("Rag config ID is required")

    cache_key = f"{rag_config.id}::{vector_store_config_id}"

    async with _creation_locks.acquire(cache_key):
        cached = _adapter_cache.get(cache_key)
        if cached is not None:
            return cached

        match vector_store_config.store_type:
            case (
                VectorStoreType.LANCE_DB_FTS
                | VectorStoreType.LANCE_DB_HYBRID
                | VectorStoreType.LANCE_DB_VECTOR
            ):
                adapter = LanceDBAdapter(
                    rag_config,
                    vector_store_config,
                )
            case _:
                raise_exhaustive_enum_error(vector_store_config.store_type)

        _adapter_cache[cache_key] = adapter
        return adapter
