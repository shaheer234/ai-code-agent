from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from contextlib import asynccontextmanager

from app.ingest import ingest_repo
from app.database import (
    init_db, 
    close_db, 
    insert_chunks, 
    get_chunks_by_repo, 
    get_repo_stats,
    similarity_search
)
from app.embeddings import generate_embedding, generate_embeddings_batch


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.
    
    Handles startup and shutdown:
    - Startup: Initialize database connection and create schema
    - Shutdown: Close database connections gracefully
    """
    # Startup
    await init_db()
    yield
    # Shutdown
    await close_db()


app = FastAPI(title="AI Code Agent API", lifespan=lifespan)


class IngestRequest(BaseModel):
    repo_url: str


class SearchRequest(BaseModel):
    repo_name: str
    query: str
    top_k: int = 5


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.post("/ingest")
async def ingest(request: IngestRequest):
    """
    Ingest a GitHub repository with semantic embeddings.
    
    Pipeline:
    1. Clone the repository
    2. Extract all .py files
    3. Split each file into overlapping chunks
    4. Generate embeddings for each chunk (OpenAI)
    5. Store chunks + embeddings in PostgreSQL
    6. Return metadata (no raw content)
    
    Why embeddings?
    - Enables semantic search (find by meaning, not keywords)
    - Foundation for RAG retrieval
    - Allows "find code that does X" queries
    """
    # Extract chunks from repository
    chunks = ingest_repo(request.repo_url)
    
    if not chunks:
        raise HTTPException(status_code=400, detail="No Python files found in repository")
    
    # Generate embeddings for all chunks in batches
    # More efficient than individual API calls
    texts = [chunk["text"] for chunk in chunks]
    embeddings = generate_embeddings_batch(texts)
    
    # Add embeddings to chunks
    for chunk, embedding in zip(chunks, embeddings):
        chunk["embedding"] = embedding
    
    # Persist to database
    inserted_count = await insert_chunks(chunks)
    
    # Get repository name from first chunk
    repo_name = chunks[0]["repo_name"]
    
    # Return metadata only (not raw content)
    return {
        "repo_name": repo_name,
        "chunk_count": inserted_count,
        "status": "ingested_with_embeddings"
    }


@app.get("/repos/{repo_name:path}/chunks")
async def get_repo_chunks(
    repo_name: str,
    limit: int = 100,
    offset: int = 0
):
    """
    Retrieve chunks for a specific repository.
    
    Returns chunk metadata with content preview (first 200 chars).
    Useful for:
    - Browsing ingested code
    - Verifying ingestion
    - Debugging retrieval
    
    Args:
        repo_name: Repository identifier (e.g., "pallets/flask")
        limit: Maximum chunks to return (default 100)
        offset: Pagination offset (default 0)
    """
    # Get repository statistics
    stats = await get_repo_stats(repo_name)
    
    if not stats:
        raise HTTPException(status_code=404, detail=f"Repository '{repo_name}' not found")
    
    # Get chunks with preview
    chunks = await get_chunks_by_repo(repo_name, limit, offset)
    
    return {
        "repo_name": repo_name,
        "stats": stats,
        "chunks": chunks,
        "pagination": {
            "limit": limit,
            "offset": offset,
            "total": stats["chunk_count"]
        }
    }


@app.post("/search")
async def search(request: SearchRequest):
    """
    Semantic search for code chunks using vector similarity.
    
    This endpoint enables:
    - Natural language code search ("find authentication logic")
    - Similarity-based retrieval (find similar code patterns)
    - RAG retrieval (get relevant context for LLM)
    
    How it works:
    1. Convert query to embedding vector
    2. Find chunks with most similar embeddings (cosine similarity)
    3. Return top K most relevant chunks
    
    Example queries:
    - "authentication middleware"
    - "error handling decorator"
    - "database connection setup"
    
    Args:
        repo_name: Repository to search (e.g., "pallets/flask")
        query: Natural language search query
        top_k: Number of results to return (default 5)
        
    Returns:
        Most relevant code chunks with similarity scores
    """
    # Check if repository exists
    stats = await get_repo_stats(request.repo_name)
    if not stats:
        raise HTTPException(
            status_code=404, 
            detail=f"Repository '{request.repo_name}' not found"
        )
    
    # Generate embedding for the search query
    query_embedding = generate_embedding(request.query)
    
    # Perform similarity search
    results = await similarity_search(
        repo_name=request.repo_name,
        query_embedding=query_embedding,
        top_k=request.top_k
    )
    
    if not results:
        return {
            "query": request.query,
            "repo_name": request.repo_name,
            "results": [],
            "message": "No results found (repository may not have embeddings)"
        }
    
    return {
        "query": request.query,
        "repo_name": request.repo_name,
        "top_k": request.top_k,
        "results": [
            {
                "file_path": r["file_path"],
                "chunk_id": r["chunk_id"],
                "content": r["content"],
                "similarity": float(r["similarity"]),
                "distance": float(r["distance"])
            }
            for r in results
        ]
    }

