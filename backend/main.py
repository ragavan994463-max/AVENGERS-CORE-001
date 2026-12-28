from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv
from pathlib import Path
import httpx
import os
import uuid

from backend.memory import initialize, save_message, get_history

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

app = FastAPI(
    title="AVENGERS NEURAL GENESIS",
    version="0.2.0",
    description="Persistent Agentic Intelligence Platform"
)

MODEL = os.getenv("KIMI_MODEL", "kimi-k3.1-pro")
BASE_URL = os.getenv("KIMI_BASE_URL", "https://api.moonshot.ai/v1")
API_KEY = os.getenv("KIMI_API_KEY", "")

SYSTEM_PROMPT = """
You are AVENGERS NEURAL GENESIS.
You are an advanced AI engineering and reasoning system.
Use conversation context accurately.
Be honest about limitations and never fabricate completed actions.
"""

@app.on_event("startup")
async def startup():
    initialize()

class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None

class ChatResponse(BaseModel):
    model: str
    session_id: str
    response: str

@app.get("/")
async def root():
    return {"system": "AVENGERS NEURAL GENESIS", "version": "0.2.0"}

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "memory": "enabled",
        "model": MODEL,
        "api_key_configured": bool(API_KEY)
    }

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    if not API_KEY:
        raise HTTPException(503, "Kimi API key is not configured.")

    if not request.message.strip():
        raise HTTPException(400, "Message cannot be empty.")

    session_id = request.session_id or str(uuid.uuid4())

    history = get_history(session_id, limit=30)

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend(
        {"role": item["role"], "content": item["content"]}
        for item in history
    )
    messages.append({"role": "user", "content": request.message})

    try:
        async with httpx.AsyncClient(timeout=180) as client:
            result = await client.post(
                f"{BASE_URL}/chat/completions",
                headers={
                    "Authorization": f"Bearer {API_KEY}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": MODEL,
                    "messages": messages
                }
            )

        if result.status_code != 200:
            raise HTTPException(
                502,
                f"Kimi API error {result.status_code}: {result.text[:1000]}"
            )

        answer = result.json()["choices"][0]["message"]["content"]

        save_message(session_id, "user", request.message)
        save_message(session_id, "assistant", answer)

        return ChatResponse(
            model=MODEL,
            session_id=session_id,
            response=answer
        )

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(502, str(exc))

@app.get("/sessions/{session_id}/history")
async def history(session_id: str):
    return {
        "session_id": session_id,
        "messages": get_history(session_id)
    }
