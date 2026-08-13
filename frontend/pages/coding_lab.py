import streamlit as st
import sys
import os
import time
import traceback
from pathlib import Path

# Add project root directory to Python path
root_dir = Path(__file__).resolve().parent.parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from backend.agents.coding_agents import coding_lab_graph
from backend.modules.code_executor import execute_code, save_project, load_project, delete_project, list_recent_projects, export_file
from backend.modules.audio_engine import generate_audio

# Detect Ace Editor availability with seamless fallback
ACE_AVAILABLE = False
try:
    from streamlit_ace import st_ace
    ACE_AVAILABLE = True
except ImportError:
    ACE_AVAILABLE = False


def render_code_editor(initial_code: str, language: str, key_suffix: str = "") -> str:
    """Renders Monaco/Ace code editor or high-precision text editor with line numbers."""
    lang_ace_map = {
        "python": "python",
        "java": "java",
        "c": "c_cpp",
        "c++": "c_cpp",
        "javascript": "javascript",
        "html": "html",
        "css": "css",
        "sql": "sql"
    }

    if ACE_AVAILABLE:
        ace_lang = lang_ace_map.get(language.lower(), "python")
        edited_code = st_ace(
            value=initial_code,
            language=ace_lang,
            theme="monokai",
            keybinding="vscode",
            font_size=14,
            tab_size=4,
            show_gutter=True,
            show_print_margin=False,
            wrap=True,
            auto_update=True,
            key=f"ace_editor_{key_suffix}"
        )
        return edited_code if edited_code is not None else initial_code
    else:
        # Fallback editor with line counter and custom monospace CSS
        col_gutter, col_edit = st.columns([1, 15])
        lines = initial_code.split("\n")
        line_numbers = "\n".join(str(i + 1) for i in range(len(lines)))
        
        with col_gutter:
            st.text_area("Lines", value=line_numbers, height=350, disabled=True, key=f"gutter_{key_suffix}")
        with col_edit:
            edited = st.text_area(
                f"Editor ({language})",
                value=initial_code,
                height=350,
                key=f"raw_editor_{key_suffix}",
                help="Type or paste code here."
            )
        return edited


