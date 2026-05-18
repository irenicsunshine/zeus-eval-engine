# NEW FILE: Put this in /Users/friday/Desktop/Delta XYZ/bkup/Agent-Zeus/eval-engine/zeus_eval/adapters/chunkers/fixed_window_chunker.py
from typing import List

from llama_index.core.text_splitter import SentenceSplitter

from zeus_eval.adapters.chunkers.base_chunker import (
    BaseChunker,
    ChunkingResult,
    TextChunk,
)
from zeus_eval.datamodel.chunk import ChunkerConfig, ChunkerType


class FixedWindowChunker(BaseChunker):
    def __init__(self, chunker_config: ChunkerConfig):
        if chunker_config.chunker_type != ChunkerType.FIXED_WINDOW:
            raise ValueError("Chunker type must be FIXED_WINDOW")

        super().__init__(chunker_config)
        self.splitter = SentenceSplitter(
            chunk_size=chunker_config.fixed_window_properties["chunk_size"],
            chunk_overlap=chunker_config.fixed_window_properties["chunk_overlap"],
        )

    async def _chunk(self, text: str) -> ChunkingResult:
        sentences = self.splitter.split_text(text)

        chunks: List[TextChunk] = []
        for sentence in sentences:
            chunks.append(TextChunk(text=sentence))

        return ChunkingResult(chunks=chunks)
