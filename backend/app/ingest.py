import os
import tempfile
import shutil
from pathlib import Path
from typing import List, Dict
from git import Repo

from app.chunking import chunk_text


SKIP_DIRS = {
    ".git",
    "__pycache__",
    "venv",
    ".venv",
    "env",
    "node_modules",
    "dist",
    "build",
}


def extract_repo_name(repo_url: str) -> str:
    """
    Extract repository name from GitHub URL.
    
    Examples:
        https://github.com/user/repo.git -> user/repo
        https://github.com/user/repo -> user/repo
    """
    # Remove .git suffix if present
    url = repo_url.rstrip("/").replace(".git", "")
    
    # Extract the last two parts (owner/repo)
    parts = url.split("/")
    if len(parts) >= 2:
        return f"{parts[-2]}/{parts[-1]}"
    
    return "unknown/repo"


def ingest_repo(repo_url: str) -> List[Dict[str, str]]:
    """
    Clone a GitHub repository, extract Python files, and chunk them for RAG.
    
    This function performs the complete ingestion pipeline:
    1. Clone the repository
    2. Extract all .py files
    3. Split each file into overlapping chunks
    4. Return chunks with metadata for retrieval
    
    Why chunking at this stage?
    - Preparation for embedding generation (next step)
    - Each chunk will become a vector in the database
    - Smaller chunks = better retrieval precision
    - Overlapping chunks = context preservation
    
    Args:
        repo_url: URL of the GitHub repository to clone
        
    Returns:
        List of chunks, each containing:
        - repo_name: Owner/repository identifier
        - file_path: Relative path to the source file
        - chunk_id: Sequential identifier within the file
        - text: The chunk content
    """
    temp_dir = tempfile.mkdtemp()
    repo_name = extract_repo_name(repo_url)
    
    try:
        # Clone the repository
        Repo.clone_from(repo_url, temp_dir)
        
        # Collect all chunks from all Python files
        all_chunks = []
        
        for root, dirs, filenames in os.walk(temp_dir):
            # Skip excluded directories
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            
            for filename in filenames:
                if filename.endswith(".py"):
                    file_path = Path(root) / filename
                    relative_path = file_path.relative_to(temp_dir)
                    
                    try:
                        # Read file content with UTF-8 encoding
                        with open(file_path, "r", encoding="utf-8") as f:
                            content = f.read()
                        
                        # Split file into chunks
                        chunks = chunk_text(content)
                        
                        # Create chunk objects with metadata
                        for idx, chunk_text_content in enumerate(chunks):
                            all_chunks.append({
                                "repo_name": repo_name,
                                "file_path": str(relative_path),
                                "chunk_id": idx,
                                "text": chunk_text_content
                            })
                    
                    except (UnicodeDecodeError, IOError):
                        # Skip files that can't be read as UTF-8
                        continue
        
        return all_chunks
    
    finally:
        # Clean up temporary directory
        shutil.rmtree(temp_dir, ignore_errors=True)

