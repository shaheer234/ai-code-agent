# Semantic Search Setup Guide

## What Was Added

This update adds semantic search capabilities using OpenAI embeddings and pgvector.

### New Files
- `backend/app/embeddings.py` - Embedding generation using OpenAI API

### Modified Files
- `backend/app/database.py` - Added vector column and similarity search
- `backend/app/main.py` - Added `/search` endpoint, updated `/ingest`
- `backend/requirements.txt` - Added `openai==1.12.0`
- `docker-compose.yml` - Added `OPENAI_API_KEY` environment variable

## Setup Instructions

### 1. Get OpenAI API Key

1. Go to https://platform.openai.com/api-keys
2. Create a new API key
3. Copy the key (starts with `sk-...`)

### 2. Create `.env` File

Create a file named `.env` in the project root:

```bash
# In /Users/shaheerimran/ai-code-agent/
OPENAI_API_KEY=sk-your-actual-key-here
```

**Important**: Never commit this file to git!

### 3. Rebuild and Start

```bash
docker-compose down
docker-compose up --build
```

## Testing

### Test 1: Ingest with Embeddings

```bash
curl -X POST http://localhost:8000/ingest \
  -H "Content-Type: application/json" \
  -d '{"repo_url": "https://github.com/pallets/flask"}'
```

**Expected**: 
- Takes longer than before (generating embeddings)
- Returns: `{"repo_name": "pallets/flask", "chunk_count": 1416, "status": "ingested_with_embeddings"}`

### Test 2: Semantic Search

```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{
    "repo_name": "pallets/flask",
    "query": "authentication middleware",
    "top_k": 3
  }'
```

**Expected**:
```json
{
  "query": "authentication middleware",
  "repo_name": "pallets/flask",
  "top_k": 3,
  "results": [
    {
      "file_path": "src/flask/app.py",
      "chunk_id": 5,
      "content": "... actual code chunk ...",
      "similarity": 0.85,
      "distance": 0.15
    },
    ...
  ]
}
```

## How It Works

### Ingestion Pipeline (Updated)

```
GitHub Repo
    ↓
Clone & Extract .py files
    ↓
Chunk into 500-char pieces
    ↓
Generate embeddings (OpenAI API) ← NEW
    ↓
Store in PostgreSQL with vectors ← NEW
```

### Search Pipeline (NEW)

```
User Query: "authentication middleware"
    ↓
Generate query embedding (OpenAI API)
    ↓
Find similar vectors in database (pgvector)
    ↓
Return top K most similar chunks
```

## Database Schema Changes

The `code_chunks` table now has:

```sql
CREATE TABLE code_chunks (
    id UUID PRIMARY KEY,
    repo_name TEXT,
    file_path TEXT,
    chunk_id INTEGER,
    content TEXT,
    embedding VECTOR(1536),  -- NEW: OpenAI embedding
    created_at TIMESTAMP
);

-- NEW: Vector similarity index
CREATE INDEX idx_code_chunks_embedding 
ON code_chunks USING hnsw (embedding vector_cosine_ops);
```

## API Endpoints

### POST `/ingest`
- **Before**: Stored chunks only
- **Now**: Generates and stores embeddings too

### POST `/search` (NEW)
- **Input**: `{"repo_name": "...", "query": "...", "top_k": 5}`
- **Output**: Most semantically similar code chunks

### GET `/repos/{repo_name}/chunks`
- **Unchanged**: Still works for browsing

## Cost Considerations

**OpenAI Embedding Costs** (text-embedding-3-small):
- ~$0.02 per 1M tokens
- Flask repo (1,416 chunks) ≈ 200K tokens ≈ $0.004
- Very affordable for development

## Troubleshooting

### Error: "OPENAI_API_KEY environment variable not set"
- Make sure `.env` file exists
- Check `docker-compose.yml` has the environment variable
- Restart containers: `docker-compose down && docker-compose up`

### Error: "no results found"
- Repository might not have embeddings yet
- Re-ingest the repository with the new code

### Slow ingestion
- Normal! Generating embeddings takes time
- Flask repo: ~30-60 seconds for 1,416 chunks
- Uses batch API calls for efficiency

## Next Steps

You now have:
- ✅ Semantic code search
- ✅ Vector similarity retrieval
- ✅ Foundation for RAG

Ready for:
- LLM answer generation
- LangGraph agentic workflows
- Multi-repo search
- Hybrid search (keyword + semantic)