def render_coding_lab():
    """Main renderer for Coding Lab IDE experience."""
    st.markdown("""
        <style>
            .stTextArea textarea {
                font-family: 'Courier New', Courier, monospace !important;
                font-size: 14px !important;
                background-color: #1e1e1e !important;
                color: #d4d4d4 !important;
            }
            .metric-box {
                background: #252526;
                padding: 10px;
                border-radius: 6px;
                border: 1px solid #3c3c3c;
                text-align: center;
            }
            .agent-badge {
                display: inline-block;
                background-color: #0e639c;
                color: white;
                padding: 3px 8px;
                border-radius: 12px;
                font-size: 12px;
                margin-right: 5px;
            }
        </style>
    """, unsafe_allow_html=True)

    st.title("💻 Production AI Coding Lab & Multi-Agent IDE")
    st.caption("Powered by LangGraph (9 Agents) & Ollama Llama 3.2 — 100% Offline & Private")

    # Initialize Session State
    if "current_code" not in st.session_state:
        st.session_state.current_code = (
            "def binary_search(arr, target):\n"
            "    left, right = 0, len(arr) - 1\n"
            "    while left <= right:\n"
            "        mid = (left + right) // 2\n"
            "        if arr[mid] == target:\n"
            "            return mid\n"
            "        elif arr[mid] < target:\n"
            "            left = mid + 1\n"
            "        else:\n"
            "            right = mid - 1\n"
            "    return -1\n\n"
            "# Test Case\n"
            "numbers = [1, 3, 5, 7, 9, 11, 15, 20]\n"
            "result = binary_search(numbers, 7)\n"
            "print(f'Target 7 found at index: {result}')\n"
        )
    if "current_language" not in st.session_state:
        st.session_state.current_language = "python"
    if "execution_result" not in st.session_state:
        st.session_state.execution_result = None
    if "agent_outputs" not in st.session_state:
        st.session_state.agent_outputs = {}
    if "active_project_name" not in st.session_state:
        st.session_state.active_project_name = "Untitled_Project"
    if "voice_audio_path" not in st.session_state:
        st.session_state.voice_audio_path = None

    # Top Toolbar
    t1, t2, t3, t4, t5 = st.columns([2, 2, 2, 2, 2])
    with t1:
        language = st.selectbox(
            "🔤 Language:",
            ["python", "java", "c", "c++", "javascript", "html", "css", "sql"],
            index=["python", "java", "c", "c++", "javascript", "html", "css", "sql"].index(st.session_state.current_language)
        )
        st.session_state.current_language = language

    with t2:
        mode = st.selectbox(
            "🎯 Mode:",
            ["Modern IDE", "AI Debugger", "Code Explainer", "Optimizer", "LeetCode Mode", "Practice Mode", "Interview Mode", "Voice Mode"]
        )

    with t3:
        st.write("📁 **Active Project:**")
        st.caption(f"`{st.session_state.active_project_name}`")

    with t4:
        export_fmt = st.selectbox("📥 Export Format:", ["py", "java", "cpp", "js", "pdf", "docx", "md"])

    with t5:
        exp_bytes, exp_filename, exp_mime = export_file(st.session_state.current_code, language, export_fmt)
        st.download_button(
            label=f"💾 Download .{export_fmt}",
            data=exp_bytes,
            file_name=exp_filename,
            mime=exp_mime,
            use_container_width=True
        )

    st.markdown("---")

    # 4-PANE LAYOUT: Left (Explorer), Middle (Editor & Console), Right (AI Assistant & Multi-Agent Workspace)
    col_explorer, col_main_editor, col_ai_assistant = st.columns([1.2, 3, 2.8])

    # ==================== LEFT PANE: EXPLORER & MODES ====================
    with col_explorer:
        st.subheader("📂 Explorer")

        with st.expander("💾 Save / Load Projects", expanded=True):
            proj_name = st.text_input("Project Name:", value=st.session_state.active_project_name)
            if st.button("💾 Save Project", use_container_width=True):
                res = save_project(proj_name, st.session_state.current_code, language)
                st.session_state.active_project_name = proj_name
                st.success(res["message"])

            recent_list = list_recent_projects()
            if recent_list:
                selected_recent = st.selectbox("Recent Projects:", ["-- Select --"] + [p["name"] for p in recent_list])
                if selected_recent != "-- Select --":
                    c_load, c_del = st.columns(2)
                    with c_load:
                        if st.button("📂 Load", use_container_width=True):
                            loaded = load_project(selected_recent)
                            if loaded:
                                st.session_state.current_code = loaded["code"]
                                st.session_state.current_language = loaded.get("language", "python")
                                st.session_state.active_project_name = loaded["name"]
                                st.rerun()
                    with c_del:
                        if st.button("🗑️ Delete", use_container_width=True):
                            delete_project(selected_recent)
                            st.success(f"Deleted '{selected_recent}'")
                            st.rerun()

        # Mode Specific Explorer Tools
        if mode == "LeetCode Mode":
            st.subheader("🏆 LeetCode Hub")
            difficulty = st.select_slider("Difficulty:", options=["Easy", "Medium", "Hard"])
            lc_topic = st.selectbox("Topic:", ["Arrays & Hashing", "Two Pointers", "Sliding Window", "Binary Search", "Trees", "Graphs", "DP"])
            if st.button("⚡ Generate Challenge", type="primary", use_container_width=True):
                with st.spinner("Generating LeetCode problem..."):
                    inputs = {
                        "task_type": "leetcode",
                        "language": language,
                        "difficulty": difficulty,
                        "topic": lc_topic,
                        "company": "Google",
                        "agent_outputs": {}
                    }
                    res = coding_lab_graph.invoke(inputs)
                    st.session_state.agent_outputs = res.get("agent_outputs", {})
                    if "interview" in st.session_state.agent_outputs:
                        sol = st.session_state.agent_outputs["interview"].get("optimized_solution", "")
                        if sol:
                            st.session_state.current_code = sol
                            st.rerun()

        elif mode == "Practice Mode":
            st.subheader("📚 DSA Practice")
            dsa_topic = st.selectbox(
                "Select Category:",
                [
                    "Arrays", "Strings", "Linked List", "Trees", "Graphs",
                    "Dynamic Programming", "Recursion", "Backtracking",
                    "Greedy", "Heap", "Stack", "Queue", "HashMap",
                    "Binary Search", "Sliding Window", "System Design"
                ]
            )
            if st.button("🚀 Load Practice Problem", use_container_width=True):
                with st.spinner(f"Loading {dsa_topic} practice question..."):
                    inputs = {
                        "task_type": "practice",
                        "language": language,
                        "difficulty": "Medium",
                        "topic": dsa_topic,
                        "company": "Amazon",
                        "agent_outputs": {}
                    }
                    res = coding_lab_graph.invoke(inputs)
                    st.session_state.agent_outputs = res.get("agent_outputs", {})
                    st.rerun()

        elif mode == "Interview Mode":
            st.subheader("🏢 FAANG+ Interview")
            company = st.selectbox(
                "Company Target:",
                ["Amazon", "Google", "Microsoft", "Meta", "Adobe", "Oracle", "Netflix", "Uber"]
            )
            diff = st.selectbox("Interview Level:", ["Easy", "Medium", "Hard"])
            if st.button("🎤 Start Mock Interview", type="primary", use_container_width=True):
                with st.spinner(f"Simulating {company} interview question..."):
                    inputs = {
                        "task_type": "interview",
                        "language": language,
                        "difficulty": diff,
                        "topic": "Algorithms",
                        "company": company,
                        "agent_outputs": {}
                    }
                    res = coding_lab_graph.invoke(inputs)
                    st.session_state.agent_outputs = res.get("agent_outputs", {})
                    st.rerun()

        elif mode == "Voice Mode":
            st.subheader("🎙️ Voice Assistant")
            st.info("Ask coding questions using speech or listen to step-by-step audio explanations.")
            audio_prompt = st.text_input("Voice Query / Prompt:", value="Explain binary search time complexity.")
            if st.button("🔊 Synthesize Speech Output", use_container_width=True):
                with st.spinner("Generating audio narration via backend audio engine..."):
                    temp_audio = root_dir / "temp" / "coding_voice_explanation.mp3"
                    generate_audio(audio_prompt, str(temp_audio))
                    st.session_state.voice_audio_path = str(temp_audio)
            
            if st.session_state.voice_audio_path and os.path.exists(st.session_state.voice_audio_path):
                st.audio(st.session_state.voice_audio_path, format="audio/mp3")

    # ==================== MIDDLE PANE: CODE EDITOR & CONSOLE ====================
    with col_main_editor:
        st.subheader("📝 Monaco Code Editor")

        # Quick preset buttons for AI Generation
        p1, p2, p3 = st.columns(3)
        with p1:
            if st.button("💡 Preset: Binary Search"):
                st.session_state.current_code = (
                    "def binary_search(arr, target):\n"
                    "    left, right = 0, len(arr) - 1\n"
                    "    while left <= right:\n"
                    "        mid = (left + right) // 2\n"
                    "        if arr[mid] == target:\n"
                    "            return mid\n"
                    "        elif arr[mid] < target:\n"
                    "            left = mid + 1\n"
                    "        else:\n"
                    "            right = mid - 1\n"
                    "    return -1\n\n"
                    "print(binary_search([1, 2, 4, 6, 8, 10], 6))\n"
                )
                st.rerun()
        with p2:
            if st.button("🌐 Preset: REST API"):
                st.session_state.current_code = (
                    "from fastapi import FastAPI\n"
                    "app = FastAPI()\n\n"
                    "@app.get('/api/items')\n"
                    "def get_items():\n"
                    "    return [{'id': 1, 'name': 'Item A'}, {'id': 2, 'name': 'Item B'}]\n"
                )
                st.session_state.current_language = "python"
                st.rerun()
        with p3:
            if st.button("🌳 Preset: DFS Graph"):
                st.session_state.current_code = (
                    "def dfs(graph, node, visited=None):\n"
                    "    if visited is None:\n"
                    "        visited = set()\n"
                    "    if node not in visited:\n"
                    "        print(node, end=' ')\n"
                    "        visited.add(node)\n"
                    "        for neighbor in graph.get(node, []):\n"
                    "            dfs(graph, neighbor, visited)\n\n"
                    "graph = {'A': ['B', 'C'], 'B': ['D'], 'C': ['E'], 'D': [], 'E': []}\n"
                    "dfs(graph, 'A')\n"
                )
                st.session_state.current_language = "python"
                st.rerun()

        # Render Editor
        edited_code = render_code_editor(st.session_state.current_code, language, key_suffix="main")
        st.session_state.current_code = edited_code

        # Action Buttons
        act1, act2, act3, act4 = st.columns(4)
        with act1:
            if st.button("▶️ Run Code", type="primary", use_container_width=True):
                with st.spinner(f"Executing {language} code..."):
                    st.session_state.execution_result = execute_code(st.session_state.current_code, language)
        with act2:
            if st.button("🐞 AI Debug", use_container_width=True):
                with st.spinner("Debug Agent analyzing code..."):
                    inputs = {
                        "task_type": "debug",
                        "language": language,
                        "code": st.session_state.current_code,
                        "agent_outputs": {}
                    }
                    res = coding_lab_graph.invoke(inputs)
                    st.session_state.agent_outputs = res.get("agent_outputs", {})
        with act3:
            if st.button("📖 Explain", use_container_width=True):
                with st.spinner("Teacher Agent generating line-by-line breakdown..."):
                    inputs = {
                        "task_type": "explain",
                        "language": language,
                        "code": st.session_state.current_code,
                        "agent_outputs": {}
                    }
                    res = coding_lab_graph.invoke(inputs)
                    st.session_state.agent_outputs = res.get("agent_outputs", {})
        with act4:
            if st.button("⚡ Optimize", use_container_width=True):
                with st.spinner("Optimization Agent refactoring..."):
                    inputs = {
                        "task_type": "optimize",
                        "language": language,
                        "code": st.session_state.current_code,
                        "agent_outputs": {}
                    }
                    res = coding_lab_graph.invoke(inputs)
                    st.session_state.agent_outputs = res.get("agent_outputs", {})
                    if "optimization" in st.session_state.agent_outputs:
                        clean_c = st.session_state.agent_outputs["optimization"].get("cleaner_code")
                        if clean_c:
                            st.session_state.current_code = clean_c
                            st.rerun()

        # CONSOLE OUTPUT AREA
        st.subheader("🖥️ Execution Console & Metrics")
        if st.session_state.execution_result:
            res = st.session_state.execution_result
            m1, m2, m3 = st.columns(3)
            with m1:
                st.metric("Exit Code", res.get("exit_code", 0))
            with m2:
                st.metric("Execution Time", f"{res.get('execution_time_ms', 0)} ms")
            with m3:
                st.metric("Memory Usage", f"{res.get('memory_kb', 0)} KB")

            c_tabs = st.tabs(["Standard Output (stdout)", "Standard Error (stderr)", "HTML Preview"])
            with c_tabs[0]:
                st.code(res.get("stdout") or "No output returned.", language="text")
            with c_tabs[1]:
                err = res.get("stderr")
                if err:
                    st.error(err)
                else:
                    st.success("Clean execution with 0 errors!")
            with c_tabs[2]:
                if language in ["html", "css"] or "html_content" in res:
                    st.components.v1.html(res.get("html_content", st.session_state.current_code), height=250, scrolling=True)
                else:
                    st.info("HTML preview active for HTML/CSS files.")
        else:
            st.info("Click '▶️ Run Code' to compile/execute and view live stdout/stderr.")

    # ==================== RIGHT PANE: AI ASSISTANT & MULTI-AGENTS ====================
    with col_ai_assistant:
        st.subheader("🤖 Multi-Agent AI Workspace")
        st.markdown(
            '<span class="agent-badge">Teacher</span>'
            '<span class="agent-badge">Coding</span>'
            '<span class="agent-badge">Debug</span>'
            '<span class="agent-badge">Optimizer</span>'
            '<span class="agent-badge">Interview</span>'
            '<span class="agent-badge">Complexity</span>',
            unsafe_allow_html=True
        )

        ai_prompt = st.text_area(
            "Ask AI Code Generator / Assistant:",
            placeholder="e.g., 'Write Binary Search', 'Create REST API', 'Explain DFS'",
            height=90
        )

        if st.button("🚀 Send to Multi-Agent Team", type="primary", use_container_width=True):
            if ai_prompt.strip():
                with st.spinner("Collaborative 9-Agent Graph processing..."):
                    inputs = {
                        "task_type": "generate",
                        "language": language,
                        "code": st.session_state.current_code,
                        "prompt": ai_prompt,
                        "agent_outputs": {}
                    }
                    res = coding_lab_graph.invoke(inputs)
                    st.session_state.agent_outputs = res.get("agent_outputs", {})
                    if "coding" in st.session_state.agent_outputs:
                        gen_code = st.session_state.agent_outputs["coding"].get("code", "")
                        if gen_code:
                            st.session_state.current_code = gen_code
                            st.rerun()

        # Display Multi-Agent Outputs
        outputs = st.session_state.agent_outputs
        if outputs:
            tabs = st.tabs(["Planner & Code", "🐞 Debugger", "📖 Teacher", "⏱️ Complexity", "🏆 Interview"])

            with tabs[0]:
                if "planner" in outputs:
                    st.markdown("#### 📋 Implementation Plan")
                    st.write(outputs["planner"].get("summary", ""))
                    for step in outputs["planner"].get("steps", []):
                        st.markdown(f"- {step}")
                if "coding" in outputs:
                    st.markdown("#### 💻 Generated Solution")
                    st.write(outputs["coding"].get("description", ""))

            with tabs[1]:
                if "debug" in outputs:
                    dbg = outputs["debug"]
                    if dbg.get("has_errors"):
                        st.error("Errors Detected!")
                    else:
                        st.success("No syntax or logical errors found!")
                    st.write(dbg.get("explanation", ""))
                    if "syntax_errors" in dbg and dbg["syntax_errors"]:
                        st.write("**Problematic Line Highlights:**")
                        for err in dbg["syntax_errors"]:
                            st.markdown(f"🔴 Line `{err.get('line', '?')}`: {err.get('issue', '')} -> *Fix: {err.get('fix', '')}*")

            with tabs[2]:
                if "teacher" in outputs:
                    tch = outputs["teacher"]
                    st.markdown("#### 📖 Detailed Line-by-Line Breakdown")
                    st.write(tch.get("summary", ""))
                    if "dry_run" in tch:
                        st.markdown("#### 🔄 Dry Run Matrix")
                        st.markdown(tch["dry_run"])
                    if "visual_flow" in tch:
                        st.markdown("#### 📐 Visual Execution Flow")
                        st.code(tch["visual_flow"], language="text")

            with tabs[3]:
                if "complexity" in outputs:
                    cx = outputs["complexity"]
                    st.markdown(f"### ⏱️ Time Complexity: `{cx.get('time_complexity', 'O(N)')}`")
                    st.markdown(f"### 💾 Space Complexity: `{cx.get('space_complexity', 'O(1)')}`")
                    st.write(cx.get("time_explanation", ""))
                    st.write(cx.get("space_explanation", ""))

            with tabs[4]:
                if "interview" in outputs:
                    iv = outputs["interview"]
                    st.markdown(f"### 🏢 {iv.get('company', 'FAANG')} Interview Challenge: {iv.get('title', 'Question')}")
                    st.markdown(f"**Difficulty:** `{iv.get('difficulty', 'Medium')}`")
                    st.write(iv.get("problem_statement", ""))
                    if "hints" in iv:
                        st.markdown("**Hints:**")
                        for h in iv["hints"]:
                            st.markdown(f"- 💡 {h}")
                    if "follow_up_questions" in iv:
                        st.markdown("**Follow-up Interview Questions:**")
                        for fq in iv["follow_up_questions"]:
                            st.markdown(f"- ❓ {fq}")
        else:
            st.info("Submit a prompt or click an action button to view Multi-Agent analysis.")


if __name__ == "__main__":
    st.set_page_config(page_title="Coding Lab", page_icon="💻", layout="wide")
    render_coding_lab()
