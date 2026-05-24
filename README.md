# Solução Bula Agronômica

Production-grade backend for an agronomic assistant focused on PDF ingestion, structured data extraction using LLMs, and regulatory validation.

## Architecture

- **API Layer**: FastAPI for document upload, reprocessing, and recommendation generation.
- **Async Pipeline**: Celery + Redis for independent processing stages.
- **Regulatory Core**: Deterministic validation engine against `ProductUsage` rules.
- **LLM Integration**: OpenAI for structured extraction (Pydantic-enforced) and professional text formatting.
- **Data Layer**: PostgreSQL with SQLAlchemy (Async).

## Pipeline Stages

1.  **Parsing**: Extract text (PyMuPDF) and tables (pdfplumber). OCR fallback with Tesseract.
2.  **Chunking**: Blocks are identified and prepared for extraction.
3.  **LLM Extraction**: Structured data extraction using GPT-4o-mini with Pydantic schemas.
4.  **Normalization**: Standardizing crop names, products, and units.
5.  **Validation**: Deterministic check against regulatory rules (no LLM decision here).
6.  **Persistence**: Audit trails and intermediate results stored in DB.

## Tech Stack

- Python 3.11+
- FastAPI
- PostgreSQL (Asyncpg)
- SQLAlchemy 2.0
- Celery + Redis
- PyMuPDF + pdfplumber
- OpenAI API
- Structlog

## Getting Started

1.  Clone the repository.
2.  Copy `.env.example` to `.env` and fill in your `OPENAI_API_KEY`.
3.  Run with Docker Compose:
    ```bash
    docker-compose up --build
    ```
4.  Access the API documentation at `http://localhost:8000/api/v1/docs`.

## API Endpoints

- `POST /api/v1/documents/upload`: Upload PDF.
- `GET /api/v1/documents/{id}`: Check processing status.
- `POST /api/v1/documents/{id}/reprocess`: Trigger reprocessing from a specific stage.
- `POST /api/v1/recommendation/generate`: Generate validated recommendations based on crop and pest.

## Regulatory Core

The system ensures that recommendations are only generated for:
- Registered product/crop/pest combinations.
- Doses within the legally allowed range.
- Explicitly permitted usages.
