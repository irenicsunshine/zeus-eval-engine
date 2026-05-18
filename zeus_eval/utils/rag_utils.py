# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/utils/rag_utils.py
from typing import List, Tuple

from zeus_eval.adapters.rerankers.base_reranker import RerankDocument
from zeus_eval.adapters.vector_store.base_vector_store_adapter import SearchResult


def global_chunk_id(document_id: str, chunk_idx: int) -> str:
    return f"{document_id}::{chunk_idx}"


def split_global_chunk_id(global_chunk_id: str) -> Tuple[str, int]:
    document_id, chunk_idx = global_chunk_id.split("::")
    return document_id, int(chunk_idx)


def convert_search_results_to_rerank_input(
    search_results: List[SearchResult],
) -> List[RerankDocument]:
    return [
        RerankDocument(
            id=global_chunk_id(search_result.document_id, search_result.chunk_idx),
            text=search_result.chunk_text,
        )
        for search_result in search_results
    ]
