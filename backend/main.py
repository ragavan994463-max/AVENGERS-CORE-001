from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from dotenv import load_dotenv
from pathlib import Path
import httpx
import os
import uuid

from backend.memory import initialize, save_message, get_history
from backend.tools import execute_tool, tool_manifest
from backend.planner import create_plan, optimize_context
from backend.knowledge import initialize_knowledge, ingest, search_knowledge
from backend.workflows import initialize_workflows, create_workflow, get_workflow, list_workflows
from backend.agent_runtime import run_agent

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

app = FastAPI(
    title="AVENGERS NEURAL GENESIS",
    version="0.5.0",
    description="Cognitive and Agentic Intelligence Platform"
)

MODEL = os.getenv("KIMI_MODEL", "kimi-k3.1-pro")
BASE_URL = os.getenv("KIMI_BASE_URL", "https://api.moonshot.ai/v1")
API_KEY = os.getenv("KIMI_API_KEY", "")

SYSTEM_PROMPT = """
You are AVENGERS NEURAL GENESIS.
You are an advanced AI engineering and reasoning system.
Use supplied conversation history and retrieved knowledge when relevant.
Distinguish verified facts from assumptions.
Use the registered tools when they materially help answer the user.
For arithmetic, use calculator rather than guessing.
For text statistics, use text_analysis.
Never claim a tool was executed unless its result is supplied.
Never request or invent access to tools that are not provided.
"""

@app.on_event("startup")
async def startup():
    initialize()
    initialize_knowledge()
    initialize_workflows()

class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None

class DocumentRequest(BaseModel):
    title: str
    content: str

class PlanRequest(BaseModel):
    goal: str

@app.get("/")
async def root():
    return {"system": "AVENGERS NEURAL GENESIS", "version": "0.5.0"}

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "memory": "enabled",
        "knowledge": "enabled",
        "workflows": "enabled",
        "agent_runtime": "enabled",
        "model": MODEL,
        "api_key_configured": bool(API_KEY)
    }

@app.get("/tools")
async def list_tools():
    return {"tools": tool_manifest()}

@app.post("/execute")
async def execute(name: str, argument: str = ""):
    try:
        return {"tool": name, "result": execute_tool(name, argument)}
    except Exception as exc:
        raise HTTPException(400, str(exc))

@app.post("/plan")
async def plan(request: PlanRequest):
    try:
        return create_plan(request.goal)
    except ValueError as exc:
        raise HTTPException(400, str(exc))

@app.post("/knowledge/ingest")
async def knowledge_ingest(request: DocumentRequest):
    try:
        document_id = ingest(request.title, request.content)
        return {"status": "indexed", "document_id": document_id}
    except ValueError as exc:
        raise HTTPException(400, str(exc))

@app.get("/knowledge/search")
async def knowledge_search(q: str):
    return {"query": q, "results": search_knowledge(q)}

@app.post("/workflows")
async def workflow_create(request: PlanRequest):
    plan_data = create_plan(request.goal)
    workflow_id = create_workflow(request.goal, plan_data)
    return {"workflow_id": workflow_id, "plan": plan_data}

@app.get("/workflows")
async def workflow_list():
    return {"workflows": list_workflows()}

@app.get("/workflows/{workflow_id}")
async def workflow_get(workflow_id: str):
    result = get_workflow(workflow_id)
    if not result:
        raise HTTPException(404, "Workflow not found.")
    return result

@app.post("/agent")
async def agent(request: ChatRequest):
    if not API_KEY:
        raise HTTPException(503, "Kimi API key is not configured.")

    if not request.message.strip():
        raise HTTPException(400, "Message cannot be empty.")

    session_id = request.session_id or str(uuid.uuid4())
    history = optimize_context(get_history(session_id, 30))
    knowledge = search_knowledge(request.message, limit=3)

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    if knowledge:
        context = "\n\n".join(
            f"Document: {item['title']}\n{item['content']}"
            for item in knowledge
        )
        messages.append({
            "role": "system",
            "content": "Retrieved local knowledge:\n" + context
        })

    messages.extend(
        {"role": item["role"], "content": item["content"]}
        for item in history
    )
    messages.append({"role": "user", "content": request.message})

    try:
        async with httpx.AsyncClient(timeout=180) as client:
            result = await run_agent(
                client, messages, API_KEY, BASE_URL, MODEL
            )

        answer = result["response"]

        save_message(session_id, "user", request.message)
        save_message(session_id, "assistant", answer)

        return {
            "session_id": session_id,
            "model": MODEL,
            "response": answer,
            "tool_calls_executed": result["tool_calls_executed"],
            "tool_trace": result["tool_trace"],
            "knowledge_sources": [
                {"id": item["id"], "title": item["title"]}
                for item in knowledge
            ]
        }

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(502, str(exc))

@app.get("/sessions/{session_id}/history")
async def history(session_id: str):
    return {"session_id": session_id, "messages": get_history(session_id)}
