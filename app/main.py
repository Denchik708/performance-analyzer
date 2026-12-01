from fastapi import FastAPI
app = FastAPI(title="Performance Test API", version="0.1.0")

@app.get("/health")
async def health():
    return {"status": "ok"}