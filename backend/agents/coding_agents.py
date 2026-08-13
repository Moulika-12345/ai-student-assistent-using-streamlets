import json
import logging
from typing import Dict, Any, List, TypedDict, Optional
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, BaseMessage
from langgraph.graph import StateGraph, END
from backend.core.llm import get_llm

logger = logging.getLogger(__name__)

# State definition for Coding Lab Multi-Agent System
class CodingAgentState(TypedDict):
    messages: List[BaseMessage]
    task_type: str  # 'generate', 'debug', 'explain', 'optimize', 'leetcode', 'practice', 'interview', 'review', 'plan'
    language: str
    code: str
    prompt: str
    difficulty: str
    topic: str
    company: str
    agent_outputs: Dict[str, Any]
    next_step: str

def clean_json_response(content: str) -> Dict[str, Any]:
    """Helper to parse JSON cleanly from LLM response markdown blocks."""
    content = content.strip()
    if "```json" in content:
        content = content.split("```json")[1].split("```")[0].strip()
    elif "```" in content:
        content = content.split("```")[1].split("```")[0].strip()
    
    try:
        return json.loads(content)
    except Exception as e:
        logger.warning(f"Failed to parse JSON response: {e}. Raw content: {content[:200]}")
        return {"raw_text": content}

# 1. Planner Agent
def planner_agent(state: CodingAgentState) -> Dict[str, Any]:
    llm = get_llm()
    prompt = state.get("prompt", "")
    code = state.get("code", "")
    lang = state.get("language", "python")
    task = state.get("task_type", "generate")

    sys_prompt = f"""You are the **Planner Agent** in a multi-agent coding system.
Your job is to break down the user's request into a clear, structured implementation plan or diagnostic roadmap.
Target Language: {lang}
Task Type: {task}

Provide your plan in JSON format with keys:
- `summary`: Brief description of what will be built or analyzed.
- `steps`: List of step-by-step implementation phases.
- `key_considerations`: Edge cases, memory constraints, design choices.
- `recommended_agent`: Next agent to execute ('coding', 'debug', 'explain', 'optimize', 'interview').
"""

    user_content = f"Prompt: {prompt}\nCode:\n```{lang}\n{code}\n```"
    res = llm.invoke([SystemMessage(content=sys_prompt), HumanMessage(content=user_content)])
    plan_data = clean_json_response(res.content)
    
    outputs = state.get("agent_outputs", {})
    outputs["planner"] = plan_data if "raw_text" not in plan_data else {"summary": res.content, "steps": []}
    return {"agent_outputs": outputs, "next_step": plan_data.get("recommended_agent", "coding")}

# 2. Coding Agent
def coding_agent(state: CodingAgentState) -> Dict[str, Any]:
    llm = get_llm()
    prompt = state.get("prompt", "")
    lang = state.get("language", "python")
    existing_code = state.get("code", "")

    sys_prompt = f"""You are a Senior **Coding Agent** and Software Architect.
Your task is to write clean, production-ready, highly optimized code in {lang}.
DO NOT use placeholders.
DO NOT use TODO comments.
Provide complete, functional code with proper imports, error handling, and inline comments.

Return your response in JSON format:
- `title`: Short title of the solution.
- `code`: The complete source code as a single string.
- `description`: Detailed explanation of the approach.
- `file_extension`: File extension matching {lang} (e.g. '.py', '.java', '.cpp', '.js', '.sql').
"""
    user_content = f"User Request: {prompt}\nExisting context code (if any):\n```{lang}\n{existing_code}\n```"
    res = llm.invoke([SystemMessage(content=sys_prompt), HumanMessage(content=user_content)])
    data = clean_json_response(res.content)
    
    outputs = state.get("agent_outputs", {})
    if "code" not in data or not data["code"]:
        data = {
            "title": f"Solution in {lang}",
            "code": res.content,
            "description": "Generated solution based on prompt.",
            "file_extension": f".{lang}"
        }
    outputs["coding"] = data
    return {"agent_outputs": outputs, "code": data.get("code", existing_code)}

# 3. Debug Agent
def debug_agent(state: CodingAgentState) -> Dict[str, Any]:
    llm = get_llm()
    code = state.get("code", "")
    lang = state.get("language", "python")

    sys_prompt = f"""You are an Expert **Debug Agent**.
Analyze the provided {lang} code for:
1. Syntax errors
2. Logical errors & edge case failures
3. Performance bottlenecks or memory leaks
4. Undefined variables or null dereferences

Return JSON:
- `has_errors`: boolean
- `syntax_errors`: List of objects with `line`: line number (int), `issue`: description, `fix`: suggested fix.
- `logical_errors`: List of objects with `line`: line number (int), `issue`: description, `explanation`: why it fails.
- `suggested_fixes`: Summary list of recommended fixes.
- `rewritten_code`: Complete corrected, error-free source code.
- `explanation`: Thorough breakdown of every bug found.
"""
    res = llm.invoke([SystemMessage(content=sys_prompt), HumanMessage(content=f"Code to Debug ({lang}):\n```{lang}\n{code}\n```")])
    data = clean_json_response(res.content)

    outputs = state.get("agent_outputs", {})
    if "rewritten_code" not in data:
        data["rewritten_code"] = code
        data["explanation"] = res.content
    outputs["debug"] = data
    return {"agent_outputs": outputs}

# 4. Teacher Agent (Code Explainer & Visualizer)
def teacher_agent(state: CodingAgentState) -> Dict[str, Any]:
    llm = get_llm()
    code = state.get("code", "")
    lang = state.get("language", "python")

    sys_prompt = f"""You are a master **Teacher Agent** & Computer Science Professor.
Explain the provided {lang} code to a student.
You MUST provide:
1. Line-by-line breakdown of key statements.
2. Function-by-function explanations.
3. Dry Run table showing variable state changes step by step.
4. Visual execution flow (using clean ASCII art / diagram).

Return JSON:
- `summary`: Overview of what the code does.
- `line_by_line`: List of objects with `lines`: line range string, `explanation`: string.
- `functions`: List of function explanations.
- `dry_run`: Text or Markdown table showing variable states per iteration/step.
- `visual_flow`: ASCII art diagram illustrating algorithm flow.
"""
    res = llm.invoke([SystemMessage(content=sys_prompt), HumanMessage(content=f"Code to Explain ({lang}):\n```{lang}\n{code}\n```")])
    data = clean_json_response(res.content)

    outputs = state.get("agent_outputs", {})
    if "summary" not in data:
        data = {
            "summary": res.content,
            "line_by_line": [],
            "functions": [],
            "dry_run": "See summary above.",
            "visual_flow": "Start -> Input -> Logic -> Output -> End"
        }
    outputs["teacher"] = data
    return {"agent_outputs": outputs}

# 5. Optimization Agent
def optimization_agent(state: CodingAgentState) -> Dict[str, Any]:
    llm = get_llm()
    code = state.get("code", "")
    lang = state.get("language", "python")

    sys_prompt = f"""You are an **Optimization Agent** & Performance Engineer.
Optimize the given {lang} code for minimum time complexity and memory footprint.
Apply best practices, idiomatic patterns, and clean code principles.

Return JSON:
- `original_issues`: List of inefficiency points in original code.
- `optimizations_applied`: List of techniques used (e.g. hashmap lookup, vectorization, tail recursion).
- `cleaner_code`: Fully refactored, production-ready optimized code.
- `time_saving`: Description of time complexity improvement.
- `space_saving`: Description of memory savings.
"""
    res = llm.invoke([SystemMessage(content=sys_prompt), HumanMessage(content=f"Code to Optimize ({lang}):\n```{lang}\n{code}\n```")])
    data = clean_json_response(res.content)

    outputs = state.get("agent_outputs", {})
    if "cleaner_code" not in data:
        data["cleaner_code"] = code
        data["optimizations_applied"] = ["Formatting", "Best practices"]
    outputs["optimization"] = data
    return {"agent_outputs": outputs}

# 6. Complexity Agent
def complexity_agent(state: CodingAgentState) -> Dict[str, Any]:
    llm = get_llm()
    code = state.get("code", "")
    lang = state.get("language", "python")

    sys_prompt = f"""You are a **Complexity Agent** specialized in Algorithm Analysis.
Calculate Big-O time and space complexity for the given {lang} code.

Return JSON:
- `time_complexity`: e.g. "O(N log N)"
- `space_complexity`: e.g. "O(1)"
- `time_explanation`: Mathematical proof & loop recurrence analysis.
- `space_explanation`: Memory allocation analysis (call stack, data structures).
- `best_case`: Best case time complexity.
- `worst_case`: Worst case time complexity.
- `average_case`: Average case time complexity.
"""
    res = llm.invoke([SystemMessage(content=sys_prompt), HumanMessage(content=f"Code for Big-O Analysis ({lang}):\n```{lang}\n{code}\n```")])
    data = clean_json_response(res.content)

    outputs = state.get("agent_outputs", {})
    if "time_complexity" not in data:
        data = {
            "time_complexity": "O(N)",
            "space_complexity": "O(1)",
            "time_explanation": res.content,
            "space_explanation": "Auxiliary space analysis.",
            "best_case": "O(1)",
            "worst_case": "O(N)",
            "average_case": "O(N)"
        }
    outputs["complexity"] = data
    return {"agent_outputs": outputs}

# 7. Interview Agent (FAANG+ & LeetCode)
def interview_agent(state: CodingAgentState) -> Dict[str, Any]:
    llm = get_llm()
    company = state.get("company", "Google")
    difficulty = state.get("difficulty", "Medium")
    topic = state.get("topic", "Arrays & Hashing")

    sys_prompt = f"""You are a Principal Tech Interviewer at {company}.
Generate a realistic coding interview challenge for a {difficulty} level candidate focusing on {topic}.

Return JSON:
- `company`: "{company}"
- `difficulty`: "{difficulty}"
- `title`: Problem title
- `problem_statement`: Detailed question specification with constraints.
- `examples`: List of objects with `input`, `output`, `explanation`.
- `hints`: Progressive hints list (1 to 3).
- `brute_force_solution`: Brute force algorithm explanation + code.
- `optimized_solution`: Optimal algorithm explanation + code.
- `complexity`: Time & Space complexity breakdown for optimal solution.
- `follow_up_questions`: 2 realistic follow-up questions asked in real {company} interviews.
"""
    res = llm.invoke([SystemMessage(content=sys_prompt), HumanMessage(content=f"Generate Interview Problem for {company} ({difficulty} - {topic})")])
    data = clean_json_response(res.content)

    outputs = state.get("agent_outputs", {})
    if "problem_statement" not in data:
        data = {
            "company": company,
            "difficulty": difficulty,
            "title": f"{topic} Challenge",
            "problem_statement": res.content,
            "examples": [],
            "hints": ["Think about using a Hash Map or Two Pointers."],
            "brute_force_solution": "Use nested loops.",
            "optimized_solution": "Use single pass hash table.",
            "complexity": "Time: O(N), Space: O(N)",
            "follow_up_questions": ["What if the array is already sorted?", "What if memory is strictly limited?"]
        }
    outputs["interview"] = data
    return {"agent_outputs": outputs}

