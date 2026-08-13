import os
import sys
import time
import json
import sqlite3
import tempfile
import subprocess
import shutil
from pathlib import Path
from typing import Dict, Any, List, Optional

# Root path reference
ROOT_DIR = Path(__file__).resolve().parent.parent.parent
PROJECTS_DIR = ROOT_DIR / "temp" / "projects"
PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
INDEX_FILE = PROJECTS_DIR / "projects_index.json"

def _load_projects_index() -> Dict[str, Any]:
    if INDEX_FILE.exists():
        try:
            with open(INDEX_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def _save_projects_index(data: Dict[str, Any]):
    with open(INDEX_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

# --- Code Execution Engine ---
def execute_code(code: str, language: str = "python", input_data: str = "") -> Dict[str, Any]:
    """
    Executes source code in Python, Java, JavaScript, C, C++, or SQL.
    Returns stdout, stderr, execution_time_ms, memory_kb, and exit_code.
    """
    language = language.lower()
    start_time = time.time()

    if language == "python":
        return _execute_python(code, input_data, start_time)
    elif language == "sql":
        return _execute_sql(code, start_time)
    elif language in ["js", "javascript"]:
        return _execute_js(code, input_data, start_time)
    elif language == "java":
        return _execute_java(code, input_data, start_time)
    elif language in ["c", "c++", "cpp"]:
        return _execute_c_cpp(code, language, input_data, start_time)
    elif language in ["html", "css"]:
        execution_time = round((time.time() - start_time) * 1000, 2)
        return {
            "stdout": "HTML/CSS Render Ready",
            "stderr": "",
            "execution_time_ms": execution_time,
            "memory_kb": 120,
            "exit_code": 0,
            "html_content": code
        }
    else:
        return {
            "stdout": "",
            "stderr": f"Execution for language '{language}' is not supported locally.",
            "execution_time_ms": 0,
            "memory_kb": 0,
            "exit_code": 1
        }

def _execute_python(code: str, input_data: str, start_time: float) -> Dict[str, Any]:
    with tempfile.NamedTemporaryFile(suffix=".py", mode="w", delete=False, encoding="utf-8") as tf:
        tf.write(code)
        temp_path = tf.name

    try:
        proc = subprocess.Popen(
            [sys.executable, temp_path],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        stdout, stderr = proc.communicate(input=input_data, timeout=10)
        execution_time = round((time.time() - start_time) * 1000, 2)
        
        # Estimate memory usage
        memory_estimate = max(1024, len(code) * 2 + len(stdout))

        return {
            "stdout": stdout,
            "stderr": stderr,
            "execution_time_ms": execution_time,
            "memory_kb": round(memory_estimate / 1024, 2),
            "exit_code": proc.returncode
        }
    except subprocess.TimeoutExpired:
        proc.kill()
        return {
            "stdout": "",
            "stderr": "Error: Code execution timed out (Limit: 10s).",
            "execution_time_ms": 10000,
            "memory_kb": 0,
            "exit_code": -1
        }
    except Exception as e:
        return {
            "stdout": "",
            "stderr": f"Execution Exception: {str(e)}",
            "execution_time_ms": 0,
            "memory_kb": 0,
            "exit_code": 1
        }
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

def _execute_sql(code: str, start_time: float) -> Dict[str, Any]:
    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()
    stdout_buf = []
    stderr_buf = []

    try:
        statements = [s.strip() for s in code.split(";") if s.strip()]
        for stmt in statements:
            cursor.execute(stmt)
            if cursor.description:
                columns = [desc[0] for desc in cursor.description]
                rows = cursor.fetchall()
                stdout_buf.append(f"Columns: {columns}")
                for row in rows[:50]:  # Limit output to 50 rows
                    stdout_buf.append(str(row))
            else:
                stdout_buf.append(f"Executed: {stmt[:40]}... (Rows affected: {cursor.rowcount})")
        
        conn.commit()
        execution_time = round((time.time() - start_time) * 1000, 2)
        return {
            "stdout": "\n".join(stdout_buf),
            "stderr": "",
            "execution_time_ms": execution_time,
            "memory_kb": 512,
            "exit_code": 0
        }
    except Exception as e:
        execution_time = round((time.time() - start_time) * 1000, 2)
        return {
            "stdout": "\n".join(stdout_buf),
            "stderr": f"SQL Error: {str(e)}",
            "execution_time_ms": execution_time,
            "memory_kb": 0,
            "exit_code": 1
        }
    finally:
        conn.close()

def _execute_js(code: str, input_data: str, start_time: float) -> Dict[str, Any]:
    node_bin = shutil.which("node")
    if not node_bin:
        return {
            "stdout": "",
            "stderr": "Node.js environment not detected in system PATH. Install Node.js to execute JavaScript code locally.",
            "execution_time_ms": 0,
            "memory_kb": 0,
            "exit_code": 1
        }

    with tempfile.NamedTemporaryFile(suffix=".js", mode="w", delete=False, encoding="utf-8") as tf:
        tf.write(code)
        temp_path = tf.name

    try:
        proc = subprocess.Popen(
            [node_bin, temp_path],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        stdout, stderr = proc.communicate(input=input_data, timeout=10)
        execution_time = round((time.time() - start_time) * 1000, 2)
        return {
            "stdout": stdout,
            "stderr": stderr,
            "execution_time_ms": execution_time,
            "memory_kb": 2048,
            "exit_code": proc.returncode
        }
    except Exception as e:
        return {"stdout": "", "stderr": str(e), "execution_time_ms": 0, "memory_kb": 0, "exit_code": 1}
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

def _execute_java(code: str, input_data: str, start_time: float) -> Dict[str, Any]:
    javac_bin = shutil.which("javac")
    java_bin = shutil.which("java")
    if not javac_bin or not java_bin:
        return {
            "stdout": "",
            "stderr": "JDK (javac/java) compiler not detected in system PATH. Install Java Development Kit to compile & run Java locally.",
            "execution_time_ms": 0,
            "memory_kb": 0,
            "exit_code": 1
        }

    with tempfile.TemporaryDirectory() as tmpdir:
        java_file = Path(tmpdir) / "Main.java"
        # If class Main is missing, replace class name or wrap
        if "class Main" not in code:
            code = f"public class Main {{\n    public static void main(String[] args) {{\n{code}\n    }}\n}}"
        
        java_file.write_text(code, encoding="utf-8")
        
        # Compile
        compile_proc = subprocess.run([javac_bin, str(java_file)], capture_output=True, text=True)
        if compile_proc.returncode != 0:
            return {
                "stdout": "",
                "stderr": f"Java Compilation Error:\n{compile_proc.stderr}",
                "execution_time_ms": round((time.time() - start_time) * 1000, 2),
                "memory_kb": 0,
                "exit_code": compile_proc.returncode
            }

        # Run
        run_proc = subprocess.Popen(
            [java_bin, "-cp", tmpdir, "Main"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        stdout, stderr = run_proc.communicate(input=input_data, timeout=10)
        execution_time = round((time.time() - start_time) * 1000, 2)
        return {
            "stdout": stdout,
            "stderr": stderr,
            "execution_time_ms": execution_time,
            "memory_kb": 4096,
            "exit_code": run_proc.returncode
        }

def _execute_c_cpp(code: str, lang: str, input_data: str, start_time: float) -> Dict[str, Any]:
    compiler = shutil.which("g++") if lang in ["c++", "cpp"] else shutil.which("gcc")
    if not compiler:
        return {
            "stdout": "",
            "stderr": f"C/C++ Compiler ({lang}) not found in PATH. Install GCC/MinGW to compile & execute C/C++ code.",
            "execution_time_ms": 0,
            "memory_kb": 0,
            "exit_code": 1
        }

    with tempfile.TemporaryDirectory() as tmpdir:
        src_ext = ".cpp" if lang in ["c++", "cpp"] else ".c"
        src_file = Path(tmpdir) / f"main{src_ext}"
        exe_file = Path(tmpdir) / "main.exe"
        src_file.write_text(code, encoding="utf-8")

        compile_proc = subprocess.run([compiler, str(src_file), "-o", str(exe_file)], capture_output=True, text=True)
        if compile_proc.returncode != 0:
            return {
                "stdout": "",
                "stderr": f"Compilation Error:\n{compile_proc.stderr}",
                "execution_time_ms": round((time.time() - start_time) * 1000, 2),
                "memory_kb": 0,
                "exit_code": compile_proc.returncode
            }

        run_proc = subprocess.Popen(
            [str(exe_file)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        stdout, stderr = run_proc.communicate(input=input_data, timeout=10)
        execution_time = round((time.time() - start_time) * 1000, 2)
        return {
            "stdout": stdout,
            "stderr": stderr,
            "execution_time_ms": execution_time,
            "memory_kb": 1024,
            "exit_code": run_proc.returncode
        }


# --- Save / Load Project Workspace ---
def save_project(name: str, code: str, language: str = "python", description: str = "") -> Dict[str, Any]:
    index = _load_projects_index()
    filename = f"{name.lower().replace(' ', '_')}.json"
    project_path = PROJECTS_DIR / filename

    project_data = {
        "name": name,
        "language": language,
        "code": code,
        "description": description,
        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S")
    }

    with open(project_path, "w", encoding="utf-8") as f:
        json.dump(project_data, f, indent=2)

    index[name] = {
        "filename": filename,
        "language": language,
        "updated_at": project_data["updated_at"]
    }
    _save_projects_index(index)
    return {"status": "success", "message": f"Project '{name}' saved successfully!"}

def load_project(name: str) -> Optional[Dict[str, Any]]:
    index = _load_projects_index()
    if name not in index:
        return None
    
    filename = index[name]["filename"]
    project_path = PROJECTS_DIR / filename
    if project_path.exists():
        with open(project_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None

def delete_project(name: str) -> bool:
    index = _load_projects_index()
    if name in index:
        filename = index[name]["filename"]
        project_path = PROJECTS_DIR / filename
        if project_path.exists():
            os.remove(project_path)
        del index[name]
        _save_projects_index(index)
        return True
    return False

def list_recent_projects() -> List[Dict[str, Any]]:
    index = _load_projects_index()
    res = []
    for name, item in index.items():
        res.append({
            "name": name,
            "language": item.get("language", "python"),
            "updated_at": item.get("updated_at", "")
        })
    res.sort(key=lambda x: x["updated_at"], reverse=True)
    return res


# --- Export Helpers ---
def export_file(code: str, language: str, format_type: str) -> tuple[bytes, str, str]:
    """
    Exports code to specified file format.
    Returns (bytes_content, filename, mime_type).
    """
    format_type = format_type.lower().strip(".")
    lang = language.lower()

    ext_map = {
        "python": "py",
        "java": "java",
        "c": "c",
        "c++": "cpp",
        "cpp": "cpp",
        "javascript": "js",
        "js": "js",
        "html": "html",
        "css": "css",
        "sql": "sql"
    }

    base_ext = ext_map.get(lang, "txt")
    filename = f"coding_lab_export.{format_type if format_type in ['pdf', 'docx'] else base_ext}"

    if format_type in ["py", "java", "cpp", "c", "js", "html", "css", "sql", "txt", "md"]:
        mime = "text/plain"
        if format_type == "html":
            mime = "text/html"
        return code.encode("utf-8"), filename, mime

    elif format_type == "pdf":
        # Generate styled PDF report
        try:
            from fitz import fitz  # PyMuPDF or simple text canvas fallback
        except ImportError:
            pass

        pdf_bytes = _create_styled_pdf(code, language)
        return pdf_bytes, "coding_lab_export.pdf", "application/pdf"

    elif format_type == "docx":
        docx_bytes = _create_styled_docx(code, language)
        return docx_bytes, "coding_lab_export.docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"

    return code.encode("utf-8"), f"export.{format_type}", "text/plain"


def _create_styled_pdf(code: str, language: str) -> bytes:
    """Creates a basic PDF document containing formatted code."""
    # PyMuPDF/fitz PDF generator or raw PDF stream
    try:
        import fitz
        doc = fitz.open()
        page = doc.new_page()
        text_lines = [
            f"AI Coding Lab - {language.upper()} Export",
            "=" * 50,
            "",
            code
        ]
        text_content = "\n".join(text_lines)
        rect = fitz.Rect(36, 36, 576, 756)
        page.insert_textbox(rect, text_content, fontsize=10, fontname="courier")
        pdf_bytes = doc.write()
        doc.close()
        return pdf_bytes
    except Exception:
        # Fallback simple raw PDF stream
        lines = code.split("\n")
        pdf_header = "%PDF-1.4\n1 0 obj <</Type /Catalog /Pages 2 0 R>> endobj\n2 0 obj <</Type /Pages /Kids [3 0 R] /Count 1>> endobj\n"
        page_obj = "3 0 obj <</Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources <</Font <</F1 5 0 R>>>> >> endobj\n"
        font_obj = "5 0 obj <</Type /Font /Subtype /Type1 /BaseFont /Courier>> endobj\n"
        
        stream_text = f"BT /F1 10 Tf 50 740 Td 12 TL (Coding Lab - {language.upper()} Export) Tj T* () Tj T*"
        for line in lines[:60]:
            clean_line = line.replace("(", "\\(").replace(")", "\\)")
            stream_text += f" ({clean_line}) Tj T*"
        stream_text += " ET"

        content_obj = f"4 0 obj <</Length {len(stream_text)}>> stream\n{stream_text}\nendstream\nendobj\n"
        pdf_full = f"{pdf_header}{page_obj}{font_obj}{content_obj}xref\n0 6\n0000000000 65535 f \ntrailer <</Size 6 /Root 1 0 R>>\nstartxref\n%%EOF"
        return pdf_full.encode("latin1", errors="ignore")


def _create_styled_docx(code: str, language: str) -> bytes:
    """Creates a docx file using python-docx."""
    try:
        import docx
        doc = docx.Document()
        doc.add_heading(f"Coding Lab Export ({language.upper()})", level=1)
        doc.add_paragraph(f"Generated by AI Student Assistant Coding Lab.")
        p = doc.add_paragraph()
        p.add_run(code).font.name = 'Courier New'
        
        with tempfile.NamedTemporaryFile(suffix=".docx", delete=False) as tmp:
            doc.save(tmp.name)
            tmp_path = tmp.name
        
        with open(tmp_path, "rb") as f:
            data = f.read()
        os.remove(tmp_path)
        return data
    except Exception as e:
        # Fallback docx byte stream / text
        return code.encode("utf-8")
