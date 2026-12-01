import subprocess


SAFE_TERMINAL_COMMANDS = {
    "pwd": ["pwd"],
    "ls": ["ls"],
    "whoami": ["whoami"],
}


def run_terminal_command(command):
    if command not in SAFE_TERMINAL_COMMANDS:
        return {
            "success": False,
            "verified": False,
            "status": "failed",
            "output": "Unsafe or unknown terminal command.",
            "error": "Unsafe or unknown terminal command.",
        }

    try:
        result = subprocess.run(
            SAFE_TERMINAL_COMMANDS[command],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )

    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "verified": False,
            "status": "failed",
            "output": "",
            "error": "Terminal command timed out.",
        }

    except OSError as exc:
        return {
            "success": False,
            "verified": False,
            "status": "failed",
            "output": "",
            "error": str(exc),
        }

    success = result.returncode == 0

    return {
        "success": success,
        "verified": None,
        "status": "unverified" if success else "failed",
        "returncode": result.returncode,
        "output": result.stdout,
        "stderr": result.stderr,
        **(
            {}
            if success
            else {
                "error": (
                    f"Command exited with code {result.returncode}."
                )
            }
        ),
    }