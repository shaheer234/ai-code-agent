"""
Embedding generation for code chunks.

This module handles converting text chunks into vector embeddings
for semantic search and retrieval.

Why embeddings?
- Enables semantic search (find by meaning, not just keywords)
- Foundation for RAG (Retrieval Augmented Generation)
- Allows similarity-based code discovery
"""

from openai import OpenAI
import os
from typing import List


# Initialize OpenAI client
_client = None


def get_openai_client():
    """Get or create OpenAI client."""
    global _client
    if _client is None:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError(
                "OPENAI_API_KEY environment variable not set. "
                "Set it in docker-compose.yml or use a local embedding model."
            )
        _client = OpenAI(api_key=api_key)
    return _client


def generate_embedding(text: str) -> List[float]:
    """
    Generate embedding vector for a text chunk.
    
    Uses OpenAI's text-embedding-3-small model:
    - Output dimension: 1536
    - Cost-effective for code embeddings
    - Good balance of quality and speed
    
    Alternative: Could use sentence-transformers for local embeddings
    (e.g., 'all-MiniLM-L6-v2' for free, offline processing)
    
    Args:
        text: The text to embed (chunk content)
        
    Returns:
        List of 1536 floats representing the embedding vector
    """
    client = get_openai_client()
    
    # Truncate if too long (OpenAI has token limits)
    max_chars = 8000  # ~2000 tokens
    if len(text) > max_chars:
        text = text[:max_chars]
    
    response = client.embeddings.create(
        model="text-embedding-3-small",
        input=text
    )
    
    return response.data[0].embedding


def generate_embeddings_batch(texts: List[str]) -> List[List[float]]:
    """
    Generate embeddings for multiple texts in a single API call.
    
    More efficient than calling generate_embedding() individually:
    - Reduces API calls (lower latency)
    - Reduces cost
    - Better for ingestion of large repos
    
    Args:
        texts: List of text chunks to embed
        
    Returns:
        List of embedding vectors (same order as input)
    """
    client = get_openai_client()
    
    # Truncate texts if needed
    max_chars = 8000
    truncated_texts = [
        text[:max_chars] if len(text) > max_chars else text
        for text in texts
    ]
    
    # OpenAI supports batch embedding requests
    response = client.embeddings.create(
        model="text-embedding-3-small",
        input=truncated_texts
    )
    
    # Extract embeddings in order
    return [item.embedding for item in response.data]


