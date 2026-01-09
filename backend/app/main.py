from fastapi import FastAPI
from pydantic import BaseModel

from app.ingest import ingest_repo

app = FastAPI(title="AI Code Agent API")


class IngestRequest(BaseModel):
    repo_url: str


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/ingest")
async def ingest(request: IngestRequest):
    """
    Ingest a GitHub repository and return chunked Python files.
    
    This endpoint:
    1. Clones the repository
    2. Extracts all .py files
    3. Splits each file into overlapping chunks
    4. Returns chunks with metadata (repo_name, file_path, chunk_id, text)
    
    The chunks are prepared for the next pipeline stages:
    - Embedding generation (future)
    - Vector database storage (future)
    - Semantic search / RAG (future)
    """
    chunks = ingest_repo(request.repo_url)
    
    return {
        "chunk_count": len(chunks),
        "preview": chunks[:5]
    }

