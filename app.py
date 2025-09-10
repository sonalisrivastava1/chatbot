import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

# ✅ Correct NeMo Agent Toolkit import
from nat.runtime.loader import load_workflow

CONFIG_PATH = Path("config.yaml")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load workflow once at startup
    workflow_cm = load_workflow(CONFIG_PATH)
    workflow = await workflow_cm.__aenter__()
    app.state._workflow_cm = workflow_cm
    app.state.workflow = workflow
    try:
        yield
    finally:
        # Clean exit on shutdown
        await app.state._workflow_cm.__aexit__(None, None, None)

app = FastAPI(lifespan=lifespan)

# Serve static UI
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
async def get_ui():
    return Path("static/index.html").read_text(encoding="utf-8")

@app.post("/chat")
async def chat(request: Request):
    data = await request.json()
    user_message = data.get("message", "")

    async with app.state.workflow.run(user_message) as runner:
        result = await runner.result(to_type=str)

    return JSONResponse({"response": result})

if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
