import streamlit as st
import sys
import os
import traceback

# Add root directory to sys.path to ensure backend modules can be imported seamlessly
root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from backend.core import check_ollama_connection
from frontend.pages.coding_lab import render_coding_lab

st.set_page_config(
    page_title="AI Multi-Agent Student Super Assistant",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

def render_ollama_sidebar_status():
    """Renders a live health status card for the local Ollama server in the sidebar."""
    st.sidebar.markdown("---")
    st.sidebar.subheader("🤖 Local LLM Engine")
    
    ollama_status = check_ollama_connection()
    if ollama_status['connected'] and ollama_status['model_available']:
        st.sidebar.success(f"🟢 **Ollama Online**\nModel: `{ollama_status.get('models', ['llama3.2:latest'])[0]}`")
    elif ollama_status['connected']:
        st.sidebar.warning("🟡 **Ollama Online**\nModel `llama3.2:latest` missing.")
        st.sidebar.info("Run command:\n`ollama pull llama3.2:latest`")
    else:
        st.sidebar.error("🔴 **Ollama Offline**")
        st.sidebar.info("Start Ollama local server:\n`ollama serve`")

def main():
    st.title("🎓 AI Multi-Agent Student Super Assistant")
    st.markdown("### Your Personal AI Teacher, Exam Coach, Coding Mentor & Project Guide (100% Offline via Ollama)")
    
    st.sidebar.title("Navigation")
    pages = [
        "Dashboard",
        "AI Chat Assistant",
        "Study Planner",
        "Exam Preparation",
        "Coding Lab",
        "Project Builder",
        "Document Analyzer",
        "Analytics Dashboard"
    ]
    
    selection = st.sidebar.radio("Go to", pages)
    render_ollama_sidebar_status()
    
    if selection == "Dashboard":
        st.header("Welcome to your Personalized Learning Platform")
        st.write("Select a module from the sidebar to get started!")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.info("📚 **Study Planner**\n\nGenerate daily & weekly plans.")
        with col2:
            st.success("📝 **Exam Prep**\n\nTake mock tests and quizzes.")
        with col3:
            st.warning("💻 **Coding Lab**\n\nDebug code, solve LeetCode & learn DSA.")

        st.markdown("---")
        st.subheader("🚀 Quick Launcher")
        q1, q2, q3, q4 = st.columns(4)
        with q1:
            st.metric("Offline LLM", "Ollama Llama 3.2", "Active")
        with q2:
            st.metric("Multi-Agents", "9 Agents", "Ready")
        with q3:
            st.metric("Coding Lab", "8 Languages", "Online")
        with q4:
            st.metric("Analytics Hub", "Realtime Metrics", "Active")

    elif selection == "AI Chat Assistant":
        st.header("Chat with your AI Assistant (Ollama Llama 3.2)")
        from backend.agents.orchestrator import app_graph
        from langchain_core.messages import HumanMessage
        
        if "messages" not in st.session_state:
            st.session_state.messages = []
            
        for msg in st.session_state.messages:
            st.chat_message(msg["role"]).write(msg["content"])
            
        if prompt := st.chat_input("Ask me anything..."):
            st.session_state.messages.append({"role": "user", "content": prompt})
            st.chat_message("user").write(prompt)
            
            with st.spinner("Ollama Llama 3.2 is thinking..."):
                try:
                    inputs = {"messages": [HumanMessage(content=prompt)]}
                    result = app_graph.invoke(inputs)
                    response_msg = result['messages'][-1].content
                    
                    st.session_state.messages.append({"role": "assistant", "content": response_msg})
                    st.chat_message("assistant").write(response_msg)
                except Exception as e:
                    st.error("Error during AI execution:")
                    st.code(traceback.format_exc(), language="text")
                    st.warning("Please verify that Ollama is running (`ollama serve`) and `llama3.2:latest` is pulled (`ollama pull llama3.2:latest`).")

    elif selection == "Coding Lab":
        render_coding_lab()

    elif selection == "Study Planner":
        st.header("📚 AI Study Planner & Timetable Generator")
        subject = st.text_input("Enter subject / course name:", "Data Structures & Algorithms")
        days = st.slider("Preparation Timeline (Days):", 1, 30, 7)
        if st.button("📅 Generate Study Plan"):
            from backend.agents.orchestrator import app_graph
            from langchain_core.messages import HumanMessage
            with st.spinner("Generating personalized study timetable..."):
                prompt = f"Create a detailed {days}-day study timetable for {subject} with daily goals and topics."
                inputs = {"messages": [HumanMessage(content=prompt)]}
                result = app_graph.invoke(inputs)
                st.markdown(result['messages'][-1].content)

    elif selection == "Exam Preparation":
        st.header("📝 Exam Coach & Quiz Generator")
        exam_subject = st.text_input("Exam Topic / Subject:", "Python Programming")
        num_q = st.slider("Number of Practice Questions:", 3, 10, 5)
        if st.button("📝 Generate Mock Quiz"):
            from backend.agents.orchestrator import app_graph
            from langchain_core.messages import HumanMessage
            with st.spinner("Generating mock quiz questions with explanations..."):
                prompt = f"Generate a {num_q}-question mock exam quiz for {exam_subject} with detailed answer keys."
                inputs = {"messages": [HumanMessage(content=prompt)]}
                result = app_graph.invoke(inputs)
                st.markdown(result['messages'][-1].content)

    elif selection == "Project Builder":
        st.header("🏗️ AI Project Architecture Guide")
        proj_idea = st.text_input("Project Concept / Domain:", "AI Student Learning Portal")
        if st.button("🚀 Generate Architecture & Roadmap"):
            from backend.agents.orchestrator import app_graph
            from langchain_core.messages import HumanMessage
            with st.spinner("Building project module breakdown and setup guide..."):
                prompt = f"Design a complete architecture roadmap and project specification for: {proj_idea}"
                inputs = {"messages": [HumanMessage(content=prompt)]}
                result = app_graph.invoke(inputs)
                st.markdown(result['messages'][-1].content)

    elif selection == "Document Analyzer":
        st.header("📄 Intelligent Document Analyzer")
        doc_file = st.file_uploader("Upload Notes or PDF/TXT Document:", type=["txt", "pdf", "docx", "md"])
        if doc_file is not None:
            text_content = doc_file.read().decode("utf-8", errors="ignore")
            st.text_area("Extracted Text Preview:", value=text_content[:1000], height=150)
            if st.button("🔍 Analyze Document"):
                from backend.agents.orchestrator import app_graph
                from langchain_core.messages import HumanMessage
                with st.spinner("Analyzing document content..."):
                    prompt = f"Summarize key insights and create 5 revision bullet points from this document text:\n{text_content[:3000]}"
                    inputs = {"messages": [HumanMessage(content=prompt)]}
                    result = app_graph.invoke(inputs)
                    st.markdown(result['messages'][-1].content)

    elif selection == "Analytics Dashboard":
        st.header("📊 Learning Analytics & Progress Dashboard")
        st.success("Your learning performance metrics are operating at peak efficiency.")
        c1, c2, c3 = st.columns(3)
        with c1:
            st.metric("Total Study Hours", "42.5 hrs", "+5.2 hrs this week")
        with c2:
            st.metric("Coding Lab Solved", "28 Problems", "89% Accuracy")
        with c3:
            st.metric("Mock Quizzes Completed", "14 Tests", "92% Average")

if __name__ == "__main__":
    main()
