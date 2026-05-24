from typing import List, Dict, Any
from app.utils.pdf_parser import PDFParser
from app.utils.llm import LLMService
from app.schemas.recommendation import ExtractionSchema
from app.models.document import BlockType
import structlog

logger = structlog.get_logger()

class ExtractionService:
    def __init__(self):
        self.parser = PDFParser()
        self.llm = LLMService()

    def parse_document(self, file_path: str) -> List[Dict[str, Any]]:
        return self.parser.parse(file_path)

    def chunk_blocks(self, blocks: List[Dict[str, Any]], max_tokens: int = 1000) -> List[Dict[str, Any]]:
        # Simplified chunking logic: for now, each block is a chunk if it's small enough.
        # In a real scenario, we'd use a tokenizer to split large blocks.
        chunks = []
        for block in blocks:
            # Assume ~4 chars per token for a rough estimate
            if len(block["content"]) / 4 > max_tokens:
                # Split logic would go here
                pass
            chunks.append(block)
        return chunks

    async def extract_from_block(self, block_content: str) -> ExtractionSchema:
        return await self.llm.extract_structured_data(block_content)
