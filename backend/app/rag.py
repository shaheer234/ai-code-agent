"""
Retrieval-Augmented Generation (RAG) for code question answering.

This module implements RAG by:
1. Retrieving relevant code chunks using semantic search
2. Assembling a grounded prompt with retrieved context
3. Generating answers using OpenAI Chat Completions
4. Enforcing strict grounding (no hallucinations)

Why RAG?
- Answers questions about codebases using actual code context
- Prevents LLM hallucinations by grounding in retrieved chunks
- Enables "how does X work?" queries on large codebases
"""

from typing import List, Dict, Optional
from app.embeddings import generate_embedding, get_openai_client
from app.database import similarity_search, get_repo_stats


async def answer_question(
    repo_name: str,
    question: str,
    top_k: int = 5
) -> Dict[str, any]:
    """
    Answer a question about a codebase using RAG.
    
    Pipeline:
    1. Generate embedding for the question
    2. Retrieve top-k most relevant code chunks (semantic search)
    3. Assemble prompt with retrieved chunks as context
    4. Call OpenAI Chat Completions to generate grounded answer
    5. Return answer + source chunks used
    
    Args:
        repo_name: Repository identifier (e.g., "pallets/flask")
        question: Natural language question about the codebase
        top_k: Number of chunks to retrieve for context
        
    Returns:
        Dictionary with:
        - answer: Generated answer (grounded in retrieved chunks)
        - sources: List of source chunks with metadata
    """
    # Verify repository exists
    stats = await get_repo_stats(repo_name)
    if not stats:
        raise ValueError(f"Repository '{repo_name}' not found")
    
    # Step 1: Generate embedding for the question
    question_embedding = generate_embedding(question)
    
    # Step 2: Retrieve relevant chunks using semantic search
    # Retrieve more chunks than needed to allow filtering
    retrieved_chunks = await similarity_search(
        repo_name=repo_name,
        query_embedding=question_embedding,
        top_k=top_k * 2  # Retrieve 2x to have options after filtering
    )
    
    if not retrieved_chunks:
        return {
            "answer": "I don't have enough information from the codebase to answer this question.",
            "sources": []
        }
    
    # Step 2a: Deprioritize test files
    # Filter out test files if non-test chunks are available
    def is_test_file(file_path: str) -> bool:
        """Check if a file path indicates a test file."""
        return (
            file_path.startswith("tests/") or
            "/tests/" in file_path or
            file_path.startswith("test_") or
            "/test_" in file_path
        )
    
    non_test_chunks = [chunk for chunk in retrieved_chunks if not is_test_file(chunk["file_path"])]
    test_chunks = [chunk for chunk in retrieved_chunks if is_test_file(chunk["file_path"])]
    
    # Prefer non-test chunks, fallback to test chunks if needed
    if non_test_chunks:
        filtered_chunks = non_test_chunks[:top_k]
    else:
        # Only test chunks available, use them as fallback
        filtered_chunks = test_chunks[:top_k]
    
    if not filtered_chunks:
        return {
            "answer": "I don't have enough information from the codebase to answer this question.",
            "sources": []
        }
    
    # Step 2b: Ensure distance is available (database already provides it)
    # Distance: lower = more similar (0 = identical, 2 = opposite)
    # We use distance directly as it's more intuitive and matches database output
    for chunk in filtered_chunks:
        chunk["distance"] = float(chunk.get("distance", 0.0))
    
    # Step 3: Assemble context from filtered chunks
    # Format: preserve file paths and chunk structure
    context_parts = []
    for chunk in filtered_chunks:
        context_parts.append(
            f"File: {chunk['file_path']}\n"
            f"Chunk {chunk['chunk_id']}:\n"
            f"{chunk['content']}\n"
        )
    
    context = "\n---\n".join(context_parts)
    
    # Step 4: Assemble system and user prompts
    system_prompt = (
        "You are a code assistant that answers questions about codebases. "
        "Answer ONLY using the provided context. "
        "If the answer is not contained in the context, say "
        "'I don't have enough information from the codebase.' "
        "Do not make up information or use knowledge outside the provided context."
    )
    
    user_prompt = (
        f"Context from codebase:\n\n{context}\n\n"
        f"Question: {question}\n\n"
        f"Answer the question using ONLY the code context provided above."
    )
    
    # Step 5: Call OpenAI Chat Completions
    client = get_openai_client()
    
    response = client.chat.completions.create(
        model="gpt-4o-mini",  # Cost-effective, good for code Q&A
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0.1,  # Low temperature for factual, grounded answers
        max_tokens=1000
    )
    
    answer = response.choices[0].message.content.strip()
    
    # Step 6: Format sources (extract metadata from filtered chunks)
    # Distance: lower = more similar (0 = identical, 2 = opposite)
    sources = [
        {
            "file_path": chunk["file_path"],
            "chunk_id": chunk["chunk_id"],
            "distance": float(chunk["distance"])  # Lower distance = more similar
        }
        for chunk in filtered_chunks
    ]
    
    return {
        "answer": answer,
        "sources": sources
    }

