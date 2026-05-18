# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/adapters/chunkers/chunker_registry.py
from zeus_eval.adapters.chunkers.base_chunker import BaseChunker
from zeus_eval.adapters.chunkers.fixed_window_chunker import FixedWindowChunker
from zeus_eval.adapters.chunkers.semantic_chunker import SemanticChunker
from zeus_eval.datamodel.chunk import ChunkerConfig, ChunkerType
from zeus_eval.utils.exhaustive_error import raise_exhaustive_enum_error


def chunker_adapter_from_type(
    chunker_type: ChunkerType,
    chunker_config: ChunkerConfig,
) -> BaseChunker:
    match chunker_type:
        case ChunkerType.FIXED_WINDOW:
            return FixedWindowChunker(chunker_config)
        case ChunkerType.SEMANTIC:
            return SemanticChunker(chunker_config)
        case _:
            # type checking will catch missing cases
            raise_exhaustive_enum_error(chunker_type)
