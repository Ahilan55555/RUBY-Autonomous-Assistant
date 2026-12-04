from core.capability_contracts import REQUIRED_QUERY, NO_PARAMETERS, FILE_WRITE_QUERY
from core.capability_registry_v2 import (
    register_capability
)

from core.capability_registry_v2 import (
    capabilities
)

from modules.capabilities.file.read import (
    FileReadCapability
)

from modules.capabilities.file.create_folder import (
    FileCreateFolderCapability
)

from modules.capabilities.file.create_file import FileCreateFileCapability

from modules.capabilities.file.list import FileListCapability

from modules.capabilities.file.write import FileWriteCapability

from modules.capabilities.terminal.command import (
    TerminalCommandCapability
)

from modules.capabilities.python.run import PythonRunCapability

print(
    "REGISTER ID:",
    id(capabilities)
)


# -----------------------------------------
# Files
# -----------------------------------------

register_capability(
    "file",
    FileReadCapability(),
    "read",
    purpose="Read the contents of an existing file at the supplied path.",
    limitations=(
        "The query must contain only the file path. Preserve the user's "
        "relative, absolute, or ~ path. This capability reads an existing "
        "file and does not create or modify it."
    ),
    examples=[
        "read notes.txt",
        "read /tmp/report.txt",
        "show the contents of ~/ruby/README.md",
    ],
    parameters=REQUIRED_QUERY,
)

register_capability(
    "file",
    FileCreateFolderCapability(),
    target="create_folder",
    purpose="Create a directory at the specified path.",
    limitations="The query must contain only the directory path. If the user provides a relative path or only a directory name, resolve it relative to the user's home directory. If the user provides an absolute path or a path beginning with ~, preserve that path.",
    examples=[
        "create a folder called test",
        "create a directory named projects",
        "make a new folder verification",
        "create a folder projects/test",
        "create a folder /tmp/test",
        "create a folder ~/projects/test"
    ],
    parameters=REQUIRED_QUERY,
)
register_capability(
    "file",
    FileCreateFileCapability(),
    target="create_file",
    purpose="Create an empty file at the specified path.",
    limitations=(
    "The query must contain only the file path. "
    "If the user provides a relative path or only a file name, "
    "preserve it as a relative path and resolve it relative to "
    "the user's home directory during execution. "
    "If the user provides an absolute path or a path beginning "
    "with ~, preserve that path. "
    "Do not invent an absolute path when the user did not provide one. "
    "Do not use this capability when the user wants content written "
    "to the file."
),
    examples=[
        "create a file called test.txt",
        "create an empty file /tmp/test.txt",
        "make a new file named notes.txt"
    ],
    parameters=REQUIRED_QUERY,
)

register_capability(
    "file",
    FileListCapability(),
    "list",
    purpose="List files and directories in the current working directory.",
    limitations=(
        "No query is required. The capability lists the current working "
        "directory and does not create, edit, or delete files."
    ),
    examples=[
        "list files",
        "show the files in the current directory",
        "what files are in this folder",
    ],
    parameters=NO_PARAMETERS,
)

register_capability(
    "file",
    FileWriteCapability(),
    target="write",
    purpose="Write the specified content to the specified file path. The file is created if it does not already exist.",
    limitations="The query must contain: file_path|content",
    examples=[
        "write Hello to /tmp/test.txt",
        "save Robotics to robotics.txt"
    ],
    parameters=FILE_WRITE_QUERY,
)

# -----------------------------------------
# Terminal
# -----------------------------------------

register_capability(
    "terminal",
    TerminalCommandCapability(),
    target="pwd",
    purpose="Get the current working directory.",
    limitations="No additional query is required.",
    examples=[
        "show my current directory",
        "what is my current directory",
        "where am I in the terminal"
    ],
    parameters=NO_PARAMETERS,
)

register_capability(
    "terminal",
    TerminalCommandCapability(),
    target="ls",
    purpose="List files and directories in the current working directory.",
    limitations="No additional query is required.",
    examples=[
        "list the files here",
        "show the files in the current directory",
        "list my current directory"
    ],
    parameters=NO_PARAMETERS,
)

register_capability(
    "terminal",
    TerminalCommandCapability(),
    target="whoami",
    purpose="Show the current operating-system user.",
    limitations="No additional query is required.",
    examples=[
        "run whoami",
        "show the current terminal user"
    ],
    parameters=NO_PARAMETERS,
)

# -----------------------------------------
# Python
# -----------------------------------------

register_capability(
    "python",
    PythonRunCapability(),
    target="run",
    purpose="Execute an existing Python file and capture its output and errors.",
    limitations=(
        "The query must contain the path to an existing Python file. "
        "This capability executes Python files; it does not generate code."
    ),
    examples=[
        "run the Python file test.py",
        "execute /tmp/ruby_python_test.py",
        "run /tmp/ruby_python_test.py"
    ],
    parameters=REQUIRED_QUERY,
)