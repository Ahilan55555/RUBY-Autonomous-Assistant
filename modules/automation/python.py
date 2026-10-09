import subprocess
import sys


def run_python_file(file_path):

    try:

        result = subprocess.run(
            [sys.executable, file_path],
            capture_output=True,
            text=True
        )

        return {
            "success": result.returncode == 0,
            "return_code": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr
        }

    except Exception as e:

        return {
            "success": False,
            "return_code": None,
            "stdout": "",
            "stderr": str(e)
        }