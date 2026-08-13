from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any, List
from backend.agents.coding_agents import coding_lab_graph
from backend.modules.code_executor import execute_code, save_project, load_project, list_recent_projects

router = APIRouter(prefix="/api/coding", tags=["Coding Lab"])

class CodeExecutionRequest(BaseModel):
    code: str
    language: str = "python"
    input_data: Optional[str] = ""

class AgentTaskRequest(BaseModel):
    task_type: str = "generate"  # generate, debug, explain, optimize, leetcode, practice, interview
    language: str = "python"
    code: Optional[str] = ""
    prompt: Optional[str] = ""
    difficulty: Optional[str] = "Medium"
    topic: Optional[str] = "Arrays & Hashing"
    company: Optional[str] = "Google"

class SaveProjectRequest(BaseModel):
    name: str
    code: str
    language: str = "python"
    description: Optional[str] = ""

@router.post("/execute")
def run_code_endpoint(req: CodeExecutionRequest):
    try:
        res = execute_code(req.code, req.language, req.input_data)
        return res
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/process")
def process_agent_task(req: AgentTaskRequest):
    try:
        inputs = {
            "messages": [],
            "task_type": req.task_type,
            "language": req.language,
            "code": req.code or "",
            "prompt": req.prompt or "",
            "difficulty": req.difficulty,
            "topic": req.topic,
            "company": req.company,
            "agent_outputs": {},
            "next_step": "planner"
        }
        graph_res = coding_lab_graph.invoke(inputs)
        return graph_res.get("agent_outputs", {})
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/project/save")
def save_project_endpoint(req: SaveProjectRequest):
    return save_project(req.name, req.code, req.language, req.description)

@router.get("/project/load/{name}")
def load_project_endpoint(name: str):
    proj = load_project(name)
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    return proj

@router.get("/project/recent")
def recent_projects_endpoint():
    return list_recent_projects()
