# AI Code Agent

Production-style AI backend service built with FastAPI, Docker, and PostgreSQL + pgvector.

## Setup

1. Build and start services:
   ```bash
   docker-compose up --build
   ```

2. The API will be available at `http://localhost:8000`
   - Health endpoint: `http://localhost:8000/health`
   - API docs: `http://localhost:8000/docs`

3. PostgreSQL is available at `localhost:5432`
   - User: `postgres`
   - Password: `postgres`
   - Database: `ai_code_agent`

## Development

To run the backend locally (requires PostgreSQL running):

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

# ai-code-agent
