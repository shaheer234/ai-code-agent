"""
Chunking utilities for preparing code files for RAG pipelines.

Why chunking?
- Large files exceed LLM context windows
- Smaller chunks improve retrieval precision
- Overlapping chunks preserve context across boundaries
- Enables efficient similarity search in vector databases (future step)
"""

from typing import List


def chunk_text(
    text: str,
    chunk_size: int = 500,
    overlap: int = 75
) -> List[str]:
    """
    Split text into overlapping chunks.
    
    This is a simple character-based chunking strategy. For production RAG:
    - Consider semantic chunking (sentence/paragraph boundaries)
    - Add metadata preservation (function names, class context)
    - Implement AST-aware chunking for code
    
    Args:
        text: The text to chunk
        chunk_size: Target size for each chunk (characters)
        overlap: Number of overlapping characters between chunks
        
    Returns:
        List of text chunks with overlap
    """
    if not text:
        return []
    
    # If text is smaller than chunk size, return as single chunk
    if len(text) <= chunk_size:
        return [text]
    
    chunks = []
    start = 0
    
    while start < len(text):
        # Define the end of the current chunk
        end = start + chunk_size
        
        # Extract chunk
        chunk = text[start:end]
        chunks.append(chunk)
        
        # Move start position forward, accounting for overlap
        # Ensure we make progress: if overlap >= chunk_size, this could infinite loop
        next_start = end - overlap
        
        # Prevent infinite loop: ensure we're moving forward
        if next_start <= start:
            break
        
        start = next_start
    
    return chunks

