from fastapi import FastAPI

app = FastAPI(title="AI Code Agent API")


@app.get("/health")
async def health():
    return {"status": "healthy"}