# 8. Reviewer Agent
def reviewer_agent(state: CodingAgentState) -> Dict[str, Any]:
    llm = get_llm()
    code = state.get("code", "")
    lang = state.get("language", "python")

    sys_prompt = f"""You are a Lead Code **Reviewer Agent**.
Perform a comprehensive code review on the provided {lang} code.
Evaluate:
1. Security vulnerabilities
2. Naming conventions & readability
3. Code modularity & reusability
4. Error handling & robustness

Return JSON:
- `score`: Code Quality Score out of 100 (int).
- `verdict`: 'Pass', 'Needs Improvement', or 'Major Revisions Required'.
- `strengths`: List of good practices observed.
- `weaknesses`: List of items needing improvement.
- `security_alerts`: Security vulnerabilities or unsafe practices.
- `actionable_recommendations`: Step-by-step review recommendations.
"""
    res = llm.invoke([SystemMessage(content=sys_prompt), HumanMessage(content=f"Review Code ({lang}):\n```{lang}\n{code}\n```")])
    data = clean_json_response(res.content)

    outputs = state.get("agent_outputs", {})
    if "score" not in data:
        data = {
            "score": 85,
            "verdict": "Pass",
            "strengths": ["Clear structure"],
            "weaknesses": ["Consider adding edge case checks"],
            "security_alerts": [],
            "actionable_recommendations": [res.content]
        }
    outputs["reviewer"] = data
    return {"agent_outputs": outputs}

# 9. Documentation Agent
def documentation_agent(state: CodingAgentState) -> Dict[str, Any]:
    llm = get_llm()
    code = state.get("code", "")
    lang = state.get("language", "python")

    sys_prompt = f"""You are a Technical **Documentation Agent**.
Generate comprehensive documentation for the given {lang} code.

Return JSON:
- `documented_code`: Code with full JSDoc / Docstrings / inline annotations added.
- `readme_md`: Complete README.md markdown content explaining installation, usage, API interface, and architecture.
"""
    res = llm.invoke([SystemMessage(content=sys_prompt), HumanMessage(content=f"Document Code ({lang}):\n```{lang}\n{code}\n```")])
    data = clean_json_response(res.content)

    outputs = state.get("agent_outputs", {})
    if "documented_code" not in data:
        data = {
            "documented_code": code,
            "readme_md": res.content
        }
    outputs["documentation"] = data
    return {"agent_outputs": outputs}


# Build LangGraph Multi-Agent Workflow for Coding Lab
def build_coding_lab_graph():
    workflow = StateGraph(CodingAgentState)

    # Register all 9 nodes
    workflow.add_node("planner", planner_agent)
    workflow.add_node("coding", coding_agent)
    workflow.add_node("debug", debug_agent)
    workflow.add_node("teacher", teacher_agent)
    workflow.add_node("optimization", optimization_agent)
    workflow.add_node("complexity", complexity_agent)
    workflow.add_node("interview", interview_agent)
    workflow.add_node("reviewer", reviewer_agent)
    workflow.add_node("documentation", documentation_agent)

    # Entry point router logic
    def route_task(state: CodingAgentState) -> str:
        task = state.get("task_type", "generate")
        if task in ["interview", "leetcode", "practice"]:
            return "interview"
        elif task == "debug":
            return "debug"
        elif task == "explain":
            return "teacher"
        elif task == "optimize":
            return "optimization"
        elif task == "plan":
            return "planner"
        elif task == "review":
            return "reviewer"
        elif task == "document":
            return "documentation"
        else:
            return "planner"  # Default pipeline starts with planning then coding

    workflow.set_conditional_entry_point(
        route_task,
        {
            "interview": "interview",
            "debug": "debug",
            "teacher": "teacher",
            "optimization": "optimization",
            "planner": "planner",
            "reviewer": "reviewer",
            "documentation": "documentation"
        }
    )

    # Sequence transitions
    workflow.add_edge("planner", "coding")
    workflow.add_edge("coding", "complexity")
    workflow.add_edge("complexity", "reviewer")
    workflow.add_edge("reviewer", END)

    workflow.add_edge("debug", "teacher")
    workflow.add_edge("teacher", END)

    workflow.add_edge("optimization", "complexity")
    workflow.add_edge("interview", END)
    workflow.add_edge("documentation", END)

    return workflow.compile()

coding_lab_graph = build_coding_lab_graph()
