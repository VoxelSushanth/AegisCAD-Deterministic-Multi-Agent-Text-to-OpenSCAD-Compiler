"""
FastAPI Application Entry Point.
Provides REST API endpoints for the Text2SCAD Orchestrator.
"""

import asyncio
from typing import Optional, Dict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse, JSONResponse
from pydantic import BaseModel

from agent.graph import get_workflow
from agent.state import AgentState
from core.openscad_compiler import get_compiler
from core.config import settings


class GenerateRequest(BaseModel):
    """Request schema for STL generation endpoint."""
    prompt: str
    session_id: Optional[str] = None


class StreamEvent(BaseModel):
    """Schema for streaming state updates."""
    step: str
    retries: int
    is_complete: bool
    error: Optional[str] = None
    stl_available: bool = False


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup/shutdown events."""
    # Startup: Initialize workflow
    print(f"Starting Text2SCAD Orchestrator with max_retries={settings.max_retries}")
    yield
    # Shutdown: Cleanup if needed
    print("Shutting down Text2SCAD Orchestrator")


app = FastAPI(
    title="Text2SCAD Orchestrator",
    description="AI-powered compiler that translates natural language into validated 3D models",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS for frontend access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "text2scad-orchestrator"}


@app.post("/generate")
async def generate_stl(request: GenerateRequest):
    """
    Main endpoint to generate STL from natural language prompt.
    
    Executes the full LangGraph workflow and returns the STL file
    or detailed error information if compilation fails.
    """
    if not request.prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt cannot be empty")
    
    try:
        # Initialize workflow
        workflow = get_workflow()
        
        # Create initial state
        initial_state: AgentState = {
            "prompt": request.prompt,
            "entities": {},
            "scad_code": "",
            "errors": [],
            "stl_path": None,
            "retries": 0,
            "current_step": "initializing",
            "is_complete": False
        }
        
        # Execute the workflow
        final_state = await workflow.ainvoke(initial_state)
        
        # Check if we have a successful result
        if final_state.get("is_complete") and final_state.get("stl_path"):
            stl_path = final_state["stl_path"]
            
            # Return STL file as download
            compiler = get_compiler()
            stl_content = compiler.get_stl_content(stl_path)
            
            return Response(
                content=stl_content,
                media_type="application/sla",
                headers={
                    "Content-Disposition": f'attachment; filename="{final_state["entities"].get("object_name", "model")}.stl"'
                }
            )
        else:
            # Workflow failed - return error details
            errors = final_state.get("errors", ["Unknown error"])
            retries = final_state.get("retries", 0)
            
            return JSONResponse(
                status_code=500,
                content={
                    "success": False,
                    "error": "Compilation failed after maximum retries",
                    "errors": errors,
                    "retries": retries,
                    "scad_code": final_state.get("scad_code", ""),
                    "entities": final_state.get("entities", {})
                }
            )
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Workflow execution failed: {str(e)}")


@app.post("/generate/stream")
async def generate_stl_stream(request: GenerateRequest):
    """
    Streaming endpoint that yields state updates during workflow execution.
    
    Useful for real-time UI updates showing the agent's progress.
    """
    if not request.prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt cannot be empty")
    
    async def event_generator():
        try:
            workflow = get_workflow()
            
            initial_state: AgentState = {
                "prompt": request.prompt,
                "entities": {},
                "scad_code": "",
                "errors": [],
                "stl_path": None,
                "retries": 0,
                "current_step": "initializing",
                "is_complete": False
            }
            
            # Use astream_events for real-time updates (LangChain 0.1+)
            async for event in workflow.astream_events(initial_state, version="v2"):
                kind = event.get("type", "")
                
                # Extract relevant state information
                if kind == "on_chain_end" or kind == "on_chain_start":
                    state = event.get("data", {}).get("output", {})
                    if isinstance(state, dict):
                        yield_event = {
                            "step": state.get("current_step", "processing"),
                            "retries": state.get("retries", 0),
                            "is_complete": state.get("is_complete", False),
                            "error": state.get("errors", [])[-1] if state.get("errors") else None,
                            "stl_available": bool(state.get("stl_path"))
                        }
                        yield f"data: {yield_event.json()}\n\n"
            
            # Final state
            yield "data: {\"step\": \"complete\", \"is_complete\": true}\n\n"
            
        except Exception as e:
            yield f'data: {{"step": "error", "error": "{str(e)}"}}\n\n'
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )


@app.get("/stl/{filename}")
async def get_stl_file(filename: str):
    """
    Retrieve a previously generated STL file by filename.
    """
    compiler = get_compiler()
    stl_path = compiler.workspace_dir / filename
    
    if not stl_path.exists():
        raise HTTPException(status_code=404, detail="STL file not found")
    
    return FileResponse(
        path=str(stl_path),
        media_type="application/sla",
        filename=filename
    )


@app.get("/workspace/list")
async def list_workspace_files():
    """List all files in the workspace directory."""
    compiler = get_compiler()
    files = []
    
    for file in compiler.workspace_dir.iterdir():
        if file.is_file():
            files.append({
                "name": file.name,
                "size": file.stat().st_size,
                "type": "stl" if file.suffix == ".stl" else "scad"
            })
    
    return {"files": files}


# Import Response here to avoid circular imports at module level
from starlette.responses import Response
