"""
Database connection and schema management for code chunks.

This module handles:
- PostgreSQL connection pooling
- Schema initialization (table creation)
- CRUD operations for code chunks

Why PostgreSQL now?
- Persistent storage for ingested code
- Foundation for pgvector (embeddings come later)
- Enables querying and retrieval
- Supports future RAG pipeline
"""

import asyncpg
from typing import List, Dict, Optional
import os
from datetime import datetime
import uuid


# Database connection pool (initialized on startup)
_pool: Optional[asyncpg.Pool] = None


async def init_db():
    """
    Initialize database connection pool and create schema.
    
    Called once on application startup.
    """
    global _pool
    
    database_url = os.getenv(
        "DATABASE_URL",
        "postgresql://postgres:postgres@postgres:5432/ai_code_agent"
    )
    
    _pool = await asyncpg.create_pool(database_url, min_size=2, max_size=10)
    
    # Create table if it doesn't exist
    await create_schema()


async def create_schema():
    """
    Create the code_chunks table with pgvector support.
    
    Schema design:
    - id: UUID primary key for uniqueness
    - repo_name: GitHub repository identifier (e.g., "owner/repo")
    - file_path: Relative path to source file
    - chunk_id: Sequential ID within the file
    - content: The actual chunk text
    - embedding: Vector representation (1536 dimensions for OpenAI)
    - created_at: Ingestion timestamp
    
    Why embedding column?
    - Enables semantic search (similarity-based retrieval)
    - Foundation for RAG pipeline
    - Allows "find code that does X" queries
    """
    async with _pool.acquire() as conn:
        # Enable pgvector extension
        await conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS code_chunks (
                id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                repo_name TEXT NOT NULL,
                file_path TEXT NOT NULL,
                chunk_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                embedding VECTOR(1536),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                
                -- Composite index for efficient querying by repo
                CONSTRAINT unique_chunk UNIQUE (repo_name, file_path, chunk_id)
            )
        """)
        
        # Add embedding column if it doesn't exist (migration for existing databases)
        await conn.execute("""
            DO $$ 
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns 
                    WHERE table_name = 'code_chunks' AND column_name = 'embedding'
                ) THEN
                    ALTER TABLE code_chunks ADD COLUMN embedding VECTOR(1536);
                END IF;
            END $$;
        """)
        
        # Create index for faster repo queries
        await conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_code_chunks_repo 
            ON code_chunks(repo_name)
        """)
        
        # Create vector similarity index for fast nearest neighbor search
        # Using HNSW (Hierarchical Navigable Small World) algorithm
        # Only create if embedding column exists and index doesn't exist
        await conn.execute("""
            DO $$
            BEGIN
                IF EXISTS (
                    SELECT 1 FROM information_schema.columns 
                    WHERE table_name = 'code_chunks' AND column_name = 'embedding'
                ) AND NOT EXISTS (
                    SELECT 1 FROM pg_indexes 
                    WHERE indexname = 'idx_code_chunks_embedding'
                ) THEN
                    CREATE INDEX idx_code_chunks_embedding 
                    ON code_chunks USING hnsw (embedding vector_cosine_ops);
                END IF;
            END $$;
        """)


async def close_db():
    """Close database connection pool."""
    global _pool
    if _pool:
        await _pool.close()


async def insert_chunks(chunks: List[Dict[str, any]]) -> int:
    """
    Insert multiple code chunks with embeddings into the database.
    
    Args:
        chunks: List of chunk dictionaries with keys:
                - repo_name
                - file_path
                - chunk_id
                - text
                - embedding (optional, list of floats)
    
    Returns:
        Number of chunks inserted
    """
    async with _pool.acquire() as conn:
        # Insert chunks one by one to handle vector type properly
        # asyncpg needs explicit casting for vector types
        inserted_count = 0
        
        for chunk in chunks:
            embedding = chunk.get("embedding")
            
            if embedding:
                # Convert list to string format for pgvector: '[0.1,0.2,0.3]'
                embedding_str = '[' + ','.join(str(x) for x in embedding) + ']'
            else:
                embedding_str = None
            
            await conn.execute("""
                INSERT INTO code_chunks (repo_name, file_path, chunk_id, content, embedding)
                VALUES ($1, $2, $3, $4, $5::vector)
                ON CONFLICT (repo_name, file_path, chunk_id) 
                DO UPDATE SET 
                    content = EXCLUDED.content,
                    embedding = EXCLUDED.embedding,
                    created_at = CURRENT_TIMESTAMP
            """, 
                chunk["repo_name"],
                chunk["file_path"],
                chunk["chunk_id"],
                chunk["text"],
                embedding_str
            )
            inserted_count += 1
        
        return inserted_count


async def get_chunks_by_repo(
    repo_name: str,
    limit: int = 100,
    offset: int = 0
) -> List[Dict]:
    """
    Retrieve chunks for a specific repository.
    
    Args:
        repo_name: Repository identifier (e.g., "pallets/flask")
        limit: Maximum number of chunks to return
        offset: Number of chunks to skip (for pagination)
    
    Returns:
        List of chunk dictionaries with metadata and content preview
    """
    async with _pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT 
                id,
                repo_name,
                file_path,
                chunk_id,
                LEFT(content, 200) as content_preview,
                LENGTH(content) as content_length,
                created_at
            FROM code_chunks
            WHERE repo_name = $1
            ORDER BY file_path, chunk_id
            LIMIT $2 OFFSET $3
        """, repo_name, limit, offset)
        
        return [dict(row) for row in rows]


async def get_repo_stats(repo_name: str) -> Optional[Dict]:
    """
    Get statistics for a repository.
    
    Returns:
        Dictionary with chunk_count, file_count, and last_updated
    """
    async with _pool.acquire() as conn:
        row = await conn.fetchrow("""
            SELECT 
                COUNT(*) as chunk_count,
                COUNT(DISTINCT file_path) as file_count,
                MAX(created_at) as last_updated
            FROM code_chunks
            WHERE repo_name = $1
        """, repo_name)
        
        if row and row["chunk_count"] > 0:
            return dict(row)
        return None


async def similarity_search(
    repo_name: str,
    query_embedding: List[float],
    top_k: int = 5
) -> List[Dict]:
    """
    Find most similar chunks using vector similarity search.
    
    Uses pgvector's cosine distance operator (<->) to find semantically
    similar code chunks based on embedding vectors.
    
    How it works:
    1. Query embedding is compared to all chunk embeddings
    2. Cosine distance is calculated (lower = more similar)
    3. Results are sorted by similarity
    4. Top K most similar chunks are returned
    
    This enables:
    - Semantic code search ("find authentication code")
    - Similar code discovery
    - RAG retrieval (find relevant context for LLM)
    
    Args:
        repo_name: Repository to search within
        query_embedding: Vector representation of the search query (1536 dims)
        top_k: Number of results to return
        
    Returns:
        List of most similar chunks with metadata and similarity scores
    """
    async with _pool.acquire() as conn:
        # Convert embedding list to string format for pgvector
        embedding_str = '[' + ','.join(str(x) for x in query_embedding) + ']'
        
        rows = await conn.fetch("""
            SELECT 
                id,
                repo_name,
                file_path,
                chunk_id,
                content,
                embedding <-> $1::vector as distance,
                1 - (embedding <-> $1::vector) as similarity
            FROM code_chunks
            WHERE repo_name = $2 AND embedding IS NOT NULL
            ORDER BY embedding <-> $1::vector
            LIMIT $3
        """, embedding_str, repo_name, top_k)
        
        return [dict(row) for row in rows]

