from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv
import httpx
import os

load_dotenv()

app = FastAPI(
    title="AVENGERS NEURAL GENESIS",
    version="0.1.0",
    description="Advanced Agentic Intelligence Platform"
)

MODEL = os.getenv("KIMI_MODEL", "kimi-k3.1-pro")
BASE_URL = os.getenv("KIMI_BASE_URL", "https://api.moonshot.ai/v1")
API_KEY = os.getenv("KIMI_API_KEY", "")

SYSTEM_PROMPT = """
You are AVENGERS NEURAL GENESIS, an advanced AI intelligence system.
Your responsibilities include:
- Deep reasoning and problem solving
- Software engineering and architecture
- Knowledge synthesis
- Structured planning
- Accurate, honest communication

Never claim to have executed an action that you have not executed.
"""

class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    model: str
    response: str

@app.get("/")
async def root():
    return {
        "system": "AVENGERS NEURAL GENESIS",
        "version": "0.1.0",
        "status": "operational"
    }

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "backend": "online",
        "foundation_model": MODEL,
        "api_key_configured": bool(API_KEY)
    }

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    if not API_KEY:
        raise HTTPException(
            status_code=503,
            detail="KIMI_API_KEY is not configured."
        )

    if not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    payload = {
        "model": MODEL,
        "reasoning_effort": "high",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": request.message}
        ]
    }

    try:
        async with httpx.AsyncClient(timeout=180.0) as client:
            result = await client.post(
                f"{BASE_URL}/chat/completions",
                headers={
                    "Authorization": f"Bearer {API_KEY}",
                    "Content-Type": "application/json"
                },
                json=payload
            )

        if result.status_code != 200:
            raise HTTPException(
                status_code=502,
                detail=f"Kimi API error ({result.status_code}): {result.text[:1000]}"
            )

        data = result.json()
        answer = data["choices"][0]["message"]["content"]

        return ChatResponse(model=MODEL, response=answer)

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc))
