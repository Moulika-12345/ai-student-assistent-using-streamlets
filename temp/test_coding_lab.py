import sys
from pathlib import Path
root_dir = Path(__file__).resolve().parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from backend.modules.code_executor import execute_code, save_project, load_project, list_recent_projects, export_file

def test_code_executor():
    print("Testing Python Execution...")
    py_res = execute_code("print('Hello from Coding Lab')", "python")
    print("Python Result:", py_res)
    assert py_res["exit_code"] == 0
    assert "Hello from Coding Lab" in py_res["stdout"]

    print("Testing SQL Execution...")
    sql_code = "CREATE TABLE students (id INT, name TEXT); INSERT INTO students VALUES (1, 'Alice'); SELECT * FROM students;"
    sql_res = execute_code(sql_code, "sql")
    print("SQL Result:", sql_res)
    assert sql_res["exit_code"] == 0
    assert "Alice" in sql_res["stdout"]

    print("Testing Project Persistence...")
    save_project("Test_Proj", "print(123)", "python")
    loaded = load_project("Test_Proj")
    assert loaded is not None
    assert loaded["code"] == "print(123)"

    print("Testing File Export...")
    bytes_out, filename, mime = export_file("print(123)", "python", "pdf")
    assert len(bytes_out) > 0
    print(f"Exported PDF: {filename} ({len(bytes_out)} bytes)")

    print("All unit tests passed successfully!")

if __name__ == "__main__":
    test_code_executor()
