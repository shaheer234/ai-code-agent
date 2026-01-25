# 🤖 CodeBaseQA

> **Production-ready AI backend for semantic code search and question-answering using RAG (Retrieval-Augmented Generation)**

[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104-green.svg)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-blue.svg)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue.svg)](https://www.docker.com/)

---

## 🎯 Overview

**CodeBaseQA** is a semantic code search engine that enables developers to query codebases using natural language. Built with production-grade architecture, it combines vector embeddings, similarity search, and LLM generation to answer questions about code with source citations.

### Key Features

✨ **Semantic Code Search** - Find code by meaning, not keywords  
🔍 **RAG-Powered Q&A** - Ask questions about codebases and get grounded answers  
📚 **Repository Ingestion** - Automatically clone and index GitHub repositories  
🎯 **Intelligent Filtering** - Automatically prioritizes source code over test files  
⚡ **High Performance** - Sub-100ms search latency with HNSW indexing  
🔗 **Source Citations** - Every answer includes references to code chunks used  

---

## 🚀 Quick Start

### Prerequisites

- Docker and Docker Compose
- OpenAI API key

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/CodeBaseQA.git
   cd CodeBaseQA
   ```

2. **Set up environment variables**
   ```bash
   echo "OPENAI_API_KEY=your-api-key-here" > .env
   ```

3. **Start services**
   ```bash
   docker-compose up --build
   ```

4. **Verify it's running**
   ```bash
   curl http://localhost:8000/health
   # Returns: {"status": "healthy"}
   ```

### Example Usage

**Ingest a repository:**
```bash
curl -X POST http://localhost:8000/ingest \
  -H "Content-Type: application/json" \
  -d '{"repo_url": "https://github.com/pallets/flask"}'
```

**Ask a question:**
```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{
    "repo_name": "pallets/flask",
    "question": "How does Flask handle routing?",
    "top_k": 5
  }'
```

**Search for code:**
```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{
    "repo_name": "pallets/flask",
    "query": "authentication middleware",
    "top_k": 5
  }'
```

---

## 📋 Sample Output

### Ingest Response
```json
{
  "repo_name": "pallets/flask",
  "chunk_count": 1416,
  "status": "ingested_with_embeddings"
}
```

### Search Response
```json
{
  "query": "authentication middleware",
  "repo_name": "pallets/flask",
  "top_k": 5,
  "results": [
    {
      "file_path": "src/flask/app.py",
      "chunk_id": 42,
      "content": "def authenticate_user(request):\n    # Authentication logic here...",
      "similarity": 0.15,
      "distance": 0.85
    }
  ]
}
```

### RAG Question-Answering Response
```json
{
  "repo_name": "pallets/flask",
  "question": "How does Flask handle routing?",
  "answer": "Flask routes are defined using decorators by using the `@app.route(\"/\")` syntax, where the route is specified as an argument to the decorator. This is equivalent to defining a function and then calling `app.add_url_rule(\"/\", view_func=index)` to register the route manually.",
  "sources": [
    {
      "file_path": "src/flask/sansio/scaffold.py",
      "chunk_id": 33,
      "distance": 0.98
    },
    {
      "file_path": "src/flask/cli.py",
      "chunk_id": 82,
      "distance": 0.99
    }
  ]
}
```

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check |
| `POST` | `/ingest` | Ingest a GitHub repository |
| `GET` | `/repos/{repo_name}/chunks` | Retrieve chunks for a repository |
| `POST` | `/search` | Semantic code search |
| `POST` | `/ask` | Ask questions about code (RAG) |

### Interactive API Documentation

Once running, visit: **http://localhost:8000/docs** for Swagger UI

---

## 🏗️ Tech Stack

**Backend:**
- Python 3.11 with async/await
- FastAPI for high-performance APIs
- AsyncPG for database operations

**Database:**
- PostgreSQL 16 with pgvector extension
- HNSW indexing for fast similarity search
- Connection pooling for scalability

**AI/ML:**
- OpenAI embeddings (text-embedding-3-small)
- OpenAI Chat Completions (gpt-4o-mini)
- Vector similarity search (cosine distance)

**DevOps:**
- Docker & Docker Compose
- Containerized services
- Environment-based configuration

---

## 🔧 How It Works

### 1. **Repository Ingestion**
   - Clones GitHub repositories
   - Extracts Python files
   - Chunks code into searchable pieces (500 chars with 75-char overlap)
   - Generates embeddings for each chunk
   - Stores in PostgreSQL with vector support

### 2. **Semantic Search**
   - Converts query to embedding vector
   - Performs vector similarity search using pgvector
   - Returns top-k most relevant code chunks
   - Filters test files automatically

### 3. **RAG Question-Answering**
   - Retrieves relevant code chunks
   - Assembles context with file paths
   - Generates grounded answer using LLM
   - Returns answer with source citations
   - Enforces strict grounding (no hallucinations)

---

## 📊 Performance Metrics

- **Ingestion**: ~30-60 seconds for Flask repo (1,416 chunks)
- **Search Latency**: <100ms for similarity queries
- **RAG Response**: ~2-5 seconds (includes LLM generation)
- **Scalability**: Designed for 100K+ chunks per repository

### Tested Repository
- **Flask** (pallets/flask): 83 files → 1,416 chunks

---

## 🎓 Key Technical Achievements

✅ **Complete RAG Pipeline** - Retrieval-Augmented Generation with strict grounding  
✅ **Vector Similarity Search** - HNSW indexing for logarithmic-time queries  
✅ **Intelligent Filtering** - Automatic test file deprioritization  
✅ **Production Architecture** - Async patterns, connection pooling, error handling  
✅ **Batch Processing** - Efficient embedding generation for large repositories  
✅ **Source Citations** - Transparent attribution for all generated answers  

---

## 📁 Project Structure

```
CodeBaseQA/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI app & API endpoints
│   │   ├── ingest.py        # Repository cloning & extraction
│   │   ├── chunking.py      # Text chunking utilities
│   │   ├── embeddings.py    # OpenAI embedding generation
│   │   ├── database.py      # PostgreSQL operations & vector search
│   │   └── rag.py           # RAG pipeline implementation
│   ├── Dockerfile
│   └── requirements.txt
├── docker-compose.yml       # Service orchestration
├── .env                     # Environment variables (not in repo)
└── README.md
```

---

## 🔐 Environment Variables

Create a `.env` file in the project root:

```env
OPENAI_API_KEY=your-openai-api-key-here
```

The `.env` file is gitignored for security.

---

## 📚 Documentation

- **[NOTE.md](./NOTE.md)** - Complete project documentation and technical details
- **[SETUP_EMBEDDINGS.md](./SETUP_EMBEDDINGS.md)** - Detailed setup and testing guide

---

## 🛠️ Development

### Run Locally (without Docker)

1. **Install dependencies**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

2. **Set up PostgreSQL** (with pgvector extension)

3. **Set environment variables**
   ```bash
   export DATABASE_URL="postgresql://user:pass@localhost:5432/dbname"
   export OPENAI_API_KEY="your-key"
   ```

4. **Run the server**
   ```bash
   uvicorn app.main:app --reload
   ```

---

## 🎯 Use Cases

- **Code Discovery** - Find code by functionality, not file names
- **Onboarding** - Quickly understand large codebases
- **Documentation** - Generate answers about code behavior
- **Code Review** - Understand code patterns and implementations
- **Refactoring** - Find similar code across repositories

---

## 🚧 Future Enhancements

- [ ] AST-aware chunking (function/class boundaries)
- [ ] Multi-language support (beyond Python)
- [ ] Web UI for interactive queries
- [ ] Multi-repository search
- [ ] LangGraph orchestration for complex workflows
- [ ] Authentication and rate limiting

---

## 📝 License

This project is open source and available under the [MIT License](LICENSE).

---

## 👤 Author

**Shaheer Imran**
- GitHub: [@shaheer234](https://github.com/shaheer234)
- LinkedIn: [shaheer-imran-](https://www.linkedin.com/in/shaheer-imran-/)

---

## 🙏 Acknowledgments

- Built with [FastAPI](https://fastapi.tiangolo.com/)
- Vector search powered by [pgvector](https://github.com/pgvector/pgvector)
- Embeddings from [OpenAI](https://openai.com/)

---

<div align="center">

**⭐ Star this repo if you find it useful! ⭐**

Made with ❤️ for developers who want to understand code faster

</div>

