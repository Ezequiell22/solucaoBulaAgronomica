import fitz  # PyMuPDF
import pdfplumber
import pytesseract
from PIL import Image
import io
import time
import structlog
from typing import List, Dict, Any
from app.models.document import BlockType

logger = structlog.get_logger()

class PDFParser:
    @staticmethod
    def extract_text(file_path: str) -> List[Dict[str, Any]]:
        start_time = time.time()
        blocks = []
        try:
            doc = fitz.open(file_path)
            for page_num, page in enumerate(doc):
                text_blocks = page.get_text("blocks")
                for b in text_blocks:
                    content = b[4].strip()
                    if content:
                        blocks.append({
                            "content": content,
                            "page": page_num + 1,
                            "type": BlockType.TEXT,
                            "bbox": (b[0], b[1], b[2], b[3])
                        })
            doc.close()
            duration = time.time() - start_time
            logger.info("pdf_text_extraction_completed", pages=page_num + 1, blocks=len(blocks), duration=duration)
        except Exception as e:
            logger.error("pdf_text_extraction_failed", error=str(e), file_path=file_path)
            raise
        return blocks

    @staticmethod
    def extract_tables(file_path: str) -> List[Dict[str, Any]]:
        start_time = time.time()
        blocks = []
        try:
            with pdfplumber.open(file_path) as pdf:
                for page_num, page in enumerate(pdf.pages):
                    tables = page.extract_tables()
                    for table in tables:
                        if table:
                            table_content = "\n".join([" | ".join([str(cell) if cell else "" for cell in row]) for row in table])
                            blocks.append({
                                "content": table_content,
                                "page": page_num + 1,
                                "type": BlockType.TABLE
                            })
            duration = time.time() - start_time
            logger.info("pdf_table_extraction_completed", pages=len(pdf.pages), tables=len(blocks), duration=duration)
        except Exception as e:
            logger.error("pdf_table_extraction_failed", error=str(e), file_path=file_path)
        return blocks

    @staticmethod
    def ocr_fallback(file_path: str) -> List[Dict[str, Any]]:
        logger.info("ocr_fallback_started", file_path=file_path)
        start_time = time.time()
        blocks = []
        try:
            doc = fitz.open(file_path)
            for page_num, page in enumerate(doc):
                pix = page.get_pixmap()
                img_data = pix.tobytes("png")
                img = Image.open(io.BytesIO(img_data))
                text = pytesseract.image_to_string(img)
                if text.strip():
                    blocks.append({
                        "content": text.strip(),
                        "page": page_num + 1,
                        "type": BlockType.TEXT
                    })
            doc.close()
            duration = time.time() - start_time
            logger.info("ocr_fallback_completed", pages=page_num + 1, duration=duration)
        except Exception as e:
            logger.error("ocr_fallback_failed", error=str(e))
        return blocks

    @classmethod
    def parse(cls, file_path: str) -> List[Dict[str, Any]]:
        logger.info("pdf_parsing_started", file_path=file_path)
        text_blocks = cls.extract_text(file_path)
        table_blocks = cls.extract_tables(file_path)
        
        if not text_blocks and not table_blocks:
            text_blocks = cls.ocr_fallback(file_path)
            
        total_blocks = len(text_blocks) + len(table_blocks)
        logger.info("pdf_parsing_completed", total_blocks=total_blocks)
        return text_blocks + table_blocks
