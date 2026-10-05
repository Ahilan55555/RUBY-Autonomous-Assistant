1. FILE: main.py


ROLE:
Top-level Ruby runtime entry point and orchestrator.

WORKFLOW:

asyncio.run(main())
        ↓
initialize_runtime()
        ↓
warmup_models()
        ↓
Create MonitorAgent
        ↓
Subscribe MonitorAgent to:
    ├── execution
    ├── recovery
    └── planning
        ↓
Create GoalRetryAgent
        ↓
Start background tasks:
    ├── GoalRetryAgent.retry_loop()
    ├── event_bus_worker()
    ├── event_worker()
    └── system_monitor()
        ↓
assistant_loop()
        ↓
Wait for user command
        ↓
input(">>>")
        ↓
command == "exit"?
    ├── YES → break
    │
    └── NO
         ↓
    handle_command(command)
         ↓
    Ruby command-processing pipeline
         ↓
    Return to input
        ↓
User enters "exit"
        ↓
shutdown_runtime()
        ↓
Cancel:
    ├── monitor_task
    ├── retry_task
    ├── worker_task
    └── event_bus_task
        ↓
Print "Assistant shutting down..."
        ↓
Ruby terminates


FUNCTIONS:

assistant_loop()
→ Receives commands.
→ Sends commands to handle_command().
→ Stops on "exit".

main()
→ Initializes runtime.
→ Starts models.
→ Creates event/recovery agents.
→ Starts background workers.
→ Runs assistant_loop().
→ Shuts down runtime and background tasks.


EVENT CONNECTION:

execution ──┐
recovery  ──┼──→ MonitorAgent.handle_event()
planning  ──┘


BACKGROUND SYSTEMS:

GoalRetryAgent → retry/recovery loop
event_bus_worker → event bus processing
event_worker → event queue processing
system_monitor → system monitoring


ROLE IN PROJECT:

main.py
→ Starts Ruby
→ Connects major runtime systems
→ Receives user commands
→ Passes commands to the router
→ Keeps background services running
→ Handles shutdown

1
***

2. FILE: bootstrap.py
PATH: core/bootstrap.py

ROLE:
Runtime initialization and shutdown manager for Ruby.

WORKFLOW:

initialize_runtime()
        ↓
Print "Initializing runtime..."
        ↓
load_memory()
        ↓
Scan modules/plugins/
        ↓
For each .py plugin
        ↓
Skip voice_plugin.py
        ↓
Create module name
        ↓
Create module path
        ↓
Import plugin dynamically
        ↓
register_plugin(module_name)
        ↓
Add module to loaded_plugins
        ↓
Check for register()
        ├── exists → call module.register()
        └── absent → continue
        ↓
Check for initialize()
        ├── exists
        │    ↓
        │  call module.initialize()
        │    ↓
        │  set plugin state = "active"
        │
        └── absent → continue
        ↓
Print "Loaded plugin: <module_name>"
        ↓
Register Runtime V2 capabilities
        ↓
Print "Runtime V2 capabilities registered."
        ↓
Print "Runtime initialized."


PLUGIN LOADING:

PLUGIN_FOLDER
    ↓
modules/plugins
    ↓
os.listdir()
    ↓
Check each filename
    ↓
filename == "voice_plugin.py"?
    ├── YES → skip
    └── NO
         ↓
filename ends with .py?
    ├── NO → skip
    └── YES
         ↓
Convert filename to module name
         ↓
modules.plugins.<module_name>
         ↓
importlib.import_module()


CAPABILITY REGISTRATION:

initialize_runtime()
        ↓
register_capability()
        │
        ├── google_search
        │
        ├── browser / search_google
        │
        ├── browser / open_url
        │
        ├── browser / search_youtube
        │
        ├── browser / ask_chatgpt
        │
        ├── screen / scroll
        │
        ├── screen / click_text
        │
        ├── screen / double_click_text
        │
        ├── screen / right_click_text
        │
        └── screen / type_at_text


RUNTIME CAPABILITIES:

google_search
→ Uses BrowserSearchCapability.
→ Searches Google using the browser.

browser / search_google
→ Uses BrowserSearchCapability.
→ Searches Google.

browser / open_url
→ Uses BrowserOpenURLCapability.
→ Opens a website URL.

browser / search_youtube
→ Uses BrowserSearchCapability.
→ Searches YouTube.

browser / ask_chatgpt
→ Uses BrowserSearchCapability.
→ Sends a prompt to ChatGPT.

screen / scroll
→ Uses ScreenCapability.
→ Scrolls the current screen.

screen / click_text
→ Uses ScreenCapability.
→ Finds visible text using screen OCR and clicks it.

screen / double_click_text
→ Uses ScreenCapability.
→ Finds visible text using screen OCR and double-clicks it.

screen / right_click_text
→ Uses ScreenCapability.
→ Finds visible text using screen OCR and right-clicks it.

screen / type_at_text
→ Uses ScreenCapability.
→ Finds visible text using OCR, clicks it, and types text.


SHUTDOWN WORKFLOW:

shutdown_runtime()
        ↓
Print "Shutting down runtime..."
        ↓
Iterate through loaded_plugins
        ↓
Does plugin have shutdown()?
        ├── NO → continue
        └── YES
             ↓
          Get shutdown function
             ↓
          Determine plugin name
             ↓
          set_plugin_state(
              plugin_name,
              "shutdown"
          )
             ↓
          Check whether shutdown()
          is asynchronous
             │
             ├── YES → await shutdown_fn()
             │
             └── NO → shutdown_fn()


FUNCTIONS:

initialize_runtime()
→ Loads Ruby's persistent memory.
→ Dynamically discovers Python plugins in modules/plugins.
→ Skips voice_plugin.py.
→ Dynamically imports discovered plugins.
→ Registers each plugin with the lifecycle manager.
→ Calls optional plugin.register().
→ Calls optional plugin.initialize().
→ Marks initialized plugins as active.
→ Registers Runtime V2 browser and screen capabilities.
→ Prints runtime initialization status.

shutdown_runtime()
→ Iterates through loaded plugins.
→ Checks whether each plugin provides shutdown().
→ Updates the plugin lifecycle state to "shutdown".
→ Executes synchronous or asynchronous shutdown functions.


CONNECTIONS:

main.py
    ↓
initialize_runtime()
    ↓
core/bootstrap.py


initialize_runtime()
    ↓
modules.memory.long_term_memory.load_memory()


initialize_runtime()
    ↓
core.lifecycle_manager.register_plugin()


initialize_runtime()
    ↓
core.lifecycle_manager.set_plugin_state()


initialize_runtime()
    ↓
core.capability_registry_v2.register_capability()


initialize_runtime()
    ↓
BrowserSearchCapability
BrowserOpenURLCapability
ScreenCapability


shutdown_runtime()
    ↓
loaded_plugins
    ↓
plugin.shutdown()


BACKGROUND SYSTEMS:

Plugin loading system
→ Dynamically discovers Python plugins from modules/plugins.

Plugin lifecycle system
→ Tracks plugin registration and active/shutdown states.

Persistent memory system
→ Loads long-term memory during runtime initialization.

Runtime V2 capability registry
→ Stores capabilities used by the newer Ruby execution/planning architecture.


ROLE IN PROJECT:

core/bootstrap.py
→ Prepares Ruby before command processing begins.
→ Loads persistent memory.
→ Loads and initializes plugins.
→ Registers runtime capabilities.
→ Maintains references to loaded plugins.
→ Provides the runtime shutdown mechanism.

It is the startup/shutdown boundary between main.py and the systems Ruby needs during execution.
2
***

3. FILE: router.py
PATH: core/router.py

ROLE:
Main command-routing entry point for Ruby. It receives a user command, handles conversation continuations, stores the command, parses it, routes recognized commands into the event queue, and falls back to the AdaptivePlanner when no direct route matches.

WORKFLOW:

1. handle_command(command) receives the user's command.

2. The command is stripped of surrounding whitespace.

3. If the command is empty, execution stops.

4. Ruby checks whether there is an active conversation continuation:
   → conversation_manager.resolve(command)

5. If a conversation resolution exists:
   → None:
      Continue normal command processing.

   → "cancel":
      Cancel the pending conversation and return.

   → "invalid_answer":
      Print that the answer is invalid and return.

   → "continue":
      Replace the current command with the resolved command and continue processing.

   → "answer":
      Store the follow-up answer in follow_up_answer and continue processing with the resolved command.

6. The command is stored:
   → save_command(command)

7. The command is also stored as an experience:
   → store_experience(command)

8. The command is converted to lowercase.

9. The command is passed to:
   → parse_command(command_lower)

10. If the parser returns a dictionary containing a "handler":
    → The router extracts the handler and arguments.
    → A priority-5 "command" event is placed into event_queue.
    → The router returns.

11. If the parser does not directly provide a handler:
    → The router extracts:
       verb
       target
       args

12. It constructs:
    → command_key = verb + target

13. Ruby checks whether the complete lowercase command exists in COMMANDS.

14. If it exists:
    → log_action(...)
    → Add a priority-5 "fixed_command" event to event_queue.
    → Return.

15. If the command_key exists in PARSED_COMMANDS:
    → Add a priority-5 "command" event to event_queue.
    → Return.

16. If no direct command route matches:
    → Create an AdaptivePlanner.

17. A planner context dictionary is created.

18. If the command came from a conversation follow-up:
    → follow_up_answer is added to planner_context.

19. The planner receives:
    → command
    → planner_context

20. The planner attempts recovery/planning using:
    → planner.recover(command, context=planner_context)

21. The provided current source dump ends while processing the planner clarification path.

FUNCTIONS:

handle_command(command)
→ Main entry point for processing a user command.
→ Handles conversation continuation.
→ Saves command/experience.
→ Parses the command.
→ Routes direct commands into the event queue.
→ Falls back to AdaptivePlanner when direct routing does not match.

CONNECTIONS:

main.py
→ calls handle_command(command)

core/conversation_manager.py
→ ConversationManager
→ Used to resolve pending conversational follow-ups.

core/parser.py
→ parse_command()
→ Converts the command into structured command information.

modules/memory/session_memory.py
→ save_command()
→ Stores the command in session memory.

modules/memory/experience_manager.py
→ store_experience()
→ Stores the command as an experience.

core/event_queue.py
→ event_queue
→ Receives priority-5 command/fixed_command events.

core/handlers.py
→ Provides direct command handlers.

modules/automation/apps.py
→ Provides application-opening functions.

modules/automation/browser.py
→ Provides browser-related actions.

modules/actions/file_actions.py
→ Provides file creation/opening actions.

modules/automation/files.py
→ Provides file listing.

core/file_handlers.py
→ Provides file command handlers.

core/code_handlers.py
→ Provides Python execution handler.

modules/agents/adaptive_planner.py
→ Used when direct command routing does not resolve the command.

BACKGROUND SYSTEMS:

COMMAND_WORDS
→ List of recognized high-level command words:
  open
  close
  search
  run
  create
  delete
  list
  show
  remind

COMMANDS
→ Fixed command mapping for exact commands such as:
  open terminal
  open chatgpt
  open firefox
  open sublime
  open youtube
  open github
  list files
  history
  open last folder

PARSED_COMMANDS
→ Maps structured verb-target combinations to handlers such as:
  run terminal
  create folder
  delete folder
  search google
  create file
  open file
  read file
  run python
  remind me

event_queue
→ Commands are not executed directly by router.py.
→ router.py places command events into the priority queue.
→ event_worker() later executes the handler.

ROLE IN PROJECT:

router.py is Ruby's command-dispatch layer.

The high-level flow is:

USER COMMAND
    ↓
handle_command()
    ↓
Conversation continuation check
    ↓
Save command / experience
    ↓
parse_command()
    ↓
Direct parser handler?
    ├── YES → event_queue
    │
    └── NO
          ↓
       Fixed command?
          ├── YES → event_queue
          │
          └── NO
                ↓
           Parsed command?
                ├── YES → event_queue
                │
                └── NO
                      ↓
                AdaptivePlanner
3
***

4. FILE: parser.py
PATH: core/parser.py

WORKFLOW:

ROLE:
Parses a user command using registered grammars first, then falls back to simple token-based parsing.

FUNCTIONS:

parse_command(command)
→ Converts the command to lowercase and removes surrounding whitespace.

→ Retrieves the registered grammars using get_grammars().

→ Iterates through each grammar.

→ Uses the grammar's regular-expression pattern with re.match().

→ If a grammar matches, returns:
  type
  handler
  args

→ If no grammar matches, splits the command into tokens.

→ The first token becomes verb.

→ The second token becomes target.

→ Remaining tokens become args.

→ Returns the token-based result containing:
  verb
  target
  args

CONNECTIONS:

core/router.py
→ Calls parse_command(command_lower).

core/grammar_registry.py
→ get_grammars()
→ Provides the grammar definitions used for grammar-based parsing.

core/router.py
→ Receives the parsed result.
→ If "handler" exists, router sends that handler directly to event_queue.
→ Otherwise, router uses verb, target and args for its fixed/parsed command routing.

ROLE IN PROJECT:

parser.py is Ruby's command parsing layer.

The flow is:

USER COMMAND
    ↓
core/router.py
    ↓
parse_command()
    ↓
get_grammars()
    ↓
Try grammar patterns
    ├── MATCH
    │     ↓
    │   Return type + handler + args
    │
    └── NO MATCH
          ↓
       Split into tokens
          ↓
       verb + target + args
          ↓
       Return parsed command
4
***

5. FILE: grammar_registry.py
PATH: core/grammar_registry.py

WORKFLOW:

ROLE:
Stores and provides Ruby's registered command grammars.

FUNCTIONS:

register_grammar(grammar)
→ Receives a grammar definition.
→ Adds the grammar to GRAMMAR_PATTERNS.

get_grammars()
→ Returns the current GRAMMAR_PATTERNS list.
→ Used by parser.py to retrieve all registered grammars for command matching.

CONNECTIONS:

core/parser.py
→ Calls get_grammars()
→ Receives the registered grammar patterns.
→ Tests each grammar pattern against the user command.

Other grammar-registration code
→ Can call register_grammar(grammar)
→ Adds grammar definitions to the shared GRAMMAR_PATTERNS list.

ROLE IN PROJECT:

grammar_registry.py acts as the central storage for grammar definitions.

The flow is:

Grammar Registration
    ↓
register_grammar(grammar)
    ↓
GRAMMAR_PATTERNS
    ↓
get_grammars()
    ↓
core/parser.py
    ↓
Grammar pattern matching
5
***

6. FILE: handlers.py
PATH: core/handlers.py

WORKFLOW:

ROLE:
Contains the command handlers used by Ruby to execute common parsed commands such as folder operations, Google searches, terminal commands, history, last-folder lookup, and reminders.

FUNCTIONS:

handle_create_folder(command, args)
→ Checks whether a folder name was provided.
→ If no argument exists, prints "Folder name missing." and returns.
→ If the first argument is "called" and another argument exists, uses the second argument as the folder name.
→ Otherwise, uses the first argument as the folder name.
→ Logs the command using log_action().
→ Creates the folder using create_folder().
→ Updates the context value "last_folder" with the created folder name.

handle_delete_folder(command, args)
→ Checks whether a folder name was provided.
→ If no argument exists, prints "Folder name missing." and returns.
→ Uses the first argument as the folder name.
→ Logs the command using log_action().
→ Deletes the folder using delete_folder().

handle_google_search(command, args)
→ Checks whether a search query was provided.
→ If no argument exists, prints "Search query missing." and returns.
→ Joins all arguments with spaces to construct the search query.
→ Logs the command using log_action().
→ Performs the search using google_search().

handle_terminal_command(command, args)
→ Checks whether a terminal command was provided.
→ If no argument exists, prints "Terminal command missing." and returns.
→ Joins all arguments with spaces to reconstruct the terminal command.
→ Logs the command using log_action().
→ Executes the command using run_terminal_command().

handle_history(command, args)
→ Retrieves command history using get_history().
→ If the history is empty, prints "No command history." and returns.
→ Otherwise, iterates through the history.
→ Prints each history item with a numbered index.

handle_open_last_folder(command, args)
→ Retrieves "last_folder" from context using get_context().
→ If no folder exists in context, prints "No folder in context." and returns.
→ Otherwise, prints the stored last folder.

handle_reminder(command, args)
→ Checks whether at least two arguments exist.
→ If fewer than two arguments exist, prints the expected usage:
  "Usage: remind me <message> in <seconds>"
→ Takes args[0] as the reminder message.
→ Converts args[1] to an integer delay.
→ Creates an asynchronous reminder task using asyncio.create_task().
→ Calls reminder_task(message, delay).
→ Prints confirmation containing the delay.
→ If the delay cannot be converted to an integer, catches ValueError and prints "Invalid time format."

CONNECTIONS:

core/router.py
→ Imports the handlers from this file.
→ Maps parsed commands such as:
  create folder
  delete folder
  search google
  run terminal
  remind me
→ Sends the selected handler to the event queue.

core/event_queue.py
→ Eventually executes the handler received from router.py.

core/logger.py
→ log_action()
→ Records commands handled by the folder, search, and terminal handlers.

modules/memory/session_memory.py
→ get_history()
→ Provides stored command history for handle_history().

modules/memory/context_manager.py
→ update_context()
→ Stores the most recently created folder.
→ get_context()
→ Retrieves the stored last folder.

core/scheduler.py
→ reminder_task()
→ Runs the asynchronous reminder operation.

modules/automation/terminal.py
→ run_terminal_command()
→ Executes terminal commands.

modules/automation/files.py
→ create_folder()
→ Creates folders.
→ delete_folder()
→ Deletes folders.

modules/automation/browser.py
→ google_search()
→ Performs Google searches.

ROLE IN PROJECT:

handlers.py is the execution-handler layer for several direct commands.

The flow is:

USER COMMAND
    ↓
core/router.py
    ↓
core/parser.py
    ↓
Command identified
    ↓
Corresponding handler from handlers.py
    ↓
Specific automation/memory/scheduler function
    ↓
Result / printed output

6
***

7. FILE: session_memory.py
PATH: modules/memory/session_memory.py

WORKFLOW:

ROLE:
Stores and retrieves Ruby's command history using a JSON file.

FUNCTIONS:

load_history()
→ Attempts to open data/history.json in read mode.
→ Loads the JSON content using json.load().
→ Returns the loaded history.
→ If any exception occurs, returns an empty list.

save_command(command)
→ Calls load_history() to retrieve the existing history.
→ Appends the new command to the history list.
→ Opens data/history.json in write mode.
→ Saves the updated history using json.dump().
→ Uses an indentation level of 4.

get_history()
→ Calls load_history().
→ Returns the current command history.

CONNECTIONS:

core/router.py
→ Calls save_command(command) when a command is received.

core/handlers.py
→ Calls get_history() for the history command.

data/history.json
→ Persistent storage location for command history.

ROLE IN PROJECT:

session_memory.py provides persistent command-history storage.

The flow is:

COMMAND
    ↓
core/router.py
    ↓
save_command()
    ↓
load_history()
    ↓
data/history.json
    ↓
Updated history saved

For history retrieval:

core/handlers.py
    ↓
get_history()
    ↓
load_history()
    ↓
data/history.json
    ↓
History returned

7
***

8. FILE: context_manager.py
PATH: modules/memory/context_manager.py

WORKFLOW:

ROLE:
Stores and retrieves persistent context values using a JSON file.

FUNCTIONS:

load_context()
→ Attempts to open data/context.json in read mode.
→ Loads the JSON content using json.load().
→ Returns the loaded context.
→ If any exception occurs, returns an empty dictionary.

save_context(context)
→ Opens data/context.json in write mode.
→ Saves the supplied context dictionary using json.dump().
→ Uses an indentation level of 4.

update_context(key, value)
→ Loads the existing context using load_context().
→ Updates the specified key with the supplied value.
→ Saves the updated context using save_context().

get_context(key)
→ Loads the current context using load_context().
→ Retrieves the value associated with the specified key.
→ Returns the value using context.get(key).

CONNECTIONS:

core/handlers.py
→ handle_create_folder()
→ Calls update_context("last_folder", folder_name) after creating a folder.

core/handlers.py
→ handle_open_last_folder()
→ Calls get_context("last_folder") to retrieve the previously stored folder.

data/context.json
→ Persistent storage location for context data.

ROLE IN PROJECT:

context_manager.py provides persistent key-value context storage.

The flow for updating context is:

COMMAND
    ↓
core/handlers.py
    ↓
update_context(key, value)
    ↓
load_context()
    ↓
Update key/value
    ↓
save_context()
    ↓
data/context.json

The flow for retrieving context is:

core/handlers.py
    ↓
get_context(key)
    ↓
load_context()
    ↓
data/context.json
    ↓
Return requested value

8
***

9. FILE: scheduler.py
PATH: core/scheduler.py

WORKFLOW:

ROLE:
Provides the asynchronous reminder task used by Ruby's reminder handler.

FUNCTIONS:

reminder_task(message, delay)
→ Waits asynchronously for the specified delay using asyncio.sleep().
→ Prints the reminder message after the delay.
→ Emits a "reminder_finished" event through the event bus.
→ Sends the reminder message as event data.

CONNECTIONS:

core/handlers.py
→ handle_reminder()
→ Creates reminder_task(message, delay) using asyncio.create_task().

core/event_bus.py
→ emit()
→ Receives the "reminder_finished" event after the reminder fires.

ROLE IN PROJECT:

scheduler.py provides the delayed execution part of Ruby's reminder flow.

The flow is:

USER COMMAND
    ↓
core/router.py
    ↓
handle_reminder()
    ↓
asyncio.create_task()
    ↓
reminder_task(message, delay)
    ↓
asyncio.sleep(delay)
    ↓
Print reminder
    ↓
emit("reminder_finished", {"message": message})
    ↓
core/event_bus.py

9
***

10. FILE: terminal.py
PATH: modules/automation/terminal.py

WORKFLOW:

ROLE:
Executes a restricted set of predefined terminal commands and returns the execution result.

FUNCTIONS:

run_terminal_command(command)
→ Checks whether the supplied command exists in SAFE_TERMINAL_COMMANDS.

→ If the command is not registered:
   → Returns:
     success = False
     output = "Unsafe or unknown terminal command."

→ If the command is registered:
   → Retrieves the corresponding command argument list.
   → Executes it using subprocess.run().
   → Captures standard output.
   → Uses text mode for the subprocess result.

→ Returns:
   success = True
   output = result.stdout

BACKGROUND SYSTEMS:

SAFE_TERMINAL_COMMANDS
→ Defines the terminal commands that this module allows:

pwd
→ Executes ["pwd"]

ls
→ Executes ["ls"]

whoami
→ Executes ["whoami"]

CONNECTIONS:

core/handlers.py
→ handle_terminal_command()
→ Builds the terminal command from the user's arguments.
→ Calls run_terminal_command(terminal_command).

subprocess
→ Executes the predefined terminal command.

ROLE IN PROJECT:

terminal.py is Ruby's restricted terminal-execution layer.

The flow is:

USER COMMAND
    ↓
core/router.py
    ↓
handle_terminal_command()
    ↓
run_terminal_command()
    ↓
Check SAFE_TERMINAL_COMMANDS
    ├── NOT FOUND
    │     ↓
    │   Return failure
    │
    └── FOUND
          ↓
       subprocess.run()
          ↓
       Capture stdout
          ↓
       Return success + output
10
***

11. FILE: files.py
PATH: modules/automation/files.py

WORKFLOW:

ROLE:
Provides file-system operations for creating folders, listing directory contents, deleting folders, reading files, writing files, and creating files.

FUNCTIONS:

create_folder(folder_name)
→ Creates a folder using Path(folder_name).mkdir(exist_ok=True).
→ If successful, returns success=True with a creation message.
→ If an exception occurs, returns success=False with the exception message.

list_files()
→ Creates a Path object representing the current directory ".".
→ Iterates through the directory using iterdir().
→ Collects each item's name.
→ Returns success=True with the list of names.
→ If an exception occurs, returns success=False with the exception message.

delete_folder(folder_name)
→ Creates a Path object for the supplied folder.
→ Checks whether the path exists and is a directory.
→ If valid, removes the directory using path.rmdir().
→ Returns success=True with a deletion message.
→ If the folder does not exist or is not a directory, returns success=False with "Folder does not exist."
→ If an exception occurs, returns success=False with the exception message.

read_file(file_path)
→ Opens the specified file in read mode.
→ Reads the complete file contents.
→ Returns success=True with the file content.
→ If an exception occurs, returns success=False with the exception message.

write_file(file_path, content)
→ Opens the specified file in write mode.
→ Writes the supplied content.
→ Returns success=True with a written message.
→ If an exception occurs, returns success=False with the exception message.

create_file(file_path)
→ Opens the specified file in append mode.
→ Does not write any content.
→ The operation creates the file if it does not already exist.
→ Returns success=True with a creation message.
→ If an exception occurs, returns success=False with the exception message.

CONNECTIONS:

core/handlers.py
→ Imports create_folder() and delete_folder().
→ handle_create_folder() calls create_folder().
→ handle_delete_folder() calls delete_folder().

core/router.py
→ Imports list_files(), create_file(), and open_file() according to the current router source.
→ list_files() is used by the fixed "list files" command.
→ create_file() and open_file() are imported by router.py.

Other file-operation modules
→ This file also contains read_file(), write_file(), and create_file(), which provide additional file-system operations.

ROLE IN PROJECT:

files.py is Ruby's basic file-system operation layer.

The available operations are:

Folder operations
    ├── create_folder()
    └── delete_folder()

Directory operation
    └── list_files()

File operations
    ├── create_file()
    ├── read_file()
    └── write_file()

The current source does not show any internal connection between these functions; each function independently performs its file-system operation and returns a result dictionary.

11
***

12. FILE: browser.py
PATH: modules/automation/browser.py

WORKFLOW:

ROLE:
Provides browser-related actions by constructing website URLs and passing them to open_url().

FUNCTIONS:

open_google()
→ Calls open_url() with the Google homepage URL.
→ Returns the result from open_url().

open_chatgpt()
→ Calls open_url() with the ChatGPT URL.
→ Returns the result from open_url().

open_youtube()
→ Uses YOUTUBE_URL from configs.settings.
→ Passes the URL to open_url().
→ Returns the result from open_url().

open_github()
→ Uses GITHUB_URL from configs.settings.
→ Passes the URL to open_url().
→ Returns the result from open_url().

google_search(query)
→ Constructs a Google search URL using the supplied query.
→ Passes the generated URL to open_url().
→ Returns the result from open_url().

CONNECTIONS:

core/handlers.py
→ Imports google_search().
→ handle_google_search() constructs the search query and calls google_search().

core/router.py
→ Imports open_youtube() and open_github().
→ These functions are used by the fixed command mappings.

modules/skills/open_url.py
→ Provides open_url().
→ All browser functions in this file ultimately pass their URL to open_url().

configs/settings.py
→ Provides YOUTUBE_URL.
→ Provides GITHUB_URL.

ROLE IN PROJECT:

browser.py is Ruby's website-navigation layer.

The flow is:

USER COMMAND
    ↓
core/router.py / core/handlers.py
    ↓
Browser function
    ↓
Construct or retrieve URL
    ↓
open_url()
    ↓
Website opened

12
***

13. FILE: open_url.py
PATH: modules/skills/open_url.py

WORKFLOW:

ROLE:
Provides the low-level operation for opening a URL using Python's web browser interface.

FUNCTIONS:

open_url(url)
→ Attempts to open the supplied URL using webbrowser.open().
→ If successful, returns:
  success = True
  url = the supplied URL

→ If an exception occurs:
  success = False
  error = the exception message

CONNECTIONS:

modules/automation/browser.py
→ Imports open_url().
→ open_google(), open_chatgpt(), open_youtube(), open_github(), and google_search() all call open_url().

ROLE IN PROJECT:

open_url.py is the low-level URL-opening layer used by Ruby's browser automation functions.

The flow is:

USER COMMAND
    ↓
core/router.py / core/handlers.py
    ↓
modules/automation/browser.py
    ↓
open_url()
    ↓
webbrowser.open()
    ↓
URL opened
    ↓
Result dictionary returned

13
***

14. FILE: settings.py
PATH: configs/settings.py

WORKFLOW:

ROLE:
Stores configuration constants used by Ruby for browser URLs, logging, and application commands.

CONFIGURATION VALUES:

YOUTUBE_URL
→ Stores the YouTube URL.

GITHUB_URL
→ Stores the GitHub URL.

LOG_FILE
→ Stores the path used for the assistant log file.

FIREFOX_COMMAND
→ Stores the command used to launch Firefox.

SUBLIME_COMMAND
→ Stores the command used to launch Sublime Text.

CONNECTIONS:

modules/automation/browser.py
→ Imports YOUTUBE_URL.
→ Imports GITHUB_URL.

Other modules
→ May import the configuration constants when they need the corresponding URLs, log path, or application commands.

ROLE IN PROJECT:

settings.py acts as a central configuration file for fixed Ruby settings.

The current source defines four configuration areas:

Browser URLs
    ├── YOUTUBE_URL
    └── GITHUB_URL

Logging
    └── LOG_FILE

Applications
    ├── FIREFOX_COMMAND
    └── SUBLIME_COMMAND

14
***

15. FILE: file_actions.py
PATH: modules/actions/file_actions.py

WORKFLOW:

ROLE:
Provides basic file and folder operations, including creating files, creating folders, opening files, and reading files.

FUNCTIONS:

create_file(filename)
→ Opens the specified filename in append mode.
→ Immediately closes the file.
→ Creates the file if it does not already exist.

create_folder(foldername)
→ Creates the specified directory using os.makedirs().
→ Uses exist_ok=True, so an existing directory does not cause an error.

open_file(filename)
→ Launches the specified file using xdg-open through subprocess.Popen().
→ The file is passed as the argument to xdg-open.

read_file(filename)
→ Attempts to open the specified file in read mode with UTF-8 encoding.
→ Reads and returns the complete file contents.
→ If an exception occurs, returns the exception as a string.

CONNECTIONS:

core/router.py
→ Imports create_file() and open_file() from this module.
→ These functions are used in the parsed command registry.

subprocess
→ Used by open_file() to launch xdg-open.

os
→ Used by create_folder() to create directories.

ROLE IN PROJECT:

file_actions.py provides direct file-system actions for Ruby.

The flow is:

FILE COMMAND
    ↓
core/router.py
    ↓
file_actions.py
    ↓
    ├── create_file()
    ├── create_folder()
    ├── open_file()
    └── read_file()

15
***

16. FILE: file_handlers.py
PATH: core/file_handlers.py

WORKFLOW:

ROLE:
Provides command handlers for creating, opening, and reading files.

FUNCTIONS:

handle_create_file(command, args)
→ Checks whether a filename argument was provided.
→ If no argument exists, returns "Filename required".
→ Calls create_file() using the first argument as the filename.
→ Returns a confirmation message containing the filename.

handle_open_file(command, args)
→ Checks whether a filename argument was provided.
→ If no argument exists, returns "Filename required".
→ Calls open_file() using the first argument as the filename.
→ Returns a confirmation message containing the filename.

handle_read_file(command, args)
→ Checks whether a filename argument was provided.
→ If no argument exists, returns "Filename required".
→ Calls read_file() using the first argument as the filename.
→ Returns the result from read_file() directly.

CONNECTIONS:

core/router.py
→ Imports handle_create_file(), handle_open_file(), and handle_read_file().
→ Registers them under:
  create file
  open file
  read file

modules/actions/file_actions.py
→ Provides the underlying file operations:
  create_file()
  open_file()
  read_file()

ROLE IN PROJECT:

file_handlers.py sits between Ruby's command-routing layer and the lower-level file-action layer.

The flow is:

USER COMMAND
    ↓
core/router.py
    ↓
file_handlers.py
    ↓
    ├── handle_create_file()
    │       ↓
    │   create_file()
    │
    ├── handle_open_file()
    │       ↓
    │   open_file()
    │
    └── handle_read_file()
            ↓
        read_file()
16
***

17. FILE: code_handlers.py
PATH: core/code_handlers.py

WORKFLOW:

ROLE:
Provides the command handler for executing a Python file.

FUNCTIONS:

handle_run_python(command, args)
→ Checks whether a filename argument was provided.
→ If no argument exists, returns "Filename required".
→ Passes the first argument to run_python_file().
→ Returns the result from run_python_file().

CONNECTIONS:

core/router.py
→ Imports handle_run_python().
→ Registers it under the "run python" parsed command.

modules/actions/code_actions.py
→ Provides run_python_file().
→ Receives the filename selected by handle_run_python().

ROLE IN PROJECT:

code_handlers.py sits between Ruby's command-routing layer and the Python execution action.

The flow is:

USER COMMAND
    ↓
core/router.py
    ↓
handle_run_python()
    ↓
run_python_file()
    ↓
Python file execution
17
***

18. FILE: code_actions.py
PATH: modules/actions/code_actions.py

WORKFLOW:

ROLE:
Executes a Python file as a subprocess and returns its standard output and error output.

FUNCTIONS:

run_python_file(filename)
→ Executes the supplied filename using:
  python3 <filename>

→ Captures standard output using capture_output=True.

→ Captures standard error using the same subprocess result.

→ Uses text=True so the captured output is returned as text.

→ Returns:
  result.stdout + result.stderr

CONNECTIONS:

core/code_handlers.py
→ handle_run_python()
→ Calls run_python_file() with the filename supplied by the command.

subprocess
→ Starts the Python process and captures its output.

ROLE IN PROJECT:

code_actions.py is Ruby's low-level Python-file execution layer.

The flow is:

USER COMMAND
    ↓
core/router.py
    ↓
handle_run_python()
    ↓
run_python_file()
    ↓
subprocess.run()
    ↓
python3 <filename>
    ↓
stdout + stderr
    ↓
Returned to caller
18
***

19. FILE: apps.py
PATH: modules/automation/apps.py

WORKFLOW:

ROLE:
Provides application-launching functions for Firefox and Sublime Text, including Firefox window detection and activation.

FUNCTIONS:

open_firefox()
→ Prints that Ruby is checking for an existing Firefox window.
→ Runs wmctrl -l -x using subprocess.run().
→ Captures the list of currently detected windows.
→ Splits the output into individual lines.
→ Filters the lines for Firefox-related window entries.

→ If a Firefox window is found:
   → Prints that an existing Firefox window was found.
   → Takes the first detected Firefox window.
   → Extracts its window ID.
   → Uses wmctrl -ia to activate that window.
   → Waits for 1 second.
   → Returns True.

→ If window detection raises an exception:
   → Prints the detection error.
   → Continues to the Firefox launch path.

→ If no Firefox window is found:
   → Prints that Firefox is being started.
   → Launches Firefox using subprocess.Popen().
   → Suppresses stdout and stderr.
   → Waits for 4 seconds.
   → Returns True.

open_sublime()
→ Launches Sublime Text using:
  subl
→ Suppresses stdout and stderr.
→ Waits for 2 seconds.
→ Attempts to activate a window named "Sublime" using wmctrl -a.
→ Suppresses wmctrl output.
→ If the window activation operation raises an exception, it is ignored.

CONNECTIONS:

core/router.py
→ Imports open_firefox() and open_sublime().
→ Registers them as fixed commands:
  open firefox
  open sublime

subprocess
→ Used to query windows, activate windows, and launch applications.

wmctrl
→ Used by open_firefox() to list and activate windows.
→ Used by open_sublime() to activate the Sublime window.

ROLE IN PROJECT:

apps.py is Ruby's application-launch and window-activation layer for Firefox and Sublime Text.

Firefox flow:

USER COMMAND
    ↓
core/router.py
    ↓
open_firefox()
    ↓
wmctrl -l -x
    ↓
Check Firefox windows
    ├── FOUND
    │     ↓
    │   Extract window ID
    │     ↓
    │   wmctrl -ia
    │     ↓
    │   Activate existing Firefox
    │
    └── NOT FOUND
          ↓
       subprocess.Popen(["firefox"])
          ↓
       Wait 4 seconds

Sublime flow:

USER COMMAND
    ↓
core/router.py
    ↓
open_sublime()
    ↓
subprocess.Popen(["subl"])
    ↓
Wait 2 seconds
    ↓
wmctrl -a "Sublime"
    ↓
Attempt window activation

19
***

20. FILE: conversation_manager.py
PATH: core/conversation_manager.py

WORKFLOW:

ROLE:
Manages pending clarification conversations and resolves follow-up answers into structured results for the command router.

CLASSES:

PendingClarification
→ Stores the state of a pending clarification.
→ Stores:
  original_command
  question
  resolution
  context
  clarification_type

ConversationManager
→ Maintains the currently pending clarification.
→ Provides methods to create, inspect, clear, and resolve clarification states.

FUNCTIONS:

PendingClarification.__init__(...)
→ Stores the original command and clarification question.
→ Stores an optional resolution.
→ Stores the supplied context, defaulting to an empty dictionary.
→ Stores the clarification type, defaulting to "confirmation".

ConversationManager.__init__()
→ Initializes pending to None.

has_pending()
→ Checks whether a clarification is currently pending.
→ Returns True if pending exists.
→ Otherwise returns False.

set_clarification(...)
→ Creates a PendingClarification object.
→ Stores it in self.pending.

clear()
→ Removes the current pending clarification.
→ Sets self.pending to None.

get_pending()
→ Returns the current PendingClarification object.

resolve(answer)
→ Checks whether a clarification exists.
→ If none exists, returns None.
→ Retrieves the pending clarification.
→ Strips and lowercases the supplied answer.

→ If clarification_type is "confirmation":
   → Checks for affirmative answers:
     yes
     y
     yeah
     yep
     correct
     sure
     do it

   → For an affirmative answer:
      → Uses resolution if available.
      → Otherwise uses the original command.
      → Clears the pending clarification.
      → Returns type="continue" with the command and context.

   → Checks for negative answers:
     no
     n
     nope
     cancel
     stop

   → For a negative answer:
      → Clears the pending clarification.
      → Returns type="cancel".

   → For any other answer:
      → Keeps the clarification pending.
      → Returns type="invalid_answer" with the answer and question.

→ If clarification_type is "answer":
   → Copies the pending context.
   → Adds the follow-up answer to context.
   → Returns type="answer" with:
      answer
      original command
      updated context

→ If clarification_type is "choice":
   → Copies the pending context.
   → Adds the follow-up answer to context.
   → Returns type="answer" with:
      answer
      original command
      updated context

→ For any other clarification type:
   → Returns type="answer".
   → Uses resolution if available, otherwise the original command.
   → Includes the supplied answer and pending context.

CONNECTIONS:

core/router.py
→ Creates ConversationManager().
→ Checks whether a pending clarification exists.
→ Calls resolve(command) when a follow-up command is received.
→ Uses the returned resolution type to decide how command processing continues.

Other components
→ Can use set_clarification() to create a pending clarification.
→ Can use clear() to remove it.
→ Can use get_pending() to inspect the current clarification.

ROLE IN PROJECT:

conversation_manager.py provides the state and resolution logic for clarification-based conversations.

The flow is:

COMMAND
    ↓
core/router.py
    ↓
Check pending clarification
    ↓
ConversationManager.resolve()
    ↓
    ├── continue
    │     ↓
    │   Resolved command
    │
    ├── cancel
    │     ↓
    │   Clear pending state
    │
    ├── invalid_answer
    │     ↓
    │   Clarification remains pending
    │
    └── answer
          ↓
       Follow-up answer + context

20
***

21. FILE: adaptive_planner.py
PATH: modules/agents/adaptive_planner.py

WORKFLOW:

AdaptivePlanner
        ↓
__init__()
        ↓
Creates LLMPlanner
        ↓
recover(goal, context)
        ↓
Retrieve stored strategy rankings
        ↓
Retrieve best learned strategy for goal
        ↓
If learned strategy exists
        → Convert supported strategy steps into Task objects
        → Return Plan
        ↓
Otherwise
        ↓
Build runtime context using ContextAgent
        ↓
Extract:
    ├── active_app
    └── current_website
        ↓
Check goal-specific planning rules
        ↓
    ├── "inspect project"
    │       → file:list
    │       → terminal:pwd
    │
    ├── "show files"
    │       → file:list
    │
    ├── "current directory"
    │       → terminal:pwd
    │
    ├── "voice"
    │       → open Firefox if necessary
    │       → Google search for voice assistant troubleshooting
    │
    ├── "run memory test"
    │       → Python run test_memory.py
    │
    └── "analyze project"
            → project:analyze
        ↓
If none of the explicit rules match
        ↓
Check whether Firefox is active on Google
        ↓
Build planner_context
    ├── active_app
    ├── current_website
    └── supplied context, if present
        ↓
Call LLMPlanner.plan(goal, planner_context)
        ↓
Check returned result
        ↓
    ├── status == "conversation"
    │       → return result directly
    │
    ├── status == "clarification"
    │       → return result directly
    │
    └── otherwise
            ↓
        PlannerValidator.validate(plan)
            ↓
        ├── invalid
        │     → print validation failure details
        │     → return empty Plan
        │
        └── valid
              → print timing information
              → print final tasks
              → return Plan


FUNCTIONS:

AdaptivePlanner.__init__()
→ Creates an LLMPlanner instance and stores it as self.llm.

AdaptivePlanner.recover(goal, context=None)
→ Main adaptive planning function.
→ Starts timing measurements for the complete planning process.
→ Retrieves and prints strategy rankings using get_best_strategies().
→ Retrieves the best learned strategy for the supplied goal using get_best_strategy().
→ If a learned strategy exists, converts supported strategy steps into Task objects:
    → "open firefox" → Task(intent="open_app", target="firefox")
    → "search troubleshooting" → Task(intent="google_search", query="voice assistant troubleshooting")
→ Returns a Plan immediately when a learned strategy is successfully used.
→ Builds runtime context through ContextAgent().build_context().
→ Extracts the current application and current website from the runtime situation state.
→ Checks several goal-specific planning rules and returns predefined Plans when matched.
→ For voice-related goals, opens Firefox when it is not already active and then creates a Google-search task.
→ Checks for reusable Firefox/Google context and prints a reuse message when detected.
→ Falls back to LLMPlanner when no earlier planning rule returns a Plan.
→ Combines runtime browser context with the optional supplied context.
→ Calls self.llm.plan(goal, planner_context).
→ Returns conversation or clarification results directly when the LLM planner reports those statuses.
→ Validates the generated plan using PlannerValidator.
→ If validation fails, prints the validation details and returns an empty Plan for the goal.
→ If validation succeeds, prints planner timing and final tasks, then returns the generated Plan.


CONNECTIONS:

AdaptivePlanner
→ imported by core/router.py

AdaptivePlanner
→ creates LLMPlanner from modules/agents/llm_planner.py

AdaptivePlanner
→ retrieves strategy rankings from modules/memory/strategy_memory.py

AdaptivePlanner
→ retrieves the best learned strategy from core/experience_memory.py

AdaptivePlanner
→ creates Task objects from core/schemas/task_schema.py

AdaptivePlanner
→ creates Plan objects from core/schemas/plan_schema.py

AdaptivePlanner
→ obtains runtime context through modules/agents/context_agent.py

AdaptivePlanner
→ validates LLM-generated plans through modules/agents/planner_validator.py

AdaptivePlanner
→ returns Plan/task information back to the caller in core/router.py

GOAL-SPECIFIC TASK CONNECTIONS:

"inspect project"
→ file:list
→ terminal:pwd

"show files"
→ file:list

"current directory"
→ terminal:pwd

"voice..."
→ open_app:firefox, when Firefox is not active
→ google_search: voice assistant troubleshooting

"run memory test"
→ python:run
→ test_memory.py

"analyze project"
→ project:analyze

BACKGROUND SYSTEMS:

Strategy-based planning
→ Uses previously stored strategies before falling back to context-based or LLM planning.

Context-aware planning
→ Uses ContextAgent to determine the current active application and website.

LLM planning
→ LLMPlanner is used only after the learned-strategy and explicit goal-specific planning paths do not return a Plan.

Plan validation
→ PlannerValidator validates the LLM-generated plan before it is returned.

Timing/diagnostics
→ time.time() is used to measure total adaptive-planner execution and LLM planner execution.

ROLE IN PROJECT:

AdaptivePlanner is Ruby's adaptive planning layer.

It combines:
    ├── learned strategies
    ├── runtime context
    ├── predefined goal-specific planning rules
    ├── LLM-based planning
    └── plan validation

Its output is a Plan containing Task objects, or a conversation/clarification result when the LLM planner explicitly returns one.

21
***

22. FILE: intent_executor.py
PATH: core/intent_executor.py

WORKFLOW:

execute_intent(task)
        ↓
Record execution start time
        ↓
Determine task format
        ↓
    ├── task is dict
    │     → extract intent, target, query
    │
    └── task is object
          → read task.intent
          → read task.target
          → read task.query
        ↓
CAPABILITY CHECK
        ↓
has_capability(intent, target)
        ↓
    ├── capability unavailable
    │     → create failure result
    │     → record execution failure
    │     → record unsuccessful strategy
    │     → return result
    │
    └── capability available
          ↓
      Execute based on intent
          ↓
          ├── open_app
          │     ├── firefox → open_firefox()
          │     │              → update active_app
          │     └── sublime → open_sublime()
          │                    → update active_app
          │
          ├── open_website
          │     ├── github → open_github()
          │     │             → update current_website
          │     └── youtube → open_youtube()
          │                   → update current_website
          │
          ├── python
          │     → run_python_file(query)
          │     → update last_python_file
          │
          ├── terminal
          │     → run_terminal_command(target)
          │     → update last_terminal_command
          │
          ├── file
          │     ├── list → list_files()
          │     ├── create_folder → create_folder(query)
          │     ├── create_file → create_file(query)
          │     ├── delete_folder → delete_folder(query)
          │     ├── read → read_file(query)
          │     └── write → split query into file path + content
          │                  → write_file(file_path, content)
          │
          ├── project
          │     └── analyze → ProjectUnderstandingAgent().analyze()
          │                     → update last_project_action
          │
          ├── google_search
          │     → get_capability(intent, target)
          │     → create Mission(goal=query)
          │     → pipeline.run(capability, task, mission)
          │     → update last_search
          │
          ├── browser
          │     → get_capability(intent, target)
          │     → create Mission(goal=query)
          │     → pipeline.run(capability, task, mission)
          │
          ├── mouse
          │     ├── move → move_mouse(x, y)
          │     ├── click → left_click()
          │     ├── double_click → double_click()
          │     └── right_click → right_click()
          │
          ├── keyboard
          │     ├── type → type_text(query)
          │     ├── enter → press_key("enter")
          │     └── hotkey → split query into keys
          │                  → hotkey(*keys)
          │
          ├── window
          │     ├── focus → focus_window(query)
          │     ├── close → close_window(query)
          │     ├── minimize → minimize_window(query)
          │     ├── maximize → maximize_window(query)
          │     ├── list → list_windows()
          │     └── active → get_active_window()
          │
          ├── screen
          │     → get_capability(intent, target)
          │     → create Mission(goal=query)
          │     → pipeline.run(capability, task, mission)
          │
          └── unknown intent
                → create failure result
                → record execution failure
                → record unsuccessful strategy
                → return result

After intent-specific execution:
        ↓
Check result["success"]
        ↓
    ├── False
    │     → record execution
    │     → record unsuccessful strategy
    │     → return result
    │
    └── True
          ↓
      Record execution duration
          ↓
      Convert dataclass task to dictionary when necessary
          ↓
      Update world state:
          ├── last_task
          └── last_result
          ↓
      Record successful execution
          ↓
      Record successful strategy
          ↓
      Return result


FUNCTIONS:

execute_intent(task)
→ Executes a task according to its intent and target.
→ Accepts either a dictionary task or an object containing intent, target, and query.
→ Checks whether the requested capability exists before executing the task.
→ Dispatches execution to application, website, Python, terminal, file, project, search, browser, mouse, keyboard, window, or screen handlers.
→ Records failed executions and unsuccessful strategies.
→ Handles exceptions with traceback output and failure recording.
→ Records execution duration through telemetry.
→ Stores the last task and result in world state after successful execution.
→ Records successful execution and strategy information.
→ Returns the final result dictionary.


CONNECTIONS:

AdaptivePlanner-generated Task
→ execute_intent(task)

execute_intent()
→ core/capability_registry_v2.py
→ checks whether the requested capability exists.

execute_intent()
→ modules/automation/apps.py
→ opens Firefox or Sublime.

execute_intent()
→ modules/automation/browser.py
→ opens GitHub or YouTube.

execute_intent()
→ modules/automation/python_runner.py
→ executes Python files.

execute_intent()
→ modules/automation/terminal.py
→ executes supported terminal commands.

execute_intent()
→ modules/automation/files.py
→ performs file operations.

execute_intent()
→ modules/agents/project_understanding_agent.py
→ performs project analysis.

execute_intent()
→ core/pipeline_executor.py
→ executes registered Runtime V2 capabilities for Google Search, Browser, and Screen intents.

execute_intent()
→ modules/automation/mouse_controller.py
→ performs mouse movement and clicking.

execute_intent()
→ modules/automation/keyboard_controller.py
→ performs typing, key presses, and hotkeys.

execute_intent()
→ modules/automation/window_controller.py
→ controls and queries application windows.

execute_intent()
→ core/world_state.py
→ stores execution-related state.

execute_intent()
→ modules/memory/execution_history.py
→ records execution results.

execute_intent()
→ modules/memory/strategy_memory.py
→ records whether an intent execution succeeded or failed.

execute_intent()
→ core/telemetry.py
→ records execution duration.


BACKGROUND SYSTEMS:

Capability validation
→ Every task first passes through has_capability(intent, target).

Execution history
→ Both successful and unsuccessful executions are recorded.

Strategy learning
→ record_strategy(intent, True/False) records whether an intent execution succeeded.

World state
→ Execution updates information such as:
    ├── active_app
    ├── current_website
    ├── last_python_file
    ├── last_terminal_command
    ├── last_file_operation
    ├── last_project_action
    ├── last_search
    ├── last_task
    └── last_result

Runtime V2 pipeline
→ Google Search, Browser, and Screen intents use the capability registry and PipelineExecutor rather than directly calling the underlying action.

Error handling
→ Unsupported targets return failure results.
→ Exceptions are caught and converted into failure results.
→ Failed results are recorded before returning.


ROLE IN PROJECT:

intent_executor.py is Ruby's task execution dispatch layer.

It receives a Task produced by the planning/execution pipeline and translates the task's intent and target into an actual system operation.

Its position is:

Plan / Task
    ↓
execute_intent()
    ↓
Capability validation
    ↓
Intent-specific executor
    ↓
Actual system action
    ↓
Result
    ↓
Execution history + strategy memory + world state + telemetry

22
***

23. FILE: response_agent.py
PATH: modules/agents/response_agent.py

WORKFLOW:

ResponseAgent
        ↓
respond(result)
        ↓
Check whether result exists
        ↓
    ├── result is empty / None
    │       → return "I could not complete the task."
    │
    └── result exists
            ↓
        Check result["success"]
            ↓
        ├── success == True
        │       ↓
        │   Check for "output"
        │       ↓
        │   ├── "output" exists
        │   │     → return result["output"]
        │   │
        │   └── no "output"
        │         ↓
        │     Check for "query"
        │         ↓
        │         ├── "query" exists
        │         │     → return
        │         │       "Search completed for <query>"
        │         │
        │         └── no "query"
        │               → return
        │                 "Task completed successfully."
        │
        └── success == False
                → return result["error"]
                  if available
                → otherwise return
                  "Task failed."


FUNCTIONS:

ResponseAgent.respond(result)
→ Converts an execution result into a user-facing response string.
→ Returns a failure message when no result is provided.
→ For successful results, prioritizes the "output" field.
→ If no output exists but a "query" exists, generates a search-completion message.
→ Otherwise returns a generic task-completion message.
→ For failed results, returns the "error" field when available.
→ Uses "Task failed." as the final fallback for failed results.


CONNECTIONS:

Execution result
→ ResponseAgent.respond(result)
→ User-facing response string

Successful result with "output"
→ returns output directly.

Successful result with "query"
→ generates search completion response.

Failed result with "error"
→ returns error directly.


ROLE IN PROJECT:

response_agent.py is Ruby's result-to-response conversion layer.

It takes the structured result produced by task execution and converts it into a simple textual response that can be presented to the user.
23
***

24. FILE: chat_agent.py
PATH: modules/agents/chat_agent.py

WORKFLOW:

ChatAgent
        ↓
__init__()
        ↓
Creates MemoryManager
        ↓
reply(text)
        ↓
Record start time
        ↓
Normalize input:
    text.lower().strip()
        ↓
Check for user-memory commands
        ↓
    ├── "show memory" / "show user memory"
    │       → get all user memory facts
    │       → if empty: return "Memory is empty."
    │       → otherwise return facts
    │
    ├── "remember <fact>"
    │       → extract fact
    │       → add fact to user memory
    │       → return confirmation
    │
    ├── "forget <fact>"
    │       → extract fact
    │       → remove fact from user memory
    │       → return confirmation
    │
    ├── "show memory" / "show user memory"
    │       → get all user facts
    │       → return formatted facts
    │
    ├── "clear user memory"
    │       → clear user memory
    │       → return confirmation
    │
    └── "forget everything"
            → clear user memory
            → return confirmation
        ↓
If no memory command matched
        ↓
Add user message to chat memory
        ↓
Get combined memory context
        ↓
Extract:
    ├── history
    ├── summary
    └── user_facts
        ↓
Print memory/context information
        ↓
Build LLM prompt containing:
    ├── User Memory
    ├── Conversation Summary
    ├── Recent Conversation
    └── Latest User Message
        ↓
ask_chat(prompt)
        ↓
Receive assistant response
        ↓
Add assistant response to chat memory
        ↓
Print chat execution time
        ↓
Return response


FUNCTIONS:

ChatAgent.__init__()
→ Creates a MemoryManager and stores it as self.memory.

ChatAgent.reply(text)
→ Processes a user message and produces a response.
→ Handles direct user-memory commands before sending anything to the chat LLM.
→ Adds normal user messages to chat memory.
→ Retrieves history, summary, and user facts through MemoryManager.
→ Builds a prompt containing the available memory and latest user message.
→ Sends the prompt to ask_chat().
→ Stores the generated assistant response in chat memory.
→ Measures and prints chat processing time.
→ Returns the response string.


CONNECTIONS:

User text
→ ChatAgent.reply(text)

ChatAgent
→ modules/memory/memory_manager.py
→ accesses user memory and chat memory.

User memory commands
→ self.memory.user
→ add_fact / remove_fact / get_all / clear

Normal conversation
→ self.memory.chat.add_user(text)
→ self.memory.get_context()

Memory context
→ user_facts
→ summary
→ history

Prompt
→ modules/llm/chat_client.py
→ ask_chat()

LLM response
→ self.memory.chat.add_assistant(response)
→ returned to caller.


BACKGROUND SYSTEMS:

User memory
→ Stores explicit facts through MemoryManager.user.

Chat memory
→ Stores user and assistant conversation messages.

Context construction
→ MemoryManager.get_context() supplies:
    ├── history
    ├── summary
    └── user_facts

LLM interaction
→ ask_chat() receives a prompt containing the memory/context information and latest user message.

Timing
→ time.time() measures the duration of the chat response process.


ROLE IN PROJECT:

chat_agent.py is Ruby's conversational response layer.

It handles two paths:

User Memory Commands
→ Directly manipulate user memory
→ Return a local response

Normal Conversation
→ Store message
→ Retrieve memory context
→ Build contextual prompt
→ Send to chat LLM
→ Store assistant response
→ Return response

24
***

25. FILE: tts.py
PATH: modules/voice/tts.py

WORKFLOW:

Module initialization
        ↓
Load Piper voice model
        ↓
PiperVoice.load(
    "voices/en_US-amy-medium.onnx"
)
        ↓
speak(text)
        ↓
Record TTS start time
        ↓
Set:
    state.assistant_speaking = True
        ↓
Print TTS start
        ↓
Create /tmp/assistant.wav
        ↓
voice.synthesize_wav(
    text,
    wav_file
)
        ↓
Measure and print audio generation time
        ↓
Run:
    aplay /tmp/assistant.wav
        ↓
Wait for audio playback to finish
        ↓
Measure and print playback time
        ↓
Print total TTS execution time
        ↓
finally:
    state.assistant_speaking = False
    state.just_finished_speaking = True
    print TTS end


FUNCTIONS:

speak(text)
→ Converts the supplied text into speech using the loaded Piper voice.
→ Sets assistant_speaking to True while speech generation/playback is active.
→ Generates a WAV file at /tmp/assistant.wav.
→ Uses aplay to play the generated WAV file.
→ Measures generation, playback, and total TTS execution time.
→ The finally block always resets assistant_speaking to False and sets just_finished_speaking to True.


CONNECTIONS:

Text response
→ speak(text)

speak()
→ PiperVoice
→ generates WAV audio

Generated audio
→ /tmp/assistant.wav
→ aplay
→ system audio output

speak()
→ modules.voice.state
→ updates:
    ├── assistant_speaking
    └── just_finished_speaking


BACKGROUND SYSTEMS:

Voice model
→ Loaded once when tts.py is imported.

Audio generation
→ Piper synthesizes the supplied text into WAV format.

Audio playback
→ subprocess.run() invokes the Linux `aplay` command.

Speech state
→ assistant_speaking indicates that Ruby is currently speaking.
→ just_finished_speaking is set when speak() exits its try/finally section.

Timing
→ time.time() measures:
    ├── audio generation
    ├── playback
    └── total TTS execution.


ROLE IN PROJECT:

tts.py is Ruby's text-to-speech output layer.

It receives generated text and turns it into audible speech:

Text
    ↓
Piper TTS
    ↓
WAV file
    ↓
aplay
    ↓
Audio output

It also exposes speech-state information through modules.voice.state.
25
***

26. FILE: desktop_actions.py
PATH: modules/actions/desktop_actions.py

WORKFLOW:

Module loaded
        ↓
Import subprocess
        ↓
Desktop action functions become available
        ↓
Function called
        ↓
subprocess.Popen(...)
        ↓
Requested desktop application/process starts


FUNCTIONS:

open_firefox()
→ Starts Firefox using subprocess.Popen(["firefox"]).

open_terminal()
→ Starts GNOME Terminal using subprocess.Popen(["gnome-terminal"]).

open_github()
→ Starts Firefox and passes https://github.com as its argument.

open_chatgpt()
→ Starts Firefox and passes https://chatgpt.com as its argument.


CONNECTIONS:

open_firefox()
→ Firefox application

open_terminal()
→ GNOME Terminal

open_github()
→ Firefox
→ https://github.com

open_chatgpt()
→ Firefox
→ https://chatgpt.com


BACKGROUND SYSTEMS:

Process launching
→ Uses Python's subprocess.Popen().
→ The functions start the requested process directly.


ROLE IN PROJECT:

desktop_actions.py provides simple desktop application-launching actions for Ruby.

It provides functions for:

    ├── Firefox
    ├── GNOME Terminal
    ├── GitHub through Firefox
    └── ChatGPT through Firefox

26
***

27. FILE: action_executor.py
PATH: core/action_executor.py

WORKFLOW:

ActionExecutor
        ↓
execute(actions)
        ↓
Create empty results list
        ↓
Iterate through actions
        ↓
Each action is unpacked as:
    ├── action
    └── data
        ↓
Check action type
        ↓
    ├── "create_project"
    │       → create_python_project(data)
    │       → append "Created <data>" to results
    │
    └── "open_github"
            → open_github()
            → append "GitHub opened" to results
        ↓
After all actions are processed
        ↓
Return results


FUNCTIONS:

ActionExecutor.execute(actions)
→ Receives a collection of action/data pairs.
→ Iterates through each pair.
→ Executes the supported action.
→ For "create_project", calls create_python_project(data).
→ For "open_github", calls open_github().
→ Adds a textual result for each supported action.
→ Returns the accumulated results list.


CONNECTIONS:

"create_project"
→ modules/actions/project_actions.py
→ create_python_project(data)

"open_github"
→ modules/actions/desktop_actions.py
→ open_github()

Action execution
→ results list
→ caller receives execution messages.


BACKGROUND SYSTEMS:

Action dispatch
→ Uses the action string to determine which operation should be executed.

Supported actions in this file:
    ├── create_project
    └── open_github


ROLE IN PROJECT:

action_executor.py is Ruby's simple action-dispatch layer for action/data pairs.

It receives actions in the form:

    action + data
        ↓
    ActionExecutor.execute()
        ↓
    Matching action handler
        ↓
    Result message

The current file directly supports project creation and GitHub opening.
27
***

28. FILE: project_actions.py
PATH: modules/actions/project_actions.py

WORKFLOW:

Module loaded
        ↓
Import os
        ↓
create_python_project(name)
        ↓
Create project directory
        ↓
os.makedirs(name, exist_ok=True)
        ↓
Create project files:
    ├── main.py
    ├── README.md
    └── requirements.txt
        ↓
Return:
"Created project <name>"


FUNCTIONS:

create_python_project(name)
→ Creates a directory using the supplied project name.
→ Creates an empty main.py file inside the project directory.
→ Creates an empty README.md file inside the project directory.
→ Creates an empty requirements.txt file inside the project directory.
→ Returns a confirmation string containing the project name.


CONNECTIONS:

ActionExecutor
→ create_python_project(data)

create_python_project(name)
→ os.makedirs()
→ creates project directory

create_python_project(name)
→ main.py
→ README.md
→ requirements.txt

create_python_project(name)
→ returns project creation confirmation


BACKGROUND SYSTEMS:

Directory creation
→ Uses os.makedirs() with exist_ok=True.
→ Existing project directories do not cause an error at this step.

File creation
→ Uses open(..., "w").close() to create empty files.


ROLE IN PROJECT:

project_actions.py provides the project-creation action used by Ruby's ActionExecutor.

ActionExecutor
    ↓
"create_project"
    ↓
create_python_project(name)
    ↓
Project directory
    ├── main.py
    ├── README.md
    └── requirements.txt

28
***

29. FILE: ollama_client.py
PATH: modules/llm/ollama_client.py

WORKFLOW:

Module loaded
        ↓
Define Ollama API endpoint
        ↓
Define SYSTEM_PROMPT
        ↓
SYSTEM_PROMPT specifies:
    ├── Ruby's planning role
    ├── available capabilities
    ├── planning rules
    ├── JSON output format
    ├── single-step examples
    ├── multi-step examples
    ├── conversation handling
    ├── unsupported-request handling
    └── JSON-only output requirement
        ↓
ask_llm(user_input)
        ↓
Print planner invocation
        ↓
Build Ollama request payload
    ├── model = qwen2.5:7b
    ├── keep_alive = 30m
    ├── prompt = SYSTEM_PROMPT + user input
    └── stream = False
        ↓
Build full_prompt separately
        ↓
Print prompt size
        ↓
Record request start time
        ↓
POST request to:
http://localhost:11434/api/generate
        ↓
Print POST execution time
        ↓
Parse JSON response
        ↓
Extract data["response"]
        ↓
Return LLM-generated response


FUNCTIONS:

ask_llm(user_input)
→ Sends the user input to the local Ollama API.
→ Uses the qwen2.5:7b model.
→ Combines SYSTEM_PROMPT with the user input.
→ Sends the request with streaming disabled.
→ Measures and prints the HTTP request duration.
→ Parses the returned JSON.
→ Returns the value of the response field.


CONNECTIONS:

User/planner input
→ ask_llm(user_input)

ask_llm()
→ Ollama API
→ http://localhost:11434/api/generate

Ollama request
→ qwen2.5:7b

SYSTEM_PROMPT
→ tells the LLM which intents/targets are available
→ defines expected JSON structure
→ provides planning examples
→ defines conversation and unsupported-request behavior

Ollama response
→ response JSON
→ data["response"]
→ returned from ask_llm()


BACKGROUND SYSTEMS:

Local LLM
→ Ruby communicates with an Ollama server running locally on port 11434.

Prompt-based planning
→ The planning behavior is defined through SYSTEM_PROMPT.

Capability constraints
→ The prompt explicitly restricts the LLM to listed intents and targets.

Structured output
→ The prompt instructs the model to return JSON containing:
    ├── goal
    └── tasks

Conversation handling
→ Normal conversation is represented by:
    goal = "chat"
    tasks = []

Unsupported handling
→ Unsupported requests are represented by:
    goal = "unsupported"
    tasks = []

Request timing
→ time.time() measures the POST request duration.


ROLE IN PROJECT:

ollama_client.py is Ruby's direct Ollama communication layer.

It does not itself execute tasks.

Its flow is:

User input
    ↓
SYSTEM_PROMPT + user input
    ↓
Ollama qwen2.5:7b
    ↓
Generated response
    ↓
ask_llm() returns response

The SYSTEM_PROMPT acts as the planning contract between Ruby and the local LLM.
29
***

30. FILE: chat_client.py
PATH: modules/llm/chat_client.py

WORKFLOW:

Module loaded
        ↓
Import assistant identity and personality
        ↓
Define Ollama API endpoint
        ↓
ask_chat(prompt)
        ↓
Build Ollama request payload
    ├── model = qwen2.5:7b
    ├── keep_alive = 30m
    ├── prompt contains:
    │     ├── assistant name
    │     ├── personality
    │     ├── response rules
    │     └── supplied conversation prompt
    └── stream = False
        ↓
Record request start time
        ↓
POST request to:
http://localhost:11434/api/generate
        ↓
Print Ollama request duration
        ↓
Parse JSON response
        ↓
Extract data["response"]
        ↓
Strip surrounding whitespace
        ↓
Return response


FUNCTIONS:

ask_chat(prompt)
→ Sends a conversational prompt to the local Ollama LLM.
→ Uses the qwen2.5:7b model.
→ Includes ASSISTANT_NAME and PERSONALITY in the generated prompt.
→ Applies conversational behavior rules before the supplied conversation.
→ Sends the request with streaming disabled.
→ Measures and prints the Ollama request duration.
→ Extracts the generated response from the returned JSON.
→ Strips surrounding whitespace from the response.
→ Returns the final response string.


CONNECTIONS:

ChatAgent
→ modules/llm/chat_client.py
→ ask_chat(prompt)

ask_chat()
→ ASSISTANT_NAME
→ modules/configs/personality.py

ask_chat()
→ PERSONALITY
→ modules/configs/personality.py

ask_chat()
→ Ollama API
→ http://localhost:11434/api/generate

Ollama
→ qwen2.5:7b

Ollama response
→ data["response"]
→ strip()
→ returned to ChatAgent


BACKGROUND SYSTEMS:

Local LLM
→ Uses an Ollama server running locally.

Conversation prompt
→ The supplied prompt is inserted under the "Conversation:" section.

Personality system
→ Assistant name and personality are included in every chat request.

Response rules
→ The prompt instructs the model to:
    ├── respond to actual user intent
    ├── match the user's tone
    ├── be concise by default
    ├── use conversation history when relevant
    ├── avoid invented facts
    ├── ask for clarification when information is missing
    └── avoid inventing new capabilities/intents.

Timing
→ time.time() measures the complete HTTP request duration.


ROLE IN PROJECT:

chat_client.py is Ruby's direct conversational LLM communication layer.

Its flow is:

ChatAgent
    ↓
ask_chat(prompt)
    ↓
Build conversational system prompt
    ↓
Ollama qwen2.5:7b
    ↓
Parse response
    ↓
Return cleaned text

30
***

31. FILE: memory_manager.py
PATH: modules/memory/memory_manager.py

WORKFLOW:

MemoryManager
        ↓
__init__()
        ↓
Create memory subsystems
    ├── ChatMemory
    ├── ChatSummary
    ├── UserMemory
    └── ProjectMemory
        ↓
get_context()
        ↓
Collect:
    ├── recent chat history
    ├── conversation summary
    ├── user facts
    └── project information
        ↓
Return combined context dictionary


FUNCTIONS:

MemoryManager.__init__()
→ Creates ChatMemory and stores it as self.chat.
→ Creates ChatSummary and stores it as self.summary.
→ Creates UserMemory and stores it as self.user.
→ Creates ProjectMemory and stores it as self.project.

MemoryManager.get_context()
→ Collects recent conversation history from self.chat.recent().
→ Collects the current summary from self.summary.get().
→ Collects all user memory facts from self.user.get_all().
→ Joins user facts into a single newline-separated string.
→ Collects project information from self.project.get_all().
→ Returns all four values in a context dictionary.

MemoryManager.clear_chat()
→ Clears chat memory using self.chat.clear().

MemoryManager.clear_summary()
→ Clears the conversation summary using self.summary.clear().

MemoryManager.clear_user_memory()
→ Clears user memory using self.user.clear().

MemoryManager.clear_all()
→ Clears chat memory.
→ Clears conversation summary.
→ Clears user memory.
→ Does not clear project memory in the current implementation.


CONNECTIONS:

ChatAgent
→ MemoryManager
→ get_context()

MemoryManager
→ modules/memory/chat_memory.py
→ ChatMemory

MemoryManager
→ modules/memory/chat_summary.py
→ ChatSummary

MemoryManager
→ modules/memory/user_memory.py
→ UserMemory

MemoryManager
→ modules/memory/project_memory.py
→ ProjectMemory

get_context()
→ ChatMemory.recent()
→ ChatSummary.get()
→ UserMemory.get_all()
→ ProjectMemory.get_all()


BACKGROUND SYSTEMS:

Memory aggregation
→ MemoryManager acts as the common interface for four memory subsystems.

Context structure returned by get_context():

{
    "history": recent chat history,
    "summary": conversation summary,
    "user_facts": newline-separated user facts,
    "projects": project information
}


ROLE IN PROJECT:

memory_manager.py is Ruby's central memory aggregation layer.

It does not directly store the individual memory records itself. Instead, it creates and coordinates:

    ├── ChatMemory
    ├── ChatSummary
    ├── UserMemory
    └── ProjectMemory

The resulting context is consumed by higher-level components such as ChatAgent.
31
***

32. FILE: chat_memory.py
PATH: modules/memory/chat_memory.py

WORKFLOW:

Module loaded
        ↓
Define memory limits:
    ├── MAX_MESSAGES = 20
    └── KEEP_RECENT = 10
        ↓
ChatMemory.__init__()
        ↓
Create JsonMemory
        ↓
Storage file:
    memory/chat_memory.json
        ↓
Load stored data
        ↓
    ├── Data exists
    │     → use stored messages
    │
    └── No data
          → create:
            {
                "messages": []
            }
          → save it
        ↓
Load messages into self.messages
        ↓
_trim_if_needed()
        ↓
ChatMemory ready


FUNCTIONS:

ChatMemory.__init__()
→ Creates a JsonMemory instance for memory/chat_memory.json.
→ Loads existing chat-memory data.
→ Initializes an empty messages structure when no data exists.
→ Loads the stored messages into self.messages.
→ Checks whether the message count exceeds MAX_MESSAGES.

ChatMemory._trim_if_needed()
→ Checks whether self.messages contains more than 20 messages.
→ If the limit is exceeded, keeps only the most recent 10 messages.
→ Saves the trimmed message list.

ChatMemory.save()
→ Saves the current messages list through JsonMemory.
→ Stores the data using the "messages" key.

ChatMemory.add_user(text)
→ Checks whether the supplied text is one of the ignored short/common commands.
→ Ignored inputs are not added to chat history.
→ Otherwise appends:
    "User: <text>"
→ Saves the updated messages.
→ Checks whether trimming is required.

Ignored inputs include:
    ├── hi
    ├── hello
    ├── hey
    ├── ok
    ├── okay
    ├── thanks
    ├── thank you
    ├── show memory
    ├── show user memory
    ├── clear user memory
    └── forget everything

ChatMemory.add_assistant(text)
→ Appends:
    "Assistant: <text>"
→ Saves the updated messages.
→ Checks whether trimming is required.

ChatMemory.recent(count=12)
→ Takes the most recent `count` messages.
→ Joins them with newline characters.
→ Returns the resulting conversation history string.

ChatMemory.clear()
→ Replaces the current message list with an empty list.
→ Saves the empty message list.


CONNECTIONS:

MemoryManager
→ creates ChatMemory

ChatAgent
→ self.memory.chat.add_user(text)
→ stores user conversation messages

ChatAgent
→ self.memory.chat.add_assistant(response)
→ stores assistant responses

ChatAgent
→ self.memory.get_context()
→ MemoryManager calls ChatMemory.recent()

ChatMemory
→ JsonMemory
→ memory/chat_memory.json


BACKGROUND SYSTEMS:

Persistent storage
→ JsonMemory handles loading and saving the chat-memory data.

Message limit
→ MAX_MESSAGES = 20.

Trimming behavior
→ When more than 20 messages exist:
    → only the latest 10 are retained.

Recent context
→ recent(count=12) defaults to returning the latest 12 messages.

Input filtering
→ Certain greetings, acknowledgements, and memory commands are excluded from chat history.


ROLE IN PROJECT:

chat_memory.py is Ruby's persistent conversation-history component.

Its flow is:

User/Assistant message
        ↓
ChatMemory
        ↓
Filter user message when necessary
        ↓
Append to messages
        ↓
JsonMemory
        ↓
memory/chat_memory.json

It provides recent conversation history to MemoryManager and, through it, ChatAgent.

32
***

33. FILE: json_memory.py
PATH: modules/memory/json_memory.py

WORKFLOW:

JsonMemory
        ↓
__init__(path)
        ↓
Store the supplied file path
        ↓
load()
        ↓
Check whether the path exists
        ↓
    ├── Does not exist
    │       → return {}
    │
    └── Exists
            → open JSON file
            → json.load()
            → return loaded data

save(data)
        ↓
Create parent directory if necessary
        ↓
Open configured path for writing
        ↓
json.dump(data, indent=4)
        ↓
JSON data persisted to disk


FUNCTIONS:

JsonMemory.__init__(path)
→ Stores the supplied storage path in self.path.

JsonMemory.load()
→ Checks whether the configured file exists.
→ Returns an empty dictionary when the file does not exist.
→ Otherwise opens the file using UTF-8 encoding.
→ Parses the file contents using json.load().
→ Returns the parsed JSON data.

JsonMemory.save(data)
→ Creates the parent directory for the configured path when necessary.
→ Opens the configured file using UTF-8 encoding.
→ Writes the supplied data as formatted JSON with an indentation of 4 spaces.


CONNECTIONS:

ChatMemory
→ creates JsonMemory("memory/chat_memory.json")

JsonMemory.load()
→ reads persisted JSON data.

JsonMemory.save()
→ writes persisted JSON data.


BACKGROUND SYSTEMS:

Persistent JSON storage
→ Provides a small reusable interface for loading and saving JSON files.

Directory creation
→ save() creates the parent directory using os.makedirs(..., exist_ok=True).

Encoding
→ Files are read and written using UTF-8.


ROLE IN PROJECT:

json_memory.py is Ruby's low-level JSON persistence utility for memory components.

Its role is to provide:

    Memory component
        ↓
    JsonMemory
        ↓
    JSON file on disk

It does not define the structure or meaning of the stored data. The calling memory component supplies the data structure.

33
***

34. FILE: chat_summary.py
PATH: modules/memory/chat_summary.py

WORKFLOW:

ChatSummary
        ↓
__init__()
        ↓
Create JsonMemory
        ↓
Storage file:
    memory/chat_summary.json
        ↓
Load stored data
        ↓
    ├── Data exists
    │     → load "summary"
    │
    └── No data
          → create:
            {
                "summary": ""
            }
          → save it
        ↓
Store summary in self.summary


FUNCTIONS:

ChatSummary.__init__()
→ Creates a JsonMemory instance for memory/chat_summary.json.
→ Loads existing summary data.
→ If no data exists, initializes the summary as an empty string and saves it.
→ Loads the "summary" value into self.summary.
→ Uses an empty string if the "summary" key is missing.

ChatSummary.get()
→ Returns the current summary stored in self.summary.

ChatSummary.set(text)
→ Replaces the current summary with the supplied text.
→ Saves the new summary to memory/chat_summary.json.

ChatSummary.clear()
→ Sets the current summary to an empty string.
→ Saves the empty summary to memory/chat_summary.json.

ChatSummary.append(text)
→ Does nothing when text is empty.
→ If a summary already exists, appends the new text on a new line.
→ If no summary exists, sets the summary to the supplied text.
→ Saves the updated summary to memory/chat_summary.json.


CONNECTIONS:

MemoryManager
→ creates ChatSummary

MemoryManager.get_context()
→ ChatSummary.get()
→ retrieves the current summary.

ChatSummary
→ JsonMemory
→ memory/chat_summary.json

Summary update
→ ChatSummary.set()
→ ChatSummary.append()
→ JsonMemory.save()


BACKGROUND SYSTEMS:

Persistent summary
→ The summary is stored in memory/chat_summary.json.

JSON storage
→ JsonMemory handles loading and saving the summary data.

Summary structure:

{
    "summary": "..."
}


ROLE IN PROJECT:

chat_summary.py is Ruby's persistent conversation-summary component.

It maintains one summary string and provides operations to:

    ├── get the summary
    ├── replace the summary
    ├── append to the summary
    └── clear the summary

MemoryManager exposes this summary as part of the combined context returned by get_context().

34
***

35. FILE: user_memory.py
PATH: modules/memory/user_memory.py

WORKFLOW:

UserMemory
        ↓
__init__()
        ↓
Create JsonMemory
        ↓
Storage file:
    memory/user_memory.json
        ↓
Load stored data
        ↓
Extract:
    "facts"
        ↓
If facts are missing:
    → use []
        ↓
Store facts in self.facts


FUNCTIONS:

UserMemory.__init__()
→ Creates a JsonMemory instance for memory/user_memory.json.
→ Loads stored user-memory data.
→ Retrieves the "facts" list.
→ Uses an empty list when no facts are stored.

UserMemory.save()
→ Saves the current self.facts list through JsonMemory.
→ Stores it under the "facts" key.

UserMemory.add_fact(fact)
→ Removes surrounding whitespace from the supplied fact.
→ Converts the fact to lowercase.
→ Creates a lowercase version of existing facts for duplicate checking.
→ If the fact already exists, returns without adding it.
→ Otherwise appends the normalized fact to self.facts.
→ Saves the updated facts.

UserMemory.remove_fact(fact)
→ Removes every stored fact where the supplied text appears in the fact, using a case-insensitive comparison.
→ Saves the resulting facts list.

UserMemory.get_all()
→ Returns the current self.facts list.

UserMemory.clear()
→ Replaces self.facts with an empty list.
→ Saves the empty list.


CONNECTIONS:

MemoryManager
→ creates UserMemory

ChatAgent
→ self.memory.user.get_all()
→ retrieves user facts

ChatAgent
→ self.memory.user.add_fact(fact)
→ stores a new user fact

ChatAgent
→ self.memory.user.remove_fact(fact)
→ removes matching user facts

ChatAgent
→ self.memory.user.clear()
→ clears user memory

UserMemory
→ JsonMemory
→ memory/user_memory.json


BACKGROUND SYSTEMS:

Persistent user memory
→ User facts are stored in memory/user_memory.json.

Normalization
→ New facts are stripped and converted to lowercase before storage.

Duplicate prevention
→ add_fact() does not add a fact when a case-insensitive equivalent already exists.

Removal behavior
→ remove_fact() removes facts containing the supplied text, rather than requiring an exact full-fact match.

Storage structure:

{
    "facts": [
        "..."
    ]
}


ROLE IN PROJECT:

user_memory.py is Ruby's persistent user-fact storage component.

It provides the operations used to:

    ├── add user facts
    ├── remove matching facts
    ├── retrieve all facts
    └── clear all user facts

MemoryManager exposes this component to higher-level systems such as ChatAgent.

35
***

36. FILE: project_memory.py
PATH: modules/memory/project_memory.py

WORKFLOW:

ProjectMemory
        ↓
__init__()
        ↓
Create JsonMemory
        ↓
Storage file:
    memory/project_memory.json
        ↓
Load stored data
        ↓
    ├── Data exists
    │     → load "projects"
    │
    └── No data
          → create:
            {
                "projects": {}
            }
          → save it
        ↓
Store projects in self.projects


FUNCTIONS:

ProjectMemory.__init__()
→ Creates a JsonMemory instance for memory/project_memory.json.
→ Loads existing project-memory data.
→ If no data exists, initializes an empty "projects" dictionary and saves it.
→ Loads the "projects" dictionary into self.projects.

ProjectMemory.save()
→ Saves the current self.projects dictionary through JsonMemory.
→ Stores it under the "projects" key.

ProjectMemory.set_project(name, data)
→ Associates the supplied data with the project name.
→ Stores it in self.projects[name].
→ Saves the updated project memory.

ProjectMemory.get_project(name)
→ Looks up a project by name.
→ Returns the stored project data.
→ Returns None when the project name is not present.

ProjectMemory.get_all()
→ Returns the complete self.projects dictionary.

ProjectMemory.delete_project(name)
→ Checks whether the supplied project name exists.
→ If it exists, removes it from self.projects.
→ Saves the updated project dictionary.


CONNECTIONS:

MemoryManager
→ creates ProjectMemory

MemoryManager.get_context()
→ ProjectMemory.get_all()
→ includes project information in the combined memory context.

ProjectMemory
→ JsonMemory
→ memory/project_memory.json

Project creation/update
→ ProjectMemory.set_project(name, data)

Project retrieval
→ ProjectMemory.get_project(name)

Project deletion
→ ProjectMemory.delete_project(name)


BACKGROUND SYSTEMS:

Persistent project memory
→ Project information is stored in memory/project_memory.json.

Storage structure:

{
    "projects": {
        "<project_name>": <project_data>
    }
}

Project data
→ The file does not impose a specific internal structure on the data value supplied to set_project().


ROLE IN PROJECT:

project_memory.py is Ruby's persistent project-information storage component.

It provides:

    ├── create/update project records
    ├── retrieve a specific project
    ├── retrieve all projects
    └── delete a project

MemoryManager exposes the complete project collection through get_context().

36
***

37. FILE: llm_planner.py
PATH: modules/agents/llm_planner.py

WORKFLOW:

LLMPlanner.plan(goal, context)
        ↓
Normalize goal
        ↓
If goal is empty
        → return None
        ↓
Check deterministic target clarification
        ↓
If target looks like a misspelled known target
        → return clarification
        ↓
Build planning context
        ↓
If context was not supplied
        → ContextAgent().planner_context()
        ↓
Get Runtime V2 capabilities
        → planner_capabilities()
        ↓
Build planner prompt
        ↓
_build_prompt()
        ├── user goal
        ├── current context
        ├── follow-up answer handling
        ├── runtime capabilities
        ├── capability contract
        ├── action interpretation rules
        ├── clarification rules
        ├── unsupported rules
        └── executable-plan format
        ↓
ask_llm(prompt)
        ↓
Receive raw LLM response
        ↓
_parse_json(response)
        ├── strip response
        ├── remove markdown code fences if present
        └── json.loads()
        ↓
Validate response is a dictionary
        ↓
_handle_special_status(data)
        ├── conversation
        ├── clarification
        └── unsupported
        ↓
If special status exists
        → return it directly
        ↓
If response contains a single task directly
        → normalize into:
           status = plan
           goal = original goal
           tasks = [task]
        ↓
Extract tasks
        ↓
For every task:
        _validate_task(item)
        ├── validate dictionary
        ├── extract intent
        ├── extract target
        ├── extract query
        ├── validate field types
        ├── strip values
        ├── check query-required capabilities
        ├── check has_capability(intent, target)
        └── create Task(...)
        ↓
If any task is invalid
        → return None
        ↓
If task list is empty
        → return Plan(goal, tasks=[])
        ↓
Create final Plan
        ↓
return Plan(goal, tasks)


TARGET CLARIFICATION:

_check_target_clarification(goal)
        ↓
Convert goal to lowercase
        ↓
Known targets:
        ├── youtube
        ├── google
        ├── github
        └── chatgpt
        ↓
Compare words against known targets
        ↓
If a word is sufficiently similar to a known target
        → create corrected goal
        → return:
           status = clarification
           question = "Do you mean <target>?"
           resolution = corrected goal
        ↓
Otherwise
        → return None


JSON PARSING:

_parse_json(response)
        ↓
strip response
        ↓
If response begins with ```
        → remove first line
        → remove final ``` line
        ↓
json.loads(response)
        ↓
return parsed object


SPECIAL STATUS HANDLING:

_handle_special_status(data)
        ↓
Check that data is a dictionary
        ↓
Read data["status"]
        ↓
If status is:
        ├── conversation
        ├── clarification
        └── unsupported
            ↓
            return data
        ↓
Otherwise
        → return None


TASK VALIDATION:

_validate_task(item)
        ↓
Check item is dictionary
        ↓
Extract:
        ├── intent
        ├── target
        └── query
        ↓
Validate intent is string
        ↓
Validate target is string
        ↓
If query is not string
        → convert it to string
        ↓
Strip all values
        ↓
Require intent and target
        ↓
Check query-required capabilities:

screen:
        ├── scroll
        ├── click_text
        ├── double_click_text
        ├── right_click_text
        └── type_at_text

browser:
        ├── open_url
        ├── search_google
        ├── search_youtube
        └── ask_chatgpt

        ↓
If one of these requires a query
and query is empty
        → reject task
        ↓
Check:
        has_capability(intent, target)
        ↓
If capability does not exist
        → reject task
        ↓
Create:
        Task(
            intent=intent,
            target=target,
            query=query
        )
        ↓
return Task


CAPABILITY CONTRACT:

_format_capability_contract()
        ↓
planner_capabilities()
        ↓
For every capability:
        ├── intent
        ├── target
        ├── purpose
        └── limitations
        ↓
Format each capability as a text line
        ↓
Join all lines
        ↓
return capability contract


PROMPT CONSTRUCTION:

_build_prompt(goal, context, runtime_capabilities)
        ↓
_format_capability_contract()
        ↓
Construct large planning prompt containing:
        ├── user goal
        ├── current context
        ├── follow-up answer handling
        ├── runtime capabilities
        ├── available action contract
        ├── action interpretation
        ├── core planning rules
        ├── generalization rules
        ├── conversation response format
        ├── clarification response format
        ├── unsupported response format
        ├── executable plan format
        ├── task parameter rules
        ├── screen capability rules
        └── JSON-only requirement
        ↓
return prompt


MAIN LLM PLANNING FLOW:

plan()
        ↓
_check_target_clarification()
        ↓
ContextAgent.planner_context()
        ↓
planner_capabilities()
        ↓
_build_prompt()
        ↓
ask_llm()
        ↓
_parse_json()
        ↓
_handle_special_status()
        ↓
Normalize single-task response if necessary
        ↓
Validate task list
        ↓
_validate_task() for every task
        ↓
Build Task objects
        ↓
Build final Plan object
        ↓
return Plan


FUNCTIONS:

_check_target_clarification(goal)
→ Detects likely misspellings of known targets such as YouTube, Google, GitHub, and ChatGPT and returns a clarification request when appropriate.

_parse_json(response)
→ Converts the LLM response into a Python JSON object and removes markdown code fences if the LLM included them.

_handle_special_status(data)
→ Detects conversation, clarification, and unsupported planner responses.

_validate_task(item)
→ Validates one LLM-generated task against the expected structure and Runtime V2 capability registry, then creates a Task object.

_format_capability_contract()
→ Converts the currently available planner capabilities into the capability contract supplied to the LLM.

_build_prompt(goal, context, runtime_capabilities)
→ Builds the complete instruction prompt used by the LLM planning stage.

plan(goal, context=None)
→ Main planner entry point. Performs clarification checking, context construction, capability retrieval, prompt construction, LLM invocation, JSON parsing, status handling, task validation, and final Plan construction.


CONNECTIONS:

AdaptivePlanner
→ creates LLMPlanner
→ calls LLMPlanner.plan(goal, planner_context)

LLMPlanner
→ asks ContextAgent for planner context when context is not supplied

LLMPlanner
→ asks Runtime V2 capability registry for planner_capabilities()

LLMPlanner
→ uses has_capability(intent, target) to validate every generated task

LLMPlanner
→ sends the constructed prompt to modules/llm/ollama_client.py
→ receives the LLM response

LLMPlanner
→ creates Task objects from validated LLM output

LLMPlanner
→ creates the final Plan object consumed by the higher-level planner

BACKGROUND SYSTEMS:

Ollama local LLM
→ receives the planner prompt through ask_llm()

Runtime V2 Capability Registry
→ provides the executable intent/target combinations
→ validates generated tasks

ContextAgent
→ provides current planning context when no context is supplied

ROLE IN PROJECT:

LLMPlanner is Ruby's LLM-based goal interpretation and planning layer.

It does not directly execute actions.

Its main responsibility is to translate a natural-language goal into one of three major outcomes:

1. A validated executable Plan containing Task objects.
2. A clarification response when the request is ambiguous.
3. A conversation/unsupported response when the request should not become an executable task.

The planner constrains the LLM to the capabilities currently registered in Runtime V2 and validates the LLM's generated tasks before returning them.

SOURCE BASIS:

The file defines LLMPlanner in modules/agents/llm_planner.py and imports ask_llm, Task, Plan, planner_capabilities, has_capability, and ContextAgent. :contentReference[oaicite:0]{index=0}

37
***

38. FILE: context_agent.py
PATH: modules/agents/context_agent.py

WORKFLOW:

ContextAgent
        ↓
build_context()
        ↓
Create SituationAgent
        ↓
SituationAgent.analyze()
        ↓
Obtain situation information
        ↓
Create ScreenAwarenessAgent
        ↓
ScreenAwarenessAgent.observe()
        ↓
Obtain screen information
        ↓
Build context dictionary
        ├── success = True
        ├── situation = situation result
        └── screen = screen result
        ↓
return context


PLANNER CONTEXT FLOW:

planner_context()
        ↓
build_context()
        ↓
Get "situation" from context
        ↓
Get "state" from situation
        ↓
Extract environment state:
        ├── active_app
        ├── current_website
        ├── working_directory
        ├── last_task
        └── last_search
        ↓
Convert each value into a readable text line
        ↓
Join all lines with newline characters
        ↓
return formatted planner context


FUNCTIONS:

build_context()
→ Creates SituationAgent and ScreenAwarenessAgent, obtains their current information, and returns it together as a context dictionary.

planner_context()
→ Builds the current context, extracts selected state information from the situation result, and formats it into text for the planner.


CONNECTIONS:

ContextAgent
→ SituationAgent.analyze()
→ obtains situation information

ContextAgent
→ ScreenAwarenessAgent.observe()
→ obtains screen-awareness information

ContextAgent
→ returns both results through build_context()

LLMPlanner
→ uses ContextAgent().planner_context()
→ receives formatted current-environment information

BACKGROUND SYSTEMS:

SituationAgent
→ provides the "situation" data used by ContextAgent.

ScreenAwarenessAgent
→ provides the "screen" data included in the context dictionary.

ROLE IN PROJECT:

ContextAgent acts as Ruby's context-collection layer for planning.

It combines situation information and screen-awareness information into a single context structure.

For planner use, it extracts selected environmental state values and converts them into a text representation containing:

Active Application
Current Website
Working Directory
Recent Task
Last Search

The resulting text is supplied to the planning system as current environment context.

38
***

39. FILE: situation_agent.py
PATH: modules/agents/situation_agent.py

WORKFLOW:

SituationAgent
        ↓
analyze()
        ↓
get_state()
        ↓
Obtain current world state
        ↓
get_focus()
        ↓
Obtain currently focused element
        ↓
Extract from world state:
        ├── active_app
        ├── current_website
        └── last_search
        ↓
Create empty situation list
        ↓
If active_app exists
        → add "Active app: <active_app>"
        ↓
If current_website exists
        → add "Website: <current_website>"
        ↓
If last_search exists
        → add "Last search: <last_search>"
        ↓
If focus exists
        → add "Focused element: <focus>"
        ↓
If nothing was added
        → add "No environment information available"
        ↓
Build result:
        ├── success = True
        ├── summary = situation information joined with " | "
        └── state = complete world state
        ↓
return result


FUNCTIONS:

analyze()
→ Reads the current world state and focus state, extracts selected environmental information, creates a human-readable situation summary, and returns the summary together with the complete world state.


CONNECTIONS:

SituationAgent
→ core.world_state.get_state()
→ obtains Ruby's current world state

SituationAgent
→ core.focus_state.get_focus()
→ obtains the currently focused element

ContextAgent
→ SituationAgent.analyze()
→ receives:
   ├── success
   ├── summary
   └── state

LLMPlanner
→ ContextAgent.planner_context()
→ indirectly receives selected state information produced by SituationAgent.


BACKGROUND SYSTEMS:

World State
→ provides:
   ├── active_app
   ├── current_website
   └── last_search

Focus State
→ provides the current focused element.


ROLE IN PROJECT:

SituationAgent converts Ruby's stored environment state and focus information into a current situation representation.

It serves as an intermediate context layer between the state-tracking systems and ContextAgent.

Its output contains both:

1. A human-readable situation summary.
2. The complete world state dictionary.

39
***

40. FILE: screen_awareness_agent.py
PATH: modules/agents/screen_awareness_agent.py

WORKFLOW:

ScreenAwarenessAgent
        ↓
observe()
        ↓
capture_screen()
        ↓
Check capture_result["success"]
        ↓
If capture failed
        → return:
           success = False
           error = "Screen capture failed"
        ↓
If capture succeeded
        → obtain image_path
        ↓
analyze_screen(image_path)
        ↓
return analysis result


CONTAINS FLOW:

contains(target_text)
        ↓
observe()
        ↓
Check analysis success
        ↓
If unsuccessful
        → return False
        ↓
Get raw_text from analysis
        ↓
Convert target_text and raw_text to lowercase
        ↓
Check whether target_text exists in raw_text
        ↓
return True / False


CONTEXT FLOW:

get_context()
        ↓
observe()
        ↓
Check analysis success
        ↓
If unsuccessful
        → return {}
        ↓
Get "context" from analysis result
        ↓
return context


SUMMARY FLOW:

get_summary()
        ↓
observe()
        ↓
Check analysis success
        ↓
If unsuccessful
        → return "Screen analysis failed"
        ↓
Get "summary" from analysis result
        ↓
return summary


FUNCTIONS:

observe()
→ Captures the current screen, checks whether capture succeeded, sends the captured image path to screen analysis, and returns the resulting analysis.

contains(target_text)
→ Performs screen observation and checks whether the requested text appears in the returned raw OCR text.

get_context()
→ Performs screen observation and returns the context field from the screen-analysis result.

get_summary()
→ Performs screen observation and returns the summary field from the screen-analysis result.


CONNECTIONS:

ScreenAwarenessAgent
→ modules/vision/screen_capture.py
→ capture_screen()
→ obtains the current screen image and its path

ScreenAwarenessAgent
→ modules/vision/screen_analyzer.py
→ analyze_screen(image_path)
→ obtains screen analysis

ContextAgent
→ ScreenAwarenessAgent.observe()
→ receives screen-analysis information

ScreenAwarenessAgent
→ contains()
→ checks text against the analysis raw_text

ScreenAwarenessAgent
→ get_context()
→ exposes the analysis context

ScreenAwarenessAgent
→ get_summary()
→ exposes the analysis summary


BACKGROUND SYSTEMS:

Screen Capture
→ creates the current screen image used for analysis.

Screen Analyzer
→ analyzes the captured screen and provides the result consumed by ScreenAwarenessAgent.


ROLE IN PROJECT:

ScreenAwarenessAgent is Ruby's screen-observation interface.

It connects screen capture with screen analysis and provides several higher-level access methods:

1. observe the current screen,
2. check whether specific text is visible,
3. retrieve screen context,
4. retrieve a screen summary.

ContextAgent uses its observe() method when constructing Ruby's overall environment context.

40
***

41. FILE: screen_capture.py
PATH: modules/vision/screen_capture.py

WORKFLOW:

capture_screen(output="screen.png")
        ↓
Create an MSS screen-capture instance
        ↓
mss()
        ↓
Capture the screen using:
        sct.shot(output=output)
        ↓
If capture succeeds
        → return:
           success = True
           path = output
        ↓
If an exception occurs
        → return:
           success = False
           error = exception message


FUNCTIONS:

capture_screen(output="screen.png")
→ Captures the screen using the MSS library and saves the screenshot to the specified output path. Returns the path on success or the exception message on failure.


CONNECTIONS:

ScreenAwarenessAgent
→ capture_screen()
→ receives:
   ├── success
   └── path / error

capture_screen()
→ MSS
→ performs the actual screen capture

ROLE IN PROJECT:

screen_capture.py is Ruby's low-level screen-capture component.

It performs the actual screenshot operation using MSS and does not perform screen interpretation itself.

The captured image is passed upward through ScreenAwarenessAgent to the screen-analysis layer.

41
***

42. FILE: screen_analyzer.py
PATH: modules/vision/screen_analyzer.py

WORKFLOW:

analyze_screen(path)
        ↓
read_text(path)
        ↓
Check OCR result
        ↓
If OCR fails
        → return OCR result directly
        ↓
Convert OCR text to lowercase
        ↓
Create empty findings list
        ↓
Create context:
        ├── app = None
        ├── website = None
        └── project = None
        ↓
Detect applications from OCR text
        ├── chatgpt
        ├── firefox
        ├── terminal
        ├── visual studio code
        └── sublime
        ↓
Add matching application findings
        ↓
Set context["app"] for detected applications
        ↓
Detect websites from OCR text
        ├── github
        ├── youtube
        ├── google
        ├── stackoverflow
        ├── reddit
        └── huggingface
        ↓
Add matching website findings
        ↓
Set context["website"] for detected websites
        ↓
Detect programming-related information
        ├── python
        ├── .py
        ├── traceback
        ├── error
        ├── exception
        └── module not found
        ↓
Add corresponding findings
        ↓
Detect Ruby/project-related information
        ├── ai-assistant
        ├── easyocr
        ├── whisper
        ├── vosk
        ├── ollama
        └── piper
        ↓
Add corresponding findings
        ↓
Set context["project"] when ai-assistant is detected
        ↓
Remove duplicate findings
        ↓
Calculate confidence:
        len(findings) × 10
        capped at 100
        ↓
Create summary
        ↓
If findings exist
        → join findings with " | "
        ↓
Otherwise
        → "No known activity detected"
        ↓
Return:
        ├── success
        ├── summary
        ├── findings
        ├── context
        ├── confidence
        └── raw_text


DETECTION FLOW:

APPLICATION DETECTION:

"chatgpt"
→ finding: "ChatGPT is open"

"firefox"
→ finding: "Firefox is open"
→ context["app"] = "firefox"

"terminal"
→ finding: "Terminal is open"
→ context["app"] = "terminal"

"visual studio code"
→ finding: "VS Code detected"
→ context["app"] = "vscode"

"sublime"
→ finding: "Sublime Text detected"
→ context["app"] = "sublime"


WEBSITE DETECTION:

"github"
→ finding: "GitHub detected"
→ context["website"] = "github"

"youtube"
→ finding: "YouTube detected"
→ context["website"] = "youtube"

"google"
→ finding: "Google detected"
→ context["website"] = "google"

"stackoverflow"
→ finding: "Stack Overflow detected"
→ context["website"] = "stackoverflow"

"reddit"
→ finding: "Reddit detected"
→ context["website"] = "reddit"

"huggingface"
→ finding: "Hugging Face detected"
→ context["website"] = "huggingface"


PROGRAMMING DETECTION:

"python"
→ "Python related work detected"

".py"
→ "Python files detected"

"traceback"
→ "Python traceback detected"

"error"
→ "Error message detected"

"exception"
→ "Exception detected"

"module not found"
→ "Import error detected"


PROJECT / DEVELOPMENT DETECTION:

"ai-assistant"
→ "AI assistant project detected"
→ context["project"] = "ai-assistant"

"easyocr"
→ "OCR development detected"

"whisper"
→ "Speech recognition work detected"

"vosk"
→ "Vosk speech system detected"

"ollama"
→ "Ollama detected"

"piper"
→ "Piper TTS detected"


FUNCTIONS:

analyze_screen(path)
→ Reads OCR text from the supplied screen image, detects known applications, websites, programming activity, and project-related terms, builds context and findings, calculates a confidence value, and returns the complete screen-analysis result.


CONNECTIONS:

ScreenAwarenessAgent
→ analyze_screen(image_path)
→ receives:
   ├── success
   ├── summary
   ├── findings
   ├── context
   ├── confidence
   └── raw_text

screen_analyzer.py
→ modules/vision/ocr_reader.py
→ read_text(path)
→ obtains OCR text from the captured screen.


BACKGROUND SYSTEMS:

OCR Reader
→ converts the captured screen image into text.

Screen Analyzer
→ does not perform OCR itself.
→ it interprets the OCR text using predefined keyword checks.


ROLE IN PROJECT:

screen_analyzer.py is Ruby's rule-based screen interpretation layer.

It takes OCR output and converts detected text into structured environment information.

Its output separates screen understanding into:

1. findings
   → individual detected activities or elements.

2. context
   → detected application, website, and project.

3. confidence
   → calculated from the number of detected findings.

4. raw_text
   → original OCR text returned by the OCR reader.

This result is consumed by ScreenAwarenessAgent and subsequently included in the broader context collected by ContextAgent.

42
***

43. FILE: ocr_reader.py
PATH: modules/vision/ocr_reader.py

WORKFLOW:

read_text(path)
        ↓
Open image using PIL
        ↓
Image.open(path)
        ↓
Resize image
        ├── width  → width // 3
        └── height → height // 3
        ↓
Run Tesseract OCR
        ↓
pytesseract.image_to_string(
    image,
    config="--oem 1 --psm 6"
)
        ↓
Obtain extracted text
        ↓
Return:
        ├── success = True
        └── text = extracted OCR text


FUNCTIONS:

read_text(path)
→ Opens the supplied image, reduces its dimensions to one-third of the original width and height, runs Tesseract OCR using the specified configuration, and returns the extracted text.


CONNECTIONS:

screen_analyzer.py
→ read_text(path)
→ receives:
   ├── success
   └── text

ScreenAwarenessAgent
→ indirectly uses this file through:
   ScreenAwarenessAgent.observe()
        ↓
   capture_screen()
        ↓
   analyze_screen()
        ↓
   read_text()


BACKGROUND SYSTEMS:

PIL Image
→ opens the screenshot and performs the resize operation.

pytesseract
→ sends the resized image through Tesseract OCR and produces the extracted text.


ROLE IN PROJECT:

ocr_reader.py is Ruby's OCR extraction layer for the screen-awareness pipeline.

It converts a screenshot image into machine-readable text.

The resulting OCR text is passed to screen_analyzer.py, where Ruby performs the rule-based detection of applications, websites, programming activity, and project-related information.

43
***

44. FILE: plan_schema.py
PATH: core/schemas/plan_schema.py

WORKFLOW:

Plan
        ↓
Dataclass initialization
        ↓
Receives:
        ├── goal
        └── tasks
        ↓
Stores both values as Plan fields


FUNCTIONS:

No explicit functions are defined.

Plan(...)
→ Dataclass-generated constructor creates a Plan object containing a goal string and a list of Task objects.


CONNECTIONS:

LLMPlanner
→ validates individual LLM-generated tasks
→ creates Task objects
→ creates Plan(goal, tasks)

AdaptivePlanner
→ receives the Plan returned by LLMPlanner

Plan
→ contains the overall goal
→ contains the executable Task objects associated with that goal.


BACKGROUND SYSTEMS:

Python dataclasses
→ automatically generate the Plan class constructor and other standard dataclass behavior.

Task
→ imported from core.schemas.task_schema.py
→ used as the declared type for each item in the tasks list.


ROLE IN PROJECT:

plan_schema.py defines the data structure used to represent a Ruby execution plan.

A Plan contains:

1. goal
   → the overall user goal represented by the plan.

2. tasks
   → a list of Task objects that represent the individual executable steps.

This file defines the structure only; it does not perform planning or execution.

44
***

45. FILE: task_schema.py
PATH: core/schemas/task_schema.py

WORKFLOW:

Task
        ↓
Dataclass initialization
        ↓
Receives:
        ├── intent
        ├── target
        └── query
        ↓
Stores the values as Task fields


FUNCTIONS:

No explicit functions are defined.

Task(...)
→ Dataclass-generated constructor creates a Task object containing the requested intent, target, and query.


CONNECTIONS:

LLMPlanner
→ validates LLM-generated task data
→ creates Task(
     intent,
     target,
     query
   )

Plan
→ stores multiple Task objects in its tasks list

AdaptivePlanner
→ receives plans containing Task objects

Task
→ represents one executable action within a Ruby plan.


BACKGROUND SYSTEMS:

Python dataclasses
→ automatically generate the Task constructor and standard dataclass behavior.


ROLE IN PROJECT:

task_schema.py defines the basic data structure for one executable Ruby task.

Each Task contains:

1. intent
   → the action category.

2. target
   → the specific target of that action.

3. query
   → additional information required by the action.

`intent` is required.

`target` and `query` default to empty strings.

This file only defines the Task data structure; it does not perform planning or execution.
45
***

46. FILE: capability_registry_v2.py
PATH: core/capability_registry_v2.py

WORKFLOW:

Runtime capability registration
        ↓
register_capability(
    intent,
    capability,
    target,
    purpose,
    limitations,
    examples
)
        ↓
Check whether intent exists
        ↓
If not
        → create capabilities[intent]
        ↓
Store capability information under:
        capabilities[intent][target]
        ↓
Store:
        ├── object
        ├── purpose
        ├── limitations
        └── examples


CAPABILITY RETRIEVAL:

get_capability(intent, target)
        ↓
Check whether intent exists
        ↓
If intent does not exist
        → return None
        ↓
Find target entry
        ↓
If target does not exist
        → return None
        ↓
Return stored capability object


CAPABILITY VALIDATION:

has_capability(intent, target)
        ↓
get_capability(intent, target)
        ↓
If capability object exists
        → True
        ↓
Otherwise
        → False


CAPABILITY EXISTENCE BY INTENT:

capability_exists(intent)
        ↓
Check whether intent exists in capabilities
        ↓
return True / False


REGISTRY DISPLAY:

show_capabilities()
        ↓
Return complete capabilities dictionary


CAPABILITY SUMMARY:

capability_summary()
        ↓
Iterate through every intent
        ↓
Iterate through every target
        ↓
Build readable information containing:
        ├── intent
        ├── target
        ├── purpose
        ├── limitations
        └── examples
        ↓
Join lines
        ↓
return formatted summary


PLANNER CAPABILITY EXPORT:

planner_capabilities()
        ↓
Iterate through all registered intents
        ↓
Iterate through all registered targets
        ↓
Check target
        ↓
If target is None
        → skip capability
        ↓
For registered targeted capabilities
        → create planner entry containing:
           ├── intent
           ├── target
           ├── purpose
           ├── limitations
           └── examples
        ↓
Append entry to result
        ↓
return result


MAIN REGISTRY FLOW:

Capability registration
        ↓
capabilities dictionary
        ↓
        ├── get_capability()
        │       ↓
        │   Capability Object
        │
        ├── has_capability()
        │       ↓
        │   True / False
        │
        ├── show_capabilities()
        │       ↓
        │   Complete registry
        │
        ├── capability_summary()
        │       ↓
        │   Human-readable registry
        │
        └── planner_capabilities()
                ↓
            Planner-facing capability list


FUNCTIONS:

capability_exists(intent)
→ Checks whether the supplied intent exists in the capability registry.

register_capability(intent, capability, target=None, purpose="", limitations="", examples=None)
→ Registers a capability object and its metadata under an intent and optional target.

get_capability(intent, target=None)
→ Retrieves the registered capability object for an intent and target.

has_capability(intent, target=None)
→ Checks whether a capability object exists for the supplied intent and target.

show_capabilities()
→ Returns the complete internal capability registry.

capability_summary()
→ Converts the registered capabilities and their metadata into a formatted text summary.

planner_capabilities()
→ Produces the capability information exposed to the LLM planner, excluding entries whose target is None.


CONNECTIONS:

Runtime Bootstrap
→ register_capability()
→ registers Runtime V2 capability objects.

LLMPlanner
→ planner_capabilities()
→ receives the currently registered targeted capabilities.

LLMPlanner
→ has_capability(intent, target)
→ validates every generated Task against the registry.

Intent Executor
→ get_capability(intent, target)
→ retrieves capability objects for capability-based execution.

Capability Registry
→ stores both executable capability objects and their planner metadata.


BACKGROUND SYSTEMS:

Runtime V2 capability objects
→ are stored inside the global `capabilities` dictionary.

Planner
→ receives only capabilities with an explicit target through planner_capabilities().

Capability metadata
→ purpose, limitations, and examples are stored alongside each capability object.


ROLE IN PROJECT:

capability_registry_v2.py is Ruby's Runtime V2 capability registry.

It serves two related purposes:

1. Capability lookup
   → stores and retrieves actual capability objects that can be executed.

2. Planner capability description
   → exposes structured capability metadata to LLMPlanner.

The registry is organized primarily by:

intent
    ↓
target
    ↓
capability object + metadata

This allows Ruby's planner to select from registered intent/target combinations and allows execution components to retrieve the corresponding capability object.

46
***

47. FILE: search.py
PATH: modules/capabilities/browser/search.py

WORKFLOW:

BrowserSearchCapability
→ Extends the base Capability class.
→ Represents the browser-search capability used for:
  - Google searches
  - YouTube searches
  - ChatGPT queries

→ Coordinates browser navigation, UI element discovery,
  task construction, browser observation, interpretation,
  and decision making.


INITIALIZATION:

BrowserSearchCapability.__init__()

→ Creates the components required by the capability.

self.tasks = TaskBuilder()
→ Used to construct executable browser tasks.

self.ui = UIAgent()
→ Used to locate UI elements inside Firefox.

self.navigator = BrowserNavigationAgent()
→ Used to navigate Firefox to the required website.

self.observer = BrowserObserver()
→ Used to observe the current browser state.

self.interpreter = BrowserInterpreter()
→ Converts browser observations into interpreted state.

self.decision_engine = DecisionEngine()
→ Determines what should happen after an interpreted observation.


PREPARATION:

prepare(step, mission)

→ Receives the current plan step and mission.

→ Reads:
  step.query

→ Stores the query inside mission context:

mission.context.set(
    "search_query",
    step.query
)

→ This makes the search query available through the mission's
  shared context.


PLAN BUILDING:

build_plan(step, mission)

→ Reads:

query = step.query
target = step.target

→ Prints the browser query for debugging.

→ Determines which website must be opened from step.target.


TARGET: search_google

→ Calls:

self.navigator.open_google()

→ BrowserNavigationAgent is responsible for navigating to Google.


TARGET: search_youtube

→ Calls:

self.navigator.open_youtube()

→ BrowserNavigationAgent is responsible for navigating to YouTube.


TARGET: ask_chatgpt

→ Calls:

self.navigator.open_chatgpt()

→ BrowserNavigationAgent is responsible for navigating to ChatGPT.


UNKNOWN TARGET:

→ Prints:

Unknown browser target: <target>

→ Returns None.

→ No Plan is created.


WEBSITE WAIT:

→ After opening the selected website:

time.sleep(2)

→ Gives the website time to load before UI discovery begins.


UI ELEMENT DISCOVERY:

After the website is opened, the capability searches for the
appropriate text input using UIAgent.find_best().


GOOGLE:

self.ui.find_best(
    app="Firefox",
    role="text_input",
    text="search"
)

→ Searches Firefox accessibility/UI information for a search
  text input.


YOUTUBE:

self.ui.find_best(
    app="Firefox",
    role="text_input",
    text="search"
)

→ Searches for YouTube's search input.


CHATGPT:

First attempt:

self.ui.find_best(
    app="Firefox",
    role="entry",
    text="Chat with ChatGPT"
)

→ Looks for the specific ChatGPT entry field.

If not found:

self.ui.find_best(
    app="Firefox",
    role="entry"
)

→ Falls back to any entry element.

If still not found:

self.ui.find_best(
    app="Firefox",
    role="text_input"
)

→ Falls back again to a generic text input.


TEXTBOX FAILURE:

If:

textbox is None

→ build_plan() returns None.

→ No browser task or Plan is produced.


TASK CREATION:

If a textbox is found:

task = self.tasks.search(
    textbox,
    query
)

→ TaskBuilder.search() receives:
  - the discovered UI textbox
  - the user's query

→ It returns a task containing an action_queue.

→ The capability prints every action currently inside:

task.action_queue


GOAL CREATION:

The browser target is mapped to a readable plan goal:

search_google
→ "Search Google"

search_youtube
→ "Search YouTube"

ask_chatgpt
→ "Ask ChatGPT"

Unknown/default
→ "Browser Action"


PLAN CREATION:

plan = Plan(
    goal=goal_map.get(
        target,
        "Browser Action"
    )
)

→ Creates a Plan representing the browser operation.

Then:

plan.add_task(task)

→ Adds the TaskBuilder-generated search task to the Plan.

Finally:

return plan

→ Returns the completed browser Plan.


OBSERVATION:

observe()

→ Calls:

self.observer.observe()

→ BrowserObserver collects the current browser state.

→ The resulting observation is returned to the caller.


INTERPRETATION:

interpret(observation)

→ Sends the browser observation to:

self.interpreter.interpret(
    observation
)

→ BrowserInterpreter converts the raw browser observation
  into an interpreted representation.

→ Returns that interpretation.


DECISION:

decide(interpretation, mission)

→ Sends both the mission and interpreted browser state to:

self.decision_engine.decide(
    mission,
    interpretation
)

→ DecisionEngine determines the next decision.

→ Returns that decision.


RESULT APPLICATION:

apply_result(mission, decision)

→ Extracts information from the decision.

→ Returns:

{
    "action": decision.action,
    "reason": decision.reason
}

→ The mission argument is accepted but is not directly modified
  inside this function.


CLEANUP:

cleanup(mission)

→ Currently contains only:

pass

→ No cleanup operation is currently performed.


FUNCTIONS:

__init__()
→ Creates TaskBuilder, UIAgent, BrowserNavigationAgent,
  BrowserObserver, BrowserInterpreter, and DecisionEngine.

prepare(step, mission)
→ Stores step.query in mission.context as "search_query".

build_plan(step, mission)
→ Opens the requested browser website.
→ Locates its input field.
→ Builds a search task.
→ Creates a Plan.
→ Adds the task to the Plan.
→ Returns the Plan.

observe()
→ Gets the current browser observation through BrowserObserver.

apply_result(mission, decision)
→ Converts a decision into an action/reason result dictionary.

cleanup(mission)
→ Currently performs no operation.

interpret(observation)
→ Converts BrowserObserver output using BrowserInterpreter.

decide(interpretation, mission)
→ Uses DecisionEngine to determine the next decision.


CONNECTIONS:

step.query
→ prepare()
→ mission.context["search_query"]

step.target
→ build_plan()
→ BrowserNavigationAgent
→ Google / YouTube / ChatGPT

BrowserNavigationAgent
→ Opens/navigates to the requested website.

UIAgent
→ Finds the website's input field inside Firefox.

UIAgent textbox + step.query
→ TaskBuilder.search()
→ browser task
→ task.action_queue

browser task
→ Plan.add_task()
→ returned Plan

BrowserObserver
→ observe()
→ browser observation

browser observation
→ BrowserInterpreter
→ interpretation

interpretation + mission
→ DecisionEngine
→ decision

decision
→ apply_result()
→ action + reason


BACKGROUND SYSTEMS:

No independent background loop, thread, scheduler,
or asynchronous worker is created in this file.

The file performs a blocking:

time.sleep(2)

after website navigation before searching for the UI textbox.


ROLE IN PROJECT:

BrowserSearchCapability is a Runtime V2 browser capability
implementation.

It connects the capability system to the browser execution stack.

Its main responsibility is to transform a browser-oriented step
into an executable Plan by coordinating:

BrowserNavigationAgent
→ website navigation

UIAgent
→ UI element discovery

TaskBuilder
→ browser task/action construction

Plan
→ task packaging

BrowserObserver
→ browser-state observation

BrowserInterpreter
→ observation interpretation

DecisionEngine
→ next-action decision making

The capability therefore acts as an orchestration layer between
a browser search request and Ruby's browser/UI execution and
feedback components.

47
***

48. FILE: plan.py
PATH: core/plan.py

WORKFLOW:

Plan
→ Represents a collection of executable tasks associated with a single goal.
→ Stores the goal, task list, and current plan status.


INITIALIZATION:

Plan.__init__(goal="")

→ Receives an optional goal.

→ Stores the goal:

self.goal = goal

→ Creates an empty task list:

self.tasks = []

→ Sets the initial status:

self.status = "created"


TASK ADDITION:

add_task(task)

→ Receives a Task object.

→ Appends the task to:

self.tasks

→ The task becomes part of the Plan's task collection.


PLAN START:

started()

→ Changes the Plan status from its current state to:

"running"

→ Indicates that execution of the Plan has started.


PLAN COMPLETION:

finished()

→ Changes the Plan status to:

"completed"

→ Indicates that execution of the Plan has finished.


FUNCTIONS:

__init__(goal="")
→ Initializes the Plan with a goal, empty task list, and "created" status.

add_task(task)
→ Adds a task to the Plan's task list.

started()
→ Changes the Plan status to "running".

finished()
→ Changes the Plan status to "completed".


CONNECTIONS:

BrowserSearchCapability.build_plan()
→ Creates Plan(goal)
→ plan.add_task(task)
→ Plan stores the generated browser task.

Plan
→ self.tasks
→ Collection of tasks belonging to the goal.

Plan
→ self.status
→ Tracks:
  "created"
  "running"
  "completed"


ROLE IN PROJECT:

Plan is a lightweight container for representing an executable
goal and its associated tasks.

It is used by higher-level planning/capability code to package
one or more Task objects together with a goal and execution status.

48
***

49. FILE: task.py
PATH: core/task.py

WORKFLOW:

Task
→ Represents one executable task inside a Plan.
→ Stores the task name, associated capability, action queue,
  and execution parameters.


INITIALIZATION:

Task.__init__(
    name,
    capability=None,
    action_queue=None,
    parameters=None
)

→ Receives the task's name.

→ Stores it in:

self.name

→ Receives an optional capability.

→ Stores it in:

self.capability

→ Receives an optional action queue.

→ Stores it in:

self.action_queue

→ Receives optional parameters.

→ If parameters are provided, they are stored directly.

→ If parameters is None, an empty dictionary is created:

self.parameters = {}


OBJECT REPRESENTATION:

__repr__()

→ Creates a readable string representation of the Task object.

→ Includes:

name
capability
parameters

→ The returned representation has the form:

Task(
    name=<name>,
    capability=<capability>,
    parameters=<parameters>
)


FUNCTIONS:

__init__(
    name,
    capability=None,
    action_queue=None,
    parameters=None
)
→ Initializes a Task object and stores its execution-related data.

__repr__()
→ Returns a readable representation of the Task.


CONNECTIONS:

Plan.add_task(task)
→ Stores Task objects inside Plan.tasks.

TaskBuilder
→ Can construct task objects containing an action_queue.

Task
→ Stores:
  name
  capability
  action_queue
  parameters


ROLE IN PROJECT:

Task is the basic task data structure used by the planning layer.

A Plan contains Task objects, while individual task objects store
the information required for the corresponding execution step.

In the browser-search flow:

BrowserSearchCapability
→ TaskBuilder.search()
→ Task
→ Plan.add_task()
→ Plan.tasks

49
***

50. FILE: task_builder.py
PATH: core/task_builder.py

WORKFLOW:

TaskBuilder
→ Provides higher-level methods for constructing Task objects.
→ Delegates the actual action construction to ActionBuilder.
→ Wraps the generated action queue inside a Task.


INITIALIZATION:

TaskBuilder.__init__()

→ Creates:

self.actions = ActionBuilder()

→ ActionBuilder becomes the underlying action-construction
  component used by all TaskBuilder methods.


TEXT INPUT:

text_input(textbox, text)

→ Calls:

self.actions.text_input(
    textbox,
    text
)

→ ActionBuilder creates the action queue required to enter text
  into the specified textbox.

→ The returned queue is wrapped inside:

Task(
    name="Text Input",
    action_queue=queue
)

→ Returns the Task.


CLICK:

click(element)

→ Calls:

self.actions.click(element)

→ The resulting action queue is wrapped in:

Task(
    name="Click",
    action_queue=...
)

→ Returns the Task.


TYPE:

type(text)

→ Calls:

self.actions.type(text)

→ Wraps the returned action queue in:

Task(
    name="Type",
    action_queue=...
)

→ Returns the Task.


PRESS:

press(key)

→ Calls:

self.actions.press(key)

→ Wraps the returned action queue in:

Task(
    name="Press",
    action_queue=...
)

→ Returns the Task.


WAIT:

wait(seconds)

→ Calls:

self.actions.wait(seconds)

→ Wraps the returned action queue in:

Task(
    name="Wait",
    action_queue=...
)

→ Returns the Task.


HOVER:

hover(element)

→ Calls:

self.actions.hover(element)

→ Wraps the resulting action queue in:

Task(
    name="Hover",
    action_queue=...
)

→ Returns the Task.


DOUBLE CLICK:

double_click(element)

→ Calls:

self.actions.double_click(element)

→ Wraps the resulting action queue in:

Task(
    name="Double Click",
    action_queue=...
)

→ Returns the Task.


RIGHT CLICK:

right_click(element)

→ Calls:

self.actions.right_click(element)

→ Wraps the resulting action queue in:

Task(
    name="Right Click",
    action_queue=...
)

→ Returns the Task.


SEARCH:

search(textbox, query)

→ Calls:

self.actions.text_input(
    textbox,
    query
)

→ The resulting action queue is stored in:

queue

→ Creates a Task with:

name = "Search"

action_queue = queue

parameters = {
    "query": query
}

→ Returns the Task.

→ This is the method directly used by:

BrowserSearchCapability.build_plan()

BrowserSearchCapability
→ self.tasks.search(textbox, query)
→ TaskBuilder.search()
→ ActionBuilder.text_input()
→ action queue
→ Task(name="Search", ...)
→ Plan.add_task(task)


FUNCTIONS:

__init__()
→ Creates the internal ActionBuilder.

text_input(textbox, text)
→ Builds a text-input action queue and wraps it in a Task.

click(element)
→ Builds a click action queue and wraps it in a Task.

type(text)
→ Builds a typing action queue and wraps it in a Task.

press(key)
→ Builds a key-press action queue and wraps it in a Task.

wait(seconds)
→ Builds a waiting action queue and wraps it in a Task.

hover(element)
→ Builds a hover action queue and wraps it in a Task.

double_click(element)
→ Builds a double-click action queue and wraps it in a Task.

right_click(element)
→ Builds a right-click action queue and wraps it in a Task.

search(textbox, query)
→ Builds a text-input action queue for the query and wraps it
  in a Search Task containing the query as a parameter.


CONNECTIONS:

TaskBuilder
→ creates/uses ActionBuilder

ActionBuilder
→ produces action queues

action queue
→ stored inside Task.action_queue

TaskBuilder
→ produces Task objects

BrowserSearchCapability
→ uses TaskBuilder.search()

TaskBuilder.search()
→ ActionBuilder.text_input()
→ Task(name="Search", action_queue, parameters)
→ BrowserSearchCapability
→ Plan.add_task()


ROLE IN PROJECT:

TaskBuilder is the bridge between high-level task construction
and low-level action construction.

It does not directly perform the UI actions shown here.

Instead:

High-level operation
→ TaskBuilder
→ ActionBuilder
→ action queue
→ Task

The resulting Task can then be placed inside a Plan for later
execution.

50
***

51. FILE: action_builder.py
PATH: core/action_builder.py

WORKFLOW:

ActionBuilder
→ Constructs low-level Action objects.
→ Places those Action objects into an ActionQueue.
→ Returns the completed ActionQueue to TaskBuilder.


TEXT INPUT:

text_input(textbox, text)

→ Creates a new ActionQueue.

→ Adds a "click" Action targeting the supplied textbox.

→ Adds a "hotkey" Action with:
  keys = ["ctrl", "a"]

→ This represents selecting all existing text.

→ Adds a "type" Action containing the supplied text.

→ Adds a "wait" Action with:
  seconds = 0.5

→ Adds a "press" Action with:
  key = "enter"

→ Returns the completed ActionQueue.

Execution sequence represented by the queue:

click textbox
→ ctrl + a
→ type text
→ wait 0.5 seconds
→ press Enter


CLICK:

click(element)

→ Creates an ActionQueue.

→ Adds one Action:

action = "click"
target = element

→ Returns the queue.


CLICK AND TYPE:

click_and_type(element, text)

→ Creates an ActionQueue.

→ Adds a click Action targeting the element.

→ Adds a type Action containing the supplied text.

→ Returns the queue.

Execution sequence:

click element
→ type text


TYPE:

type(text)

→ Creates an ActionQueue.

→ Adds one Action:

action = "type"
text = text

→ Returns the queue.


PRESS:

press(key)

→ Creates an ActionQueue.

→ Adds one Action:

action = "press"
key = key

→ Returns the queue.


WAIT:

wait(seconds)

→ Creates an ActionQueue.

→ Adds one Action:

action = "wait"
seconds = seconds

→ Returns the queue.


HOVER:

hover(element)

→ Creates an ActionQueue.

→ Adds one Action:

action = "hover"
target = element

→ Returns the queue.


DOUBLE CLICK:

double_click(element)

→ Creates an ActionQueue.

→ Adds one Action:

action = "double_click"
target = element

→ Returns the queue.


RIGHT CLICK:

right_click(element)

→ Creates an ActionQueue.

→ Adds one Action:

action = "right_click"
target = element

→ Returns the queue.


FUNCTIONS:

text_input(textbox, text)
→ Builds a complete click → select-all → type → wait → enter
  action sequence.

click(element)
→ Builds a single click action.

click_and_type(element, text)
→ Builds a click followed by typing.

type(text)
→ Builds a single type action.

press(key)
→ Builds a single key-press action.

wait(seconds)
→ Builds a single wait action.

hover(element)
→ Builds a single hover action.

double_click(element)
→ Builds a single double-click action.

right_click(element)
→ Builds a single right-click action.


CONNECTIONS:

TaskBuilder
→ ActionBuilder
→ ActionQueue
→ Action objects

BrowserSearchCapability.search()
→ TaskBuilder.search()
→ ActionBuilder.text_input()
→ ActionQueue containing:
   click
   hotkey
   type
   wait
   press
→ Task.action_queue
→ Plan


ACTION REPRESENTATION:

ActionBuilder does not execute the actions itself.

It constructs Action objects and places them into an
ActionQueue.

The resulting queue is returned to the caller for later
execution.


ROLE IN PROJECT:

ActionBuilder is the low-level action construction layer.

It converts operations such as:

"search"
"click"
"type"
"press"
"wait"
"hover"

into ordered Action objects inside an ActionQueue.

The file therefore sits below TaskBuilder:

TaskBuilder
→ ActionBuilder
→ ActionQueue
→ Action

51
***

52. FILE: action.py
PATH: core/action.py

WORKFLOW:

Action
→ Represents one low-level executable action.
→ Stores the action type and all possible parameters associated
  with that action.


INITIALIZATION:

Action.__init__(
    action,
    target=None,
    text=None,
    key=None,
    keys=None,
    seconds=None,
    amount=None
)

→ Receives the action type.

→ Stores it in:

self.action

→ Stores an optional target:

self.target

→ Stores optional text:

self.text

→ Stores an optional single key:

self.key

→ Stores optional multiple keys:

self.keys

→ Stores an optional duration:

self.seconds

→ Stores an optional amount:

self.amount


ACTION PARAMETERS:

action
→ Identifies the operation represented by the Action.

target
→ Stores the UI element or other target associated with an action.

text
→ Stores text associated with an action such as typing.

key
→ Stores a single key such as "enter".

keys
→ Stores multiple keys such as ["ctrl", "a"].

seconds
→ Stores a time duration for wait actions.

amount
→ Stores an amount associated with an action when provided.


OBJECT REPRESENTATION:

__repr__()

→ Produces a readable representation of the Action.

→ Includes all stored fields:

action
target
text
key
keys
seconds
amount

→ The representation has the form:

Action(
    action=<action>,
    target=<target>,
    text=<text>,
    key=<key>,
    keys=<keys>,
    seconds=<seconds>,
    amount=<amount>
)


FUNCTIONS:

__init__(
    action,
    target=None,
    text=None,
    key=None,
    keys=None,
    seconds=None,
    amount=None
)
→ Initializes an Action and stores its operation and optional parameters.

__repr__()
→ Returns a readable representation of the Action object.


CONNECTIONS:

ActionBuilder
→ Creates Action objects.

Examples:

Action(
    action="click",
    target=textbox
)

Action(
    action="hotkey",
    keys=["ctrl", "a"]
)

Action(
    action="type",
    text=text
)

Action(
    action="wait",
    seconds=0.5
)

Action(
    action="press",
    key="enter"
)

Action
→ Added to ActionQueue
→ ActionQueue represents an ordered collection of Actions.


ROLE IN PROJECT:

Action is the lowest-level data representation in this
TaskBuilder → ActionBuilder chain.

The hierarchy established by the files examined so far is:

BrowserSearchCapability
→ TaskBuilder
→ ActionBuilder
→ ActionQueue
→ Action

Action itself does not execute anything.

It only stores the operation and its associated parameters so that
the resulting Action can be placed into an ActionQueue and handled
by the execution layer.

52
***

53. FILE: action_queue.py
PATH: core/action_queue.py

WORKFLOW:

ActionQueue
→ Represents an ordered collection of Action objects.
→ Provides operations for adding, clearing, counting, and iterating
  through actions.


INITIALIZATION:

ActionQueue.__init__()

→ Creates an empty list:

self.actions = []

→ This list stores the Action objects in insertion order.


ADDING AN ACTION:

add(action)

→ Receives an Action object.

→ Appends it to:

self.actions

→ The action is therefore added to the end of the queue.


CLEARING THE QUEUE:

clear()

→ Calls:

self.actions.clear()

→ Removes all currently stored actions from the queue.


QUEUE LENGTH:

__len__()

→ Returns:

len(self.actions)

→ Allows the number of actions in the queue to be obtained
  directly from the ActionQueue object.


ITERATION:

__iter__()

→ Returns:

iter(self.actions)

→ Allows the ActionQueue to be iterated through directly.

For example, code using the queue can iterate over its stored
actions without directly accessing the internal list.


FUNCTIONS:

__init__()
→ Initializes an empty action list.

add(action)
→ Adds an Action to the end of the queue.

clear()
→ Removes all actions from the queue.

__len__()
→ Returns the number of actions currently stored.

__iter__()
→ Returns an iterator over the stored actions.


CONNECTIONS:

ActionBuilder
→ Creates Action objects
→ Creates ActionQueue
→ queue.add(Action(...))
→ ActionQueue.actions

TaskBuilder
→ Receives the ActionQueue from ActionBuilder
→ Stores it in Task.action_queue

BrowserSearchCapability
→ TaskBuilder.search()
→ ActionBuilder.text_input()
→ ActionQueue
→ Task


ACTION FLOW:

BrowserSearchCapability
→ TaskBuilder
→ ActionBuilder
→ ActionQueue
→ Action objects

ActionQueue
→ Stores the ordered sequence of low-level actions.


ROLE IN PROJECT:

ActionQueue is the ordered container between ActionBuilder and
the Task execution layer.

It does not create or execute actions itself.

Its responsibility is to maintain the sequence of Action objects
that make up a Task's action sequence.

53
***

54. FILE: base.py
PATH: modules/capabilities/base.py

WORKFLOW:

Capability
→ Defines the base interface used by capability implementations.
→ Provides the common lifecycle methods that a concrete capability
  can implement or override.


PREPARATION:

prepare(step, mission)

→ Receives:
  step
  mission

→ The base implementation performs no operation.

→ Contains only:

pass

→ Concrete capabilities can override this method.

In BrowserSearchCapability:

Capability.prepare()
→ overridden by BrowserSearchCapability.prepare()


PLAN BUILDING:

build_plan(step, mission)

→ Receives:
  step
  mission

→ The base implementation raises:

NotImplementedError

→ Therefore, a concrete capability is expected to provide its own
  plan-building implementation.

In BrowserSearchCapability:

Capability.build_plan()
→ overridden by BrowserSearchCapability.build_plan()


EXECUTION:

execute(task, mission)

→ Receives:
  task
  mission

→ The base implementation raises:

NotImplementedError

→ No concrete execution implementation is provided by this base
  class.


OBSERVATION:

observe()

→ The base implementation returns:

None

→ A concrete capability can override this method to provide
  observation functionality.

BrowserSearchCapability overrides this with:

self.observer.observe()


INTERPRETATION:

interpret(observation)

→ Receives an observation.

→ The base implementation simply returns the observation unchanged.

observation
→ interpret()
→ same observation


DECISION:

decide(interpretation, mission)

→ Receives:
  interpretation
  mission

→ The base implementation returns the interpretation unchanged.

interpretation
→ decide()
→ same interpretation


RESULT APPLICATION:

apply_result(mission, interpretation)

→ Receives:
  mission
  interpretation

→ The base implementation returns the interpretation unchanged.


CLEANUP:

cleanup(mission)

→ Receives the mission.

→ The base implementation performs no operation.

→ Contains:

pass

→ Concrete capabilities can override this method.


CAPABILITY LIFECYCLE REPRESENTED BY THE BASE CLASS:

prepare
→ build_plan
→ execute
→ observe
→ interpret
→ decide
→ apply_result
→ cleanup

The base class provides the interface for these stages, while
individual capability classes can implement the stages they need.


FUNCTIONS:

prepare(step, mission)
→ Base preparation hook; currently does nothing.

build_plan(step, mission)
→ Required planning hook; base implementation raises
  NotImplementedError.

execute(task, mission)
→ Required execution hook; base implementation raises
  NotImplementedError.

observe()
→ Base observation hook; returns None.

interpret(observation)
→ Returns the observation unchanged.

decide(interpretation, mission)
→ Returns the interpretation unchanged.

apply_result(mission, interpretation)
→ Returns the interpretation unchanged.

cleanup(mission)
→ Base cleanup hook; currently does nothing.


CONNECTIONS:

BrowserSearchCapability
→ inherits from Capability

BrowserSearchCapability.prepare()
→ overrides Capability.prepare()

BrowserSearchCapability.build_plan()
→ overrides Capability.build_plan()

BrowserSearchCapability.observe()
→ overrides Capability.observe()

BrowserSearchCapability.interpret()
→ overrides Capability.interpret()

BrowserSearchCapability.decide()
→ overrides Capability.decide()

BrowserSearchCapability.apply_result()
→ overrides Capability.apply_result()

BrowserSearchCapability.cleanup()
→ overrides Capability.cleanup()


ROLE IN PROJECT:

Capability is the base abstraction for the capability system.

It defines the lifecycle/interface expected from concrete
capabilities without implementing the browser-specific behavior.

The browser search capability therefore fits into the hierarchy:

Capability
    ↓
BrowserSearchCapability

Capability
→ defines the lifecycle methods

BrowserSearchCapability
→ supplies the browser-specific implementations.

54
***

55. FILE: browser_navigation_agent.py
PATH: modules/agents/browser_navigation_agent.py

WORKFLOW:

BrowserNavigationAgent
→ Handles Firefox preparation and navigation to specific websites.
→ Currently provides navigation for:
  - Google
  - YouTube
  - ChatGPT

→ It also updates Ruby's world state after navigation.


BROWSER PREPARATION:

_prepare_browser()

→ Prints that Firefox is being opened/focused.

→ Calls:

open_firefox()

→ This comes from the application automation layer and handles
  opening/focusing Firefox.

→ Waits 1 second.

→ Runs:

wmctrl -l -x

→ Retrieves the currently available windows and their window
  classes.

→ Prints the resulting window information.

→ Waits another 1 second.

→ This preparation step is called before each supported website
  navigation.


OPEN GOOGLE:

open_google()

→ Calls:

self._prepare_browser()

→ Firefox is opened/focused and the current window information
  is collected.

→ Prints that navigation to Google is beginning.

→ Uses:

pyautogui.hotkey("ctrl", "l")

→ Focuses Firefox's address bar.

→ Waits 0.5 seconds.

→ Uses pyautogui.write() to enter:

https://www.google.com

→ Presses Enter.

→ Waits 3 seconds for navigation.

→ Updates world state:

active_app
→ "firefox"

current_website
→ "google"


OPEN YOUTUBE:

open_youtube()

→ Calls:

self._prepare_browser()

→ Checks the current Firefox windows using:

wmctrl -l -x

→ Splits the command output into individual lines.

→ Selects lines containing:

"Navigator.firefox_firefox"

→ These are treated as Firefox windows.

→ If a Firefox window exists:

→ Gets the first Firefox window title and converts it to lowercase.

→ Checks whether:

"youtube"

is contained in the title.

IF ALREADY ON YOUTUBE:

→ Prints that Firefox is already on YouTube.

→ Updates:

active_app
→ "firefox"

current_website
→ "youtube"

→ Returns without navigating again.


IF NOT ALREADY ON YOUTUBE:

→ Prints that navigation to YouTube is beginning.

→ Focuses the Firefox address bar with:

pyautogui.hotkey(
    "ctrl",
    "l"
)

→ Waits 0.5 seconds.

→ Types:

https://www.youtube.com

→ Presses Enter.

→ Waits 3 seconds.

→ Updates:

active_app
→ "firefox"

current_website
→ "youtube"


OPEN CHATGPT:

open_chatgpt()

→ Calls:

self._prepare_browser()

→ Prints that navigation to ChatGPT is beginning.

→ Focuses the Firefox address bar:

pyautogui.hotkey(
    "ctrl",
    "l"
)

→ Waits 0.5 seconds.

→ Types:

https://chatgpt.com

→ Presses Enter.

→ Waits 3 seconds.

→ Updates:

active_app
→ "firefox"

current_website
→ "chatgpt"


FUNCTIONS:

_prepare_browser()
→ Opens/focuses Firefox.
→ Queries the current windows using wmctrl.
→ Prints the available window information.
→ Waits between preparation steps.

open_google()
→ Prepares Firefox.
→ Navigates to Google.
→ Updates active_app and current_website.

open_youtube()
→ Prepares Firefox.
→ Checks whether Firefox is already displaying YouTube.
→ If it is, only updates world state.
→ Otherwise navigates to YouTube.
→ Updates active_app and current_website.

open_chatgpt()
→ Prepares Firefox.
→ Navigates to ChatGPT.
→ Updates active_app and current_website.


CONNECTIONS:

BrowserSearchCapability
→ BrowserNavigationAgent
→ open_google()
   OR
   open_youtube()
   OR
   open_chatgpt()

BrowserNavigationAgent
→ modules.automation.apps.open_firefox
→ Firefox preparation/focus

BrowserNavigationAgent
→ wmctrl
→ current window information

BrowserNavigationAgent
→ pyautogui
→ address-bar interaction and URL navigation

BrowserNavigationAgent
→ core.world_state.update_state
→ updates:
   active_app
   current_website


NAVIGATION FLOW:

BrowserSearchCapability
→ navigator.open_google()
→ _prepare_browser()
→ open/focus Firefox
→ focus address bar
→ type Google URL
→ press Enter
→ wait
→ update world state


BrowserSearchCapability
→ navigator.open_youtube()
→ _prepare_browser()
→ inspect Firefox windows
→ determine whether YouTube is already open
→ either return with state update
   OR
→ navigate to YouTube
→ update world state


BrowserSearchCapability
→ navigator.open_chatgpt()
→ _prepare_browser()
→ focus address bar
→ type ChatGPT URL
→ press Enter
→ wait
→ update world state


BACKGROUND SYSTEMS:

No background thread, async loop, or scheduler is created
inside this file.

The operations are synchronous and contain explicit time.sleep()
delays while Firefox and webpages are being prepared.


ROLE IN PROJECT:

BrowserNavigationAgent is the browser navigation layer used by
BrowserSearchCapability.

Its responsibility is specifically website navigation and Firefox
preparation.

It sits between the capability layer and lower-level desktop/browser
automation:

BrowserSearchCapability
→ BrowserNavigationAgent
→ open_firefox / wmctrl / pyautogui
→ Firefox

It also communicates navigation results to Ruby's world-state
system:

BrowserNavigationAgent
→ update_state()
→ active_app / current_website

55
***

56. FILE: world_state.py
PATH: core/world_state.py

WORKFLOW:

World State
→ Maintains Ruby's persistent representation of the current
  application, browser, workspace, task, and screen state.

→ The state is stored in:

data/world_state.json


DEFAULT STATE:

default_state()

→ Creates and returns a dictionary containing the initial state.

Application State:
→ active_app
→ active_window

Browser State:
→ current_website
→ current_url
→ current_page

Workspace:
→ working_directory

Task History:
→ last_goal
→ last_task
→ last_action
→ last_result
→ last_search

Screen:
→ screen_context

→ All fields initially have a value of None.


LOADING STATE:

load_state()

→ Checks whether:

data/world_state.json

exists.

IF THE FILE DOES NOT EXIST:

→ Returns default_state().

IF THE FILE EXISTS:

→ Opens the JSON file.
→ Loads the stored state.

→ Creates a fresh default state.

→ Iterates through every field in the default state.

→ If a field is missing from the stored JSON, that field is added
  using its default value.

→ Returns the resulting state dictionary.


INVALID JSON:

→ If json.JSONDecodeError occurs:

→ Prints an invalid-JSON message.

→ Returns default_state().


FILE READ ERROR:

→ If an OSError occurs:

→ Prints the read error.

→ Returns default_state().


GLOBAL WORLD STATE:

world_state = load_state()

→ The module loads the persistent state when the module is imported.

→ The resulting dictionary is stored globally as:

world_state

→ Other functions in this file operate on this shared dictionary.


SAVING STATE:

save_state()

→ Ensures the directory containing STATE_FILE exists.

→ Uses:

os.makedirs(
    os.path.dirname(STATE_FILE),
    exist_ok=True
)

→ Opens:

data/world_state.json

→ Serializes the global world_state dictionary as formatted JSON.

→ Writes the updated state to disk.


UPDATING STATE:

update_state(key, value)

→ Receives a state key and a new value.

→ Checks whether the value is a dataclass.

IF VALUE IS A DATACLASS:

→ Converts it into a dictionary using:

asdict(value)

→ Stores the resulting value in:

world_state[key]

IF VALUE IS NOT A DATACLASS:

→ Stores the value directly.

→ Calls:

save_state()

→ Therefore every update is immediately persisted to
data/world_state.json.


READING STATE:

get_state()

→ Returns the current global:

world_state

→ No new file read occurs here.

→ It returns the state currently held in memory.


FUNCTIONS:

default_state()
→ Creates the complete default world-state dictionary.

load_state()
→ Loads world state from data/world_state.json.
→ Fills missing fields using default_state().
→ Falls back to default state for invalid JSON or file errors.

save_state()
→ Persists the global world_state dictionary to JSON.

update_state(key, value)
→ Updates one state field.
→ Converts dataclass values to dictionaries when necessary.
→ Immediately saves the updated state.

get_state()
→ Returns the current in-memory world_state dictionary.


CONNECTIONS:

BrowserNavigationAgent
→ update_state("active_app", "firefox")
→ world_state["active_app"]

BrowserNavigationAgent
→ update_state("current_website", "google")
→ world_state["current_website"]

BrowserNavigationAgent
→ update_state("current_website", "youtube")
→ world_state["current_website"]

BrowserNavigationAgent
→ update_state("current_website", "chatgpt")
→ world_state["current_website"]


SituationAgent
→ get_state()
→ reads the current world state.

The world state therefore provides information that other agents
can use to understand the current environment.


PERSISTENCE FLOW:

update_state()
→ modify global world_state
→ save_state()
→ data/world_state.json


READ FLOW:

data/world_state.json
→ load_state()
→ global world_state
→ get_state()
→ consuming agent


DATACLASS HANDLING:

update_state()
→ checks is_dataclass(value)

If true:
→ asdict(value)
→ dictionary stored in world_state

If false:
→ original value stored directly.


BACKGROUND SYSTEMS:

No background task, thread, scheduler, or asynchronous process
is created by this file.

State persistence occurs synchronously whenever update_state()
calls save_state().


ROLE IN PROJECT:

world_state.py provides Ruby's persistent world-state store.

It maintains information about:

application
→ active_app
→ active_window

browser
→ current_website
→ current_url
→ current_page

workspace
→ working_directory

task history
→ last_goal
→ last_task
→ last_action
→ last_result
→ last_search

screen
→ screen_context

It acts as a shared state source between components that update
the environment state and agents that need to read that state.

56
***

57. FILE: focus_state.py
PATH: core/focus_state.py

WORKFLOW:

Focus State
→ Maintains the currently focused UI element in memory.

→ The state is represented by a dictionary:

focus_state = {
    "focused_element": None
}


INITIALIZATION:

focus_state

→ Creates the global focus-state dictionary.

→ Initially:

focused_element
→ None


SETTING FOCUS:

set_focus(element)

→ Receives a UI element.

→ Stores it in:

focus_state["focused_element"]


READING FOCUS:

get_focus()

→ Reads:

focus_state["focused_element"]

→ Returns the currently stored focused element.


FUNCTIONS:

set_focus(element)
→ Sets the currently focused UI element.

get_focus()
→ Returns the currently focused UI element.


CONNECTIONS:

set_focus(element)
→ focus_state["focused_element"]

get_focus()
→ reads focus_state["focused_element"]

SituationAgent
→ get_focus()
→ obtains the current focused element.


STATE FLOW:

UI element becomes focused
→ set_focus(element)
→ global focus_state updated

Another component requests focus information
→ get_focus()
→ current focused element returned


BACKGROUND SYSTEMS:

No background process, thread, scheduler, file storage,
or asynchronous operation is present in this file.

The state exists only in the module's in-memory dictionary.


ROLE IN PROJECT:

focus_state.py provides a small shared state store for the
currently focused UI element.

It is separate from world_state.py.

world_state.py
→ stores broader application/browser/workspace/task/screen state.

focus_state.py
→ stores the currently focused UI element.

57
***

58. FILE: ui_agent.py
PATH: modules/agents/ui_agent.py

WORKFLOW:

UIAgent
→ Provides a higher-level interface for UI perception, UI element
  discovery, mouse interaction, keyboard interaction, and timing.

→ Internally combines:

PerceptionManager
→ observes and searches UI elements.

ReasoningAgent
→ selects the best matching UI element from observed elements.

Mouse/keyboard controllers
→ perform physical UI interactions.


INITIALIZATION:

UIAgent.__init__()

→ Creates:

self.perception = PerceptionManager()

→ Used for observing and finding UI elements.

self.reasoner = ReasoningAgent()

→ Used for selecting the best textbox or UI element from
  observed elements.


FIND TEXTBOX:

find_textbox(app)

→ Calls:

self.perception.observe(app)

→ Receives the observed UI elements.

→ Passes those elements to:

self.reasoner.find_best_textbox(elements)

→ Returns the selected textbox.


FIND BUTTONS:

find_buttons(app)

→ Calls:

self.perception.find(
    app,
    role="push button"
)

→ Returns UI elements identified as push buttons.


FIND LINKS:

find_links(app)

→ Calls:

self.perception.find(
    app,
    role="link"
)

→ Returns UI elements identified as links.


CLICK:

click(element)

→ First checks whether the element exists.

IF element is None:

→ Returns:

{
    "success": False,
    "error": "Element not found"
}


→ Otherwise retrieves:

element["bounds"]

IF bounds are missing:

→ Returns:

{
    "success": False,
    "error": "Element has no bounds"
}


→ Calculates the center of the element:

x = bounds["x"] + bounds["width"] // 2
y = bounds["y"] + bounds["height"] // 2

→ Moves the mouse to the center using:

move_mouse(x, y)

→ Performs:

left_click()

→ Returns:

{
    "success": True
}


FIND:

find(app, role=None, text=None)

→ Directly delegates UI searching to:

self.perception.find(
    app,
    role,
    text
)

→ Returns the resulting elements.


FIND BEST:

find_best(app, role=None, text=None)

→ Calls:

self.perception.observe(app)

→ Receives the current UI elements.

→ Passes them to:

self.reasoner.find_best_element(
    elements,
    role,
    text
)

→ Returns the element selected by ReasoningAgent.


CLICK AND TYPE:

click_and_type(element, text)

→ First calls:

self.click(element)

→ If clicking fails:

→ Immediately returns the failure result.

→ If clicking succeeds:

→ Calls:

type_text(text)

→ Returns:

{
    "success": True
}


TYPE:

type(text)

→ Calls:

type_text(text)

→ Returns:

{
    "success": True
}


PRESS:

press(key)

→ Calls:

press_key(key)

→ Returns:

{
    "success": True
}


SCROLL:

scroll(amount)

→ Calls:

scroll(amount)

→ Returns:

{
    "success": True
}


HOTKEY:

hotkey(keys)

→ Receives a collection of keys.

→ Calls:

keyboard_hotkey(*keys)

→ The keys are expanded as individual arguments.

→ Returns:

{
    "success": True
}


WAIT:

wait(seconds)

→ Calls:

time.sleep(seconds)

→ Returns:

{
    "success": True
}


DOUBLE CLICK:

double_click(element)

→ First calls:

self.click(element)

→ If the click fails:

→ Returns the failure result.

→ If successful:

→ Calls the imported mouse-controller:

double_click()

→ Returns:

{
    "success": True
}


RIGHT CLICK:

right_click(element)

→ First calls:

self.click(element)

→ If the click fails:

→ Returns the failure result.

→ If successful:

→ Calls:

right_click()

→ Returns:

{
    "success": True
}


HOVER:

hover(element)

→ Checks whether the element exists.

IF element is None:

→ Returns:

{
    "success": False
}


→ Otherwise obtains:

element["bounds"]

→ Calculates the center of the element.

→ Moves the mouse to that center using:

move_mouse(...)

→ Returns:

{
    "success": True
}


FUNCTIONS:

__init__()
→ Creates PerceptionManager and ReasoningAgent instances.

find_textbox(app)
→ Observes an application and asks ReasoningAgent to find the
  best textbox.

find_buttons(app)
→ Finds elements with role "push button".

find_links(app)
→ Finds elements with role "link".

click(element)
→ Calculates the center of a UI element and performs a left click.

find(app, role=None, text=None)
→ Delegates UI element searching to PerceptionManager.

find_best(app, role=None, text=None)
→ Observes the application and asks ReasoningAgent to select the
  best matching element.

click_and_type(element, text)
→ Clicks an element and then types text.

type(text)
→ Types text through the keyboard controller.

press(key)
→ Presses a keyboard key.

scroll(amount)
→ Scrolls by the specified amount.

hotkey(keys)
→ Sends a keyboard hotkey sequence.

wait(seconds)
→ Blocks for the specified number of seconds.

double_click(element)
→ Clicks the element and then performs a double click.

right_click(element)
→ Clicks the element and then performs a right click.

hover(element)
→ Moves the mouse to the center of the specified element.


CONNECTIONS:

BrowserSearchCapability
→ UIAgent.find_best()
→ PerceptionManager.observe()
→ ReasoningAgent.find_best_element()
→ selected textbox

BrowserSearchCapability
→ TaskBuilder.search(
     textbox,
     query
  )

→ The selected textbox is then passed into the task-building
  layer.


PERCEPTION FLOW:

UIAgent
→ PerceptionManager
→ UI observation
→ ReasoningAgent
→ best matching UI element


INTERACTION FLOW:

UIAgent
→ mouse_controller
→ physical mouse interaction

UIAgent
→ keyboard_controller
→ physical keyboard interaction


BROWSER SEARCH CONNECTION:

BrowserSearchCapability.build_plan()
→ self.ui.find_best(
     app="Firefox",
     role="text_input",
     text="search"
  )

→ UIAgent.find_best()
→ PerceptionManager.observe("Firefox")
→ ReasoningAgent.find_best_element()
→ textbox

For ChatGPT, the same find_best() mechanism is used with
different role/text parameters.


BACKGROUND SYSTEMS:

No background thread, scheduler, or asynchronous process is
created in this file.

wait() uses synchronous time.sleep().


ROLE IN PROJECT:

UIAgent is the higher-level UI interaction and element-selection
layer used by browser capabilities.

It connects perception and reasoning with low-level mouse and
keyboard automation:

PerceptionManager
→ observes UI

ReasoningAgent
→ selects the appropriate UI element

UIAgent
→ exposes a unified interface for the rest of Ruby

Mouse/Keyboard Controllers
→ perform the physical interaction

58
***

59. FILE: manager.py
PATH: modules/perception/manager.py

WORKFLOW:

PerceptionManager
→ Collects UI information from multiple perception sources.
→ Processes accessibility elements.
→ Collects OCR-based elements.
→ Combines the results through the fusion layer.
→ Provides filtered UI-element search functionality.


INTERACTIVE ROLES:

INTERACTIVE_ROLES
→ Defines the accessibility roles accepted by observe().

Included roles:

entry
push button
link
combo box
check box
toggle button
slider
radio button
menu item
list item
table cell


OBSERVE:

observe(app)

→ Finds the requested application using:

find_application(app)

→ If the application cannot be found:

→ Returns an empty list.


→ Finds the active document:

find_active_document(application)

→ Retrieves UI elements from that document:

get_ui_elements(active_document)


RAW UI ELEMENTS:

→ Prints every retrieved element's:

role
name

→ Creates an initially empty:

clean = []


ACCESSIBILITY FILTERING:

For each retrieved element:

→ Checks whether its role is contained in:

INTERACTIVE_ROLES

→ If the role is not interactive:

→ The element is skipped.


→ Retrieves:

element["bounds"]

→ If bounds are None:

→ The element is skipped.


→ If width <= 0:

→ The element is skipped.


→ If height <= 0:

→ The element is skipped.


UI ELEMENT CREATION:

For every accessibility element that passes the filters:

→ Calls:

create_ui_element(
    source="accessibility",
    name=element["name"],
    role=element["role"],
    bounds=element["bounds"],
    states=element["states"],
    node=element["node"],
    application=app,
    document=active_document
)

→ The resulting UI element is appended to:

clean


OCR PERCEPTION:

→ Calls:

observe_ocr()

→ Receives OCR-derived UI elements.

→ Adds them to the same collection:

clean.extend(ocr)


FUSION:

→ Calls:

merge(clean)

→ Combines the collected accessibility and OCR elements.

→ Returns the merged perception result.


OBSERVE PAGE:

observe_page(app)

→ Finds the requested application.

→ If the application cannot be found:

→ Returns an empty list.


→ Finds the active document.

→ Retrieves UI elements from the document.

→ Creates an initially empty:

clean = []


PAGE ELEMENT FILTERING:

For each retrieved element:

→ Gets its bounds.

→ Skips elements with no bounds.

→ Skips elements with width <= 0.

→ Skips elements with height <= 0.

→ Unlike observe(), this method does not filter by
  INTERACTIVE_ROLES.


UI ELEMENT CREATION:

→ Every remaining accessibility element is converted using:

create_ui_element(
    source="accessibility",
    ...
)

→ The created element is added to clean.


OCR:

→ Calls:

observe_ocr()

→ Adds the OCR elements to clean.


FUSION:

→ Calls:

merge(clean)

→ Returns the merged page perception result.


FIND:

find(app, role=None, text=None)

→ First calls:

self.observe(app)

→ Receives the merged UI-element collection.


ROLE FILTER:

If role is provided:

→ Keeps only elements where:

element["role"] == role


TEXT FILTER:

If text is provided:

→ Converts the search text to lowercase.

→ Keeps elements where the lowercase search text occurs
  inside:

element["name"].lower()


→ Returns the resulting filtered elements.


FUNCTIONS:

observe(app)
→ Finds an application.
→ Gets its active document.
→ Retrieves accessibility UI elements.
→ Keeps only interactive elements with valid bounds.
→ Converts them into UI elements.
→ Adds OCR-derived elements.
→ Merges the perception results.
→ Returns the merged elements.

observe_page(app)
→ Finds an application.
→ Gets its active document.
→ Retrieves accessibility UI elements.
→ Keeps elements with valid bounds.
→ Does not restrict elements to INTERACTIVE_ROLES.
→ Converts them into UI elements.
→ Adds OCR-derived elements.
→ Merges the results.
→ Returns the merged elements.

find(app, role=None, text=None)
→ Calls observe().
→ Optionally filters by role.
→ Optionally filters by text contained in the element name.
→ Returns the matching elements.


CONNECTIONS:

UIAgent
→ PerceptionManager.observe(app)
→ accessibility observation
→ OCR observation
→ fusion
→ merged UI elements

UIAgent
→ PerceptionManager.find(app, role, text)
→ observe(app)
→ role/text filtering
→ matching elements


ACCESSIBILITY FLOW:

PerceptionManager
→ find_application()
→ find_active_document()
→ get_ui_elements()
→ raw accessibility elements
→ interactive/bounds filtering
→ create_ui_element()
→ clean accessibility elements


OCR FLOW:

PerceptionManager
→ observe_ocr()
→ OCR-derived elements
→ clean


FUSION FLOW:

Accessibility elements
+
OCR elements
→ merge()
→ combined perception result


BROWSER SEARCH CONNECTION:

BrowserSearchCapability
→ UIAgent.find_best()
→ PerceptionManager.observe("Firefox")
→ accessibility + OCR perception
→ merge()
→ ReasoningAgent.find_best_element()
→ selected textbox


ROLE IN PROJECT:

PerceptionManager is the central UI perception coordinator used
by UIAgent.

It combines two perception sources:

Accessibility
→ structured UI elements from the active application's
  accessibility tree.

OCR
→ UI information obtained through OCR.

It then passes both sources through the fusion layer and exposes
the resulting UI representation to higher-level components.

Its position in the current flow is:

BrowserSearchCapability
→ UIAgent
→ PerceptionManager
→ Accessibility + OCR
→ Fusion
→ UI elements
→ ReasoningAgent

59
***

60. FILE: accessibility.py
PATH: modules/automation/accessibility.py

WORKFLOW:

This module provides the low-level accessibility-tree interface used by
PerceptionManager and other UI-related components.

It uses pyatspi to:

→ Access the desktop accessibility registry.
→ Discover applications.
→ Traverse accessibility trees.
→ Extract UI element information.
→ Search elements by role or name.
→ Identify editable entries.
→ Identify the active browser document.
→ Inspect an accessibility element at a screen coordinate.
→ Debug text matching inside an application's accessibility tree.


DESKTOP ACCESS:

get_desktop()

→ Calls:

pyatspi.Registry.getDesktop(0)

→ Returns the desktop accessibility object.


APPLICATION ENUMERATION:

list_applications()

→ Gets the desktop accessibility object.

→ Iterates through desktop applications.

→ Ignores empty application objects.

→ Collects each application's:

app.name

→ Returns a list of application names.


ACCESSIBILITY CHILD ENUMERATION:

list_children(accessible)

→ Iterates through the supplied accessibility object.

→ Keeps non-empty children.

→ Returns them as a Python list.


APPLICATION SEARCH:

find_application(name)

→ Gets the desktop accessibility object.

→ Converts the requested application name to lowercase.

→ Prints all currently visible application names.

→ Iterates through desktop applications.

→ Skips None entries.

→ Prints each application's name while checking it.

→ Performs a case-insensitive substring comparison:

requested name in application name

→ When a match is found:

→ Prints the selected application.
→ Returns the accessibility application object.

→ If no application matches:

→ Returns None.


ACCESSIBILITY TREE PRINTING:

print_tree(node, depth=0)

→ Recursively traverses an accessibility node.

→ If node is None:

→ Returns immediately.

→ Creates indentation based on depth.

→ Attempts to print:

node.name
node.getRoleName()

→ Exceptions while retrieving/displaying node information are ignored.

→ Iterates through the node's children.

→ Recursively calls print_tree() for every child.

→ This provides a textual representation of the accessibility tree.


UI ELEMENT EXTRACTION:

get_ui_elements(node, elements=None)

→ Recursively traverses an accessibility tree.

→ Creates a new list when elements is None.

→ If node is None:

→ Returns the current element list.


STATE EXTRACTION:

→ Attempts to obtain the node's accessibility state set:

node.getState()

→ Extracts all states using:

state_set.getStates()

→ Converts each state to a string.

→ If state retrieval fails:

→ Uses an empty state list.


BOUNDS EXTRACTION:

→ Attempts to query the node's component interface:

node.queryComponent()

→ Gets its screen-space extents using:

component.getExtents(
    pyatspi.XY_SCREEN
)

→ Stores:

x
y
width
height

→ If bounds cannot be obtained:

→ Sets bounds to None.


ELEMENT RECORD CREATION:

For every successfully processed node:

→ Adds a dictionary containing:

node
name
role
states
bounds

→ The dictionary is appended to the elements list.


CHILD TRAVERSAL:

→ Iterates through the node's children.

→ Recursively calls:

get_ui_elements(child, elements)

→ Continues until the accessibility subtree has been traversed.

→ Returns the complete collected element list.


ROLE FILTERING:

find_elements_by_role(elements, role)

→ Returns elements whose:

element["role"] == role


NAME FILTERING:

find_elements_by_name(elements, text)

→ Converts the search text to lowercase.

→ Returns elements where the search text is contained inside:

element["name"].lower()


FIRST ROLE MATCH:

find_first_role(elements, role)

→ Iterates through the supplied elements.

→ Returns the first element whose role matches.

→ Returns None when no matching element exists.


FIRST NAME MATCH:

find_first_name(elements, text)

→ Converts the requested text to lowercase.

→ Iterates through the elements.

→ Returns the first element whose name contains the text.

→ Returns None if no match exists.


ALL ROLE MATCHES:

find_all_role(elements, role)

→ Iterates through all supplied elements.

→ Collects every element whose role matches.

→ Returns the list of matches.


APPLICATION ROLE SEARCH:

find_by_role(application_name, role)

→ Finds the application using:

find_application(application_name)

→ If the application does not exist:

→ Returns [].

→ Otherwise retrieves the application's complete accessibility tree
  using:

get_ui_elements(app)

→ Filters the resulting elements by role.

→ Returns all matching elements.


EDITABLE ENTRY SEARCH:

find_first_editable_entry(application_name)

→ Searches the application for elements with role:

"entry"

→ For each entry:

→ Combines its states into one lowercase string.

→ Requires all of the following state indicators:

editable
enabled
visible
showing

→ Returns the first entry satisfying all conditions.

→ Returns None when no suitable entry is found.


BUTTON SEARCH:

find_all_buttons(application_name)

→ Calls:

find_by_role(
    application_name,
    "push button"
)

→ Returns all push-button elements.


LINK SEARCH:

find_all_links(application_name)

→ Calls:

find_by_role(
    application_name,
    "link"
)

→ Returns all link elements.


APPLICATION NAME SEARCH:

find_by_name(application_name, text)

→ Finds the application.

→ If it does not exist:

→ Returns [].

→ Retrieves all UI elements.

→ Passes them to:

find_elements_by_name()

→ Returns matching elements.


ACTIVE DOCUMENT DETECTION:

find_active_document(application)

→ Retrieves all accessibility elements from the application.

→ Creates a candidate list.

→ Only considers elements whose role is:

"document web"


DOCUMENT SCORING:

For every document candidate:

→ Starts with score = 0.

→ Joins its accessibility states into lowercase text.

→ If "showing" is present:

→ Adds 20 points.

→ If "focused" is present:

→ Adds 30 points.

→ If valid bounds exist:

→ Adds:

width // 100

→ Adds:

height // 100

→ Stores:

(score, element)

in the candidate list.


DOCUMENT FALLBACK:

→ If there are no "document web" candidates:

→ Returns the original application object.


DOCUMENT SELECTION:

→ Sorts candidates by score in descending order.

→ Prints the document scores and names.

→ Returns the accessibility node belonging to the highest-scoring
  document.

Therefore the active-document selection is based on:

visibility
+
focus
+
document size


POINT INSPECTION:

inspect_point(application, x, y)

→ Prints the requested screen coordinate.

→ Queries the application's component interface.

→ Calls:

component.getAccessibleAtPoint(
    x,
    y,
    pyatspi.XY_SCREEN
)

→ Receives the accessibility node at that screen position.

→ If no node is returned:

→ Prints that no element was found.
→ Returns None.

→ Otherwise prints:

name
role

→ Returns the accessibility node.

→ If an exception occurs:

→ Prints diagnostic information about the exception.
→ Returns None.

→ The function always prints its inspection footer using finally.


TEXT DEBUGGING:

debug_find_text(application, text)

→ Converts the requested text to lowercase and strips whitespace.

→ Retrieves all UI elements from the application.

→ Iterates through every element.

→ Compares the requested text against the element's name.

→ For matching elements, prints:

candidate index
name
role
bounds
states

→ Does not return the matching elements.

→ It is a diagnostic/debugging function.


FUNCTIONS:

get_desktop()
→ Returns the system accessibility desktop object.

list_applications()
→ Returns names of applications registered on the accessibility desktop.

list_children(accessible)
→ Returns the non-empty children of an accessibility object.

find_application(name)
→ Searches desktop applications by case-insensitive substring matching.

print_tree(node, depth=0)
→ Recursively prints an accessibility tree with node names and roles.

get_ui_elements(node, elements=None)
→ Recursively converts an accessibility tree into dictionaries containing
  node, name, role, states, and screen bounds.

find_elements_by_role(elements, role)
→ Returns every supplied element with the specified role.

find_elements_by_name(elements, text)
→ Returns every supplied element whose name contains the supplied text.

find_first_role(elements, role)
→ Returns the first element with the specified role.

find_first_name(elements, text)
→ Returns the first element whose name contains the supplied text.

find_all_role(elements, role)
→ Returns all elements with the specified role.

find_by_role(application_name, role)
→ Finds an application and returns all UI elements with the requested role.

find_first_editable_entry(application_name)
→ Returns the first entry that has editable, enabled, visible, and showing states.

find_all_buttons(application_name)
→ Returns all push-button elements in an application.

find_all_links(application_name)
→ Returns all link elements in an application.

find_by_name(application_name, text)
→ Finds an application and returns elements whose names contain the text.

find_active_document(application)
→ Selects the highest-scoring "document web" accessibility node.

inspect_point(application, x, y)
→ Uses accessibility coordinate lookup to identify the node at a screen point.

debug_find_text(application, text)
→ Prints detailed information about accessibility elements matching text.


CONNECTIONS:

PerceptionManager
→ find_application()
→ find_active_document()
→ get_ui_elements()
→ accessibility data
→ create_ui_element()
→ PerceptionManager perception pipeline


PerceptionManager.observe(app)
→ find_application(app)
→ find_active_document(application)
→ get_ui_elements(active_document)


PerceptionManager.observe_page(app)
→ find_application(app)
→ find_active_document(application)
→ get_ui_elements(active_document)


Other accessibility consumers can use:

find_by_role()
→ role-based application lookup

find_first_editable_entry()
→ editable text-entry discovery

find_all_buttons()
→ button discovery

find_all_links()
→ link discovery

find_by_name()
→ name-based UI discovery


BACKGROUND SYSTEMS:

pyatspi
→ Provides the accessibility interface used by this module.

Accessibility Registry
→ Provides access to the desktop and registered applications.

Accessibility Tree
→ Provides hierarchical application/UI information.

Component Interface
→ Provides screen-space bounds and coordinate-based element lookup.


ROLE IN PROJECT:

This is the low-level accessibility layer of Ruby's perception system.

Higher-level perception code does not directly perform the complete
pyatspi traversal itself. Instead, PerceptionManager delegates the
application lookup, active-document discovery, and accessibility-tree
extraction to this module.

The resulting flow is:

UIAgent
→ PerceptionManager
→ accessibility.py
→ pyatspi
→ application
→ active document
→ accessibility tree
→ UI element dictionaries
→ PerceptionManager
→ UIElement creation
→ OCR + fusion
→ higher-level UI reasoning

60
***

61. FILE: ui_element.py
PATH: modules/perception/ui_element.py

WORKFLOW:

create_ui_element(
    source,
    name,
    role,
    bounds,
    states=None,
    node=None,
    application=None,
    document=None
)

→ Receives information describing a perceived UI element.

→ Packages the supplied information into a dictionary.

→ Stores the perception source in:

"source"

→ Stores the element's displayed name in:

"name"

→ Stores the accessibility/UI role in:

"role"

→ Stores its screen-space geometry in:

"bounds"

→ Stores its accessibility states in:

"states"

→ Stores the original accessibility node in:

"node"

→ Stores the associated application in:

"application"

→ Stores the associated document in:

"document"

→ Returns the completed UI-element dictionary.


FUNCTIONS:

create_ui_element(...)
→ Creates and returns the standardized UI-element dictionary used by
the perception system.


CONNECTIONS:

modules/perception/manager.py
→ Calls create_ui_element()
→ Supplies accessibility-derived information
→ Receives a standardized UI-element dictionary


ACCESSIBILITY CONNECTION:

modules/automation/accessibility.py
→ get_ui_elements()
→ Produces raw accessibility element dictionaries

modules/perception/manager.py
→ Extracts name, role, bounds, states, node, application, and document

modules/perception/ui_element.py
→ create_ui_element()
→ Produces the normalized UI-element representation


OCR CONNECTION:

The source contains no OCR-specific logic.

The function is generic and accepts a "source" field, allowing the
caller to identify where the UI element originated.


FUSION CONNECTION:

PerceptionManager creates accessibility UI elements using this function.

OCR elements are also added to the perception collection.

The resulting collection is passed to:

modules/perception/fusion.py
→ merge()


ROLE IN PROJECT:

This file defines the standardized dictionary representation of a
perceived UI element.

It acts as a lightweight data-construction layer between the raw
perception sources and the higher-level perception/fusion system.

Current flow:

Accessibility data
→ PerceptionManager
→ create_ui_element()
→ standardized UI element

OCR data
→ PerceptionManager
→ perception collection

Accessibility + OCR
→ fusion.merge()
→ combined perception result

61
***

62. FILE: ocr_perception.py
PATH: modules/perception/ocr_perception.py

WORKFLOW:

This module provides OCR-based perception for an application window.

Its flow is:

Application
→ Find application window ID
→ Capture application window
→ Run OCR on captured image
→ Convert OCR boxes into UI elements
→ Return OCR UI elements


observe(application=None, document=None)

→ Receives an application and optionally a document.

→ If no application is supplied:

→ Returns [].


WINDOW IDENTIFICATION:

→ Calls:

get_application_window_id(application)

→ If the window lookup is unsuccessful:

→ Returns [].

→ Extracts:

window["window_id"]


WINDOW CAPTURE:

→ Calls:

capture_window_by_id(window_id)

→ Captures the identified application window.

→ If the capture result is missing or unsuccessful:

→ Returns [].


OCR PROCESSING:

→ Passes the captured image path to:

read_screen_boxes(
    result["path"]
)

→ Receives OCR bounding boxes.


OCR ELEMENT CREATION:

→ Creates an empty:

elements = []


→ Iterates through every OCR box.

→ Extracts:

box["text"]

→ Strips surrounding whitespace.

→ If the resulting text is empty:

→ Skips that OCR box.


→ For every non-empty OCR result, calls:

create_ui_element(
    source="ocr",
    name=text,
    role="text",
    bounds={
        "x": box["x"],
        "y": box["y"],
        "width": box["w"],
        "height": box["h"]
    },
    states=[],
    node=None,
    application=application,
    document=document
)


→ The generated UI element is appended to:

elements


RETURN:

→ Returns the complete list of OCR-derived UI elements.


FUNCTIONS:

observe(application=None, document=None)
→ Identifies the application's window.
→ Captures that window.
→ Runs OCR on the captured image.
→ Converts non-empty OCR results into standardized UI elements.
→ Returns the OCR elements.


CONNECTIONS:

PerceptionManager
→ observe_ocr()
→ ocr_perception.observe()
→ application window lookup
→ window capture
→ OCR
→ create_ui_element()
→ OCR UI elements


WINDOW CONNECTION:

ocr_perception.py
→ get_application_window_id()
→ modules/automation/window_controller.py

→ capture_window_by_id()
→ modules/vision/window_capture.py


OCR CONNECTION:

ocr_perception.py
→ read_screen_boxes()
→ modules/vision/ocr.py

→ OCR returns boxes containing text and geometry.


UI ELEMENT CONNECTION:

OCR result
→ create_ui_element()
→ standardized UI element

The generated element contains:

source = "ocr"
name = recognized text
role = "text"
bounds = OCR bounding box
states = []
node = None
application = supplied application
document = supplied document


FUSION CONNECTION:

PerceptionManager
→ collects accessibility UI elements
→ calls observe_ocr()
→ adds OCR UI elements to the same collection
→ passes the collection to fusion.merge()


ROLE IN PROJECT:

This file is the OCR perception layer of Ruby's UI perception system.

It converts visual text detected inside an application's window into
the same general UI-element representation used by the accessibility
perception path.

Current perception flow:

Accessibility
→ modules/automation/accessibility.py
→ PerceptionManager
→ create_ui_element()

OCR
→ window_controller
→ window_capture
→ vision/ocr.py
→ ocr_perception.py
→ create_ui_element()

Both sources
→ PerceptionManager
→ fusion.merge()
→ combined perception result

62
***

63. FILE: fusion.py
PATH: modules/perception/fusion.py

WORKFLOW:

merge(elements)

→ Receives a collection of perceived UI elements.

→ Creates an empty list:

merged = []

→ Creates an empty set:

seen = set()


ELEMENT PROCESSING:

For each element:

→ Creates a deduplication key using:

(
    element["role"],
    element["name"].lower()
)

→ The role and lowercase name together identify whether an equivalent
element has already been processed.


DUPLICATE DETECTION:

→ Checks whether the generated key exists in:

seen

→ If the key already exists:

→ Skips the current element.


NEW ELEMENT:

→ If the key has not been seen:

→ Adds the key to:

seen

→ Adds the element to:

merged


RETURN:

→ After all elements have been processed:

→ Returns the deduplicated list:

merged


FUNCTIONS:

merge(elements)
→ Removes duplicate perceived UI elements based on their role and
case-insensitive name.
→ Preserves the first occurrence of each unique role/name combination.
→ Returns the resulting list.


CONNECTIONS:

PerceptionManager
→ collects accessibility elements
→ collects OCR elements
→ passes both collections to:

merge(elements)

→ fusion.py
→ deduplicates the combined perception results
→ returns the merged collection


PERCEPTION FUSION FLOW:

Accessibility UI elements
+
OCR UI elements
↓
PerceptionManager
↓
merge()
↓
Deduplicated UI elements


DEDUPLICATION RULE:

Two elements are considered duplicates when both are equal after
normalization of the name:

role
+
lowercase(name)

For example:

("text", "Search")
and
("text", "search")

→ produce the same key and therefore only the first one is retained.

Elements with different roles or different names are treated as
different elements.


ROLE IN PROJECT:

This file is the final deduplication stage of the current perception
pipeline.

It does not perform accessibility inspection or OCR itself.

Its responsibility is to take the combined perception results and
remove repeated elements before they are returned to higher-level
components.

Current flow:

Accessibility
→ UI elements

OCR
→ UI elements

Accessibility + OCR
→ PerceptionManager
→ fusion.merge()
→ deduplicated perception result
→ UIAgent / higher-level reasoning

63
***

64. FILE: window_capture.py
PATH: modules/vision/window_capture.py

WORKFLOW:

This module captures individual application windows by taking a
fullscreen screenshot and cropping it to the target window's bounds.

It provides three capture paths:

1. Capture a window by title
2. Capture the currently active window
3. Capture a window by window ID


capture_window(title, output="temp/window_capture.png")

→ Calls:

capture_screen("temp/fullscreen.png")

→ Captures the complete screen.

→ If fullscreen capture fails:

→ Returns the capture result immediately.


WINDOW RECTANGLE LOOKUP:

→ Calls:

get_window_rect(title)

→ Retrieves the target window's screen rectangle.

→ If the rectangle lookup fails:

→ Returns the lookup result immediately.


IMAGE LOADING:

→ Opens:

temp/fullscreen.png

using PIL.Image.


WINDOW CROPPING:

→ Crops the fullscreen image using:

x
y
x + width
y + height

from the returned window rectangle.


OUTPUT:

→ Saves the cropped image to:

output

→ Returns:

{
    "success": True,
    "path": output
}


capture_active_window(output="temp/active_window.png")

→ Captures the full screen using:

capture_screen("temp/fullscreen.png")


→ If screen capture fails:

→ Returns the failure result.


ACTIVE WINDOW LOOKUP:

→ Calls:

get_active_window_id()

→ If the lookup fails:

→ Returns the failure result.


WINDOW RECTANGLE LOOKUP:

→ Uses:

get_window_rect_by_id(
    active["window_id"]
)

→ Retrieves the screen rectangle of the active window.

→ If rectangle lookup fails:

→ Returns the failure result.


IMAGE CROPPING:

→ Opens the fullscreen screenshot.

→ Crops it using the active window's:

x
y
width
height


OUTPUT:

→ Saves the cropped image to:

output

→ Returns:

{
    "success": True,
    "path": output
}


capture_window_by_id(window_id, output="temp/window_by_id.png")

→ Captures the full screen:

capture_screen("temp/fullscreen.png")

→ If capture fails:

→ Returns the failure result.


WINDOW RECTANGLE LOOKUP:

→ Calls:

get_window_rect_by_id(window_id)

→ If the lookup fails:

→ Returns the failure result.


DEBUG INFORMATION:

→ Prints:

window ID
window rectangle
screen dimensions
requested crop rectangle


SCREEN DIMENSIONS:

→ Opens the fullscreen image.

→ Gets:

screen_width
screen_height


WINDOW DIMENSIONS:

→ Extracts:

x
y
width
height

from the window rectangle.


DIMENSION VALIDATION:

→ If:

width <= 0
or
height <= 0

→ Returns:

{
    "success": False,
    "error": "Invalid window dimensions: ..."
}


SCREEN BOUNDARY CLAMPING:

→ Calculates:

left = max(0, x)
top = max(0, y)

right = min(screen_width, x + width)
bottom = min(screen_height, y + height)


→ This restricts the requested window rectangle to the captured
screen boundaries.


RECTANGLE VALIDATION:

→ If:

right <= left
or
bottom <= top

→ Returns:

{
    "success": False,
    "error": "Window rectangle is outside the captured screen."
}


CROPPING:

→ Crops the fullscreen image using the validated coordinates:

left
top
right
bottom


EMPTY CROP VALIDATION:

→ If the resulting cropped image has zero width or height:

→ Returns:

{
    "success": False,
    "error": "Window crop is empty."
}


OUTPUT:

→ Saves the cropped window image to:

output

→ Returns:

{
    "success": True,
    "path": output,
    "x": left,
    "y": top,
    "width": cropped.width,
    "height": cropped.height
}


FUNCTIONS:

capture_window(title, output="temp/window_capture.png")
→ Captures the full screen.
→ Finds a window by title.
→ Crops the fullscreen image to that window's rectangle.
→ Saves and returns the cropped window image.

capture_active_window(output="temp/active_window.png")
→ Captures the full screen.
→ Finds the active window.
→ Gets its rectangle by window ID.
→ Crops and saves the active window image.

capture_window_by_id(window_id, output="temp/window_by_id.png")
→ Captures the full screen.
→ Finds the requested window rectangle by ID.
→ Validates and clamps the rectangle.
→ Crops the window.
→ Saves and returns the cropped image plus crop geometry.


CONNECTIONS:

OCR PERCEPTION:

modules/perception/ocr_perception.py
→ get_application_window_id()
→ capture_window_by_id()
→ window_capture.py
→ cropped application image
→ modules/vision/ocr.py
→ OCR text boxes


SCREEN CAPTURE:

window_capture.py
→ capture_screen()
→ modules/vision/screen_capture.py
→ fullscreen screenshot


WINDOW CONTROL:

window_capture.py
→ get_window_rect()
→ modules/automation/window_controller.py

window_capture.py
→ get_active_window_id()
→ modules/automation/window_controller.py

window_capture.py
→ get_window_rect_by_id()
→ modules/automation/window_controller.py


IMAGE PROCESSING:

fullscreen screenshot
→ PIL.Image.open()
→ crop()
→ cropped application window
→ save()


OCR-RELATED RUNTIME FLOW:

PerceptionManager
→ ocr_perception.observe()
→ get_application_window_id()
→ capture_window_by_id()
→ capture_window()
→ fullscreen screenshot
→ window rectangle
→ validated crop
→ saved window image
→ read_screen_boxes()
→ OCR UI elements


BACKGROUND SYSTEMS:

PIL
→ Used to open and crop the fullscreen screenshot.

Screen Capture
→ Supplies the initial fullscreen image.

Window Controller
→ Supplies window IDs and window geometry.


ROLE IN PROJECT:

This file is the window-specific image capture layer used by Ruby's
visual perception pipeline.

It does not perform OCR or UI interpretation itself.

Its responsibility is to transform a fullscreen screenshot into a
cropped image corresponding to a particular application window.

Current relevant flow:

Application
→ Window Controller
→ window ID / rectangle
→ Window Capture
→ cropped application image
→ OCR
→ OCR perception
→ PerceptionManager
→ UI perception

64
***

65. FILE: window_controller.py
PATH: modules/automation/window_controller.py

WORKFLOW:

This module provides low-level Linux desktop window management and geometry
operations for Ruby.

It communicates with the operating system through external command-line
utilities such as wmctrl, xdotool, and xwininfo using Python's subprocess
module.

FUNCTIONS:

list_windows()
→ Runs `wmctrl -l` to obtain the currently listed windows.
→ Splits each output line into fields.
→ Extracts the window title from the fourth field onward.
→ Returns a dictionary containing success status and a list of window titles.

get_active_window()
→ Runs `xdotool getactivewindow getwindowname`.
→ Retrieves the title of the currently active window.
→ Strips surrounding whitespace.
→ Returns the active window title with success status.

get_application_window_id(application)
→ Uses `xdotool search --onlyvisible --class <application>` to find visible
  windows belonging to the requested application class.
→ Collects the returned window IDs.
→ For every candidate window ID, calls `get_window_rect_by_id()` to obtain
  its geometry.
→ Rejects windows whose geometry cannot be retrieved.
→ Rejects windows with width or height <= 1.
→ Keeps the remaining usable visible windows.
→ If no usable window exists, returns failure with an error message.
→ Otherwise returns the last valid window ID from the list.

focus_window(title)
→ Runs `wmctrl -a <title>`.
→ Requests the window manager to activate/focus the window matching the title.
→ Returns success status.

close_window(title)
→ Runs `wmctrl -c <title>`.
→ Requests the window manager to close the matching window.
→ Returns success status.

_find_window_id(title)
→ Internal helper used by window operations that require a numeric window ID.
→ Runs `wmctrl -l`.
→ Searches each line for the requested title using a case-insensitive
  substring comparison.
→ Returns the first matching window ID.
→ Returns None when no matching window is found.

minimize_window(title)
→ Uses `_find_window_id()` to resolve the title to a window ID.
→ If no ID is found, returns failure.
→ Otherwise runs `xdotool windowminimize <window_id>`.
→ Returns success status.

maximize_window(title)
→ Uses `_find_window_id()` to resolve the title to a window ID.
→ If no ID is found, returns failure.
→ Otherwise runs `wmctrl -i -r <window_id> -b add,maximized_vert,maximized_horz`.
→ Requests both vertical and horizontal maximization.
→ Returns success status.

get_window_rect(title)
→ Uses `_find_window_id()` to obtain the numeric window ID.
→ If no matching window is found, returns failure.
→ Runs `xwininfo -id <window_id>`.
→ Parses the command output for:
  - Absolute upper-left X
  - Absolute upper-left Y
  - Width
  - Height
→ Converts the extracted values to integers.
→ Returns the window geometry.

get_active_window_id()
→ Runs `xdotool getactivewindow`.
→ Retrieves the numeric ID of the active window.
→ If no ID is returned, reports failure.
→ Otherwise returns the active window ID.

get_window_rect_by_id(window_id)
→ Runs `xdotool getwindowgeometry <window_id>`.
→ Parses the `Position:` line to obtain X and Y coordinates.
→ Parses the `Geometry:` line to obtain width and height.
→ Returns the complete geometry.
→ If parsing/conversion raises an exception, returns failure with the
  exception message.

CONNECTIONS:

Application window lookup:
`application name`
→ `get_application_window_id()`
→ `xdotool search`
→ candidate window IDs
→ `get_window_rect_by_id()`
→ usable visible window ID

Window capture:
`modules/vision/window_capture.py`
→ `get_window_rect(title)`
→ `_find_window_id()`
→ `xwininfo`
→ window geometry

Active-window capture:
`modules/vision/window_capture.py`
→ `get_active_window_id()`
→ `xdotool getactivewindow`

Window-by-ID capture:
`modules/vision/window_capture.py`
→ `get_window_rect_by_id()`
→ `xdotool getwindowgeometry`

OCR perception:
`modules/perception/ocr_perception.py`
→ `get_application_window_id(application)`
→ receives a usable application window ID
→ passes that ID to window capture

Window navigation/control:
`modules/agents/browser_navigation_agent.py`
→ uses browser/window operations alongside other desktop commands.

BACKGROUND SYSTEMS:

This module depends on Linux desktop command-line utilities:

wmctrl
→ Window listing, focusing, closing, and maximizing.

xdotool
→ Active-window lookup, application-class search, minimization, and
  window geometry retrieval.

xwininfo
→ Detailed window geometry lookup by window ID.

Python `subprocess`
→ Executes these operating-system commands and captures their output.

ROLE IN PROJECT:

`modules/automation/window_controller.py` is Ruby's low-level window-control
and window-geometry interface.

It does not perform perception or OCR itself. Instead, it provides the
window identity and geometry information required by higher-level systems
such as window capture and OCR perception.

Its main responsibility is:

application/window name
→ locate window
→ obtain window ID
→ obtain geometry
→ allow higher-level modules to capture or manipulate that window.

65
***

66. FILE: ocr.py
PATH: modules/vision/ocr.py

WORKFLOW:

This module provides OCR processing for screenshots or other image files.

It uses OpenCV to load the image and Tesseract OCR through pytesseract to
extract either plain text or text together with screen-coordinate bounding
boxes.

FUNCTIONS:

read_screen_text(image_path)
→ Loads the image using `cv2.imread()`.
→ If the image cannot be loaded, returns an empty string.
→ Passes the image to `pytesseract.image_to_string()`.
→ Returns the OCR-extracted text.

read_screen_boxes(image_path)
→ Loads the image using `cv2.imread()`.
→ If the image cannot be loaded, returns an empty list.
→ Calls `pytesseract.image_to_data()` using dictionary output.
→ Iterates through the detected OCR text entries.
→ Strips whitespace from each detected text value.
→ Skips empty OCR entries.
→ Creates a dictionary for each detected text containing:
  - text
  - x
  - y
  - w
  - h
→ Returns the list of detected text boxes.

contains_text(image_path, target_text)
→ Calls `read_screen_text()` to obtain OCR text from the image.
→ Converts both the OCR result and target text to lowercase.
→ Checks whether the target text occurs inside the detected screen text.
→ Returns True or False.

get_visible_texts(image_path)
→ Calls `read_screen_boxes()` to obtain OCR text boxes.
→ Extracts the `"text"` value from each box.
→ Keeps entries whose text is non-empty.
→ Returns a list containing the visible OCR text strings.

IMPORTANT SOURCE DETAIL:
→ `get_visible_texts()` is defined twice in this file.
→ Both definitions perform the same operation.
→ Python uses the second definition because it replaces the earlier
  definition when the module is loaded.

find_similar_text(expected_text, visible_texts)
→ Converts the expected text to lowercase.
→ Iterates through the supplied visible text strings.
→ Performs a lowercase substring comparison.
→ Returns the first visible text containing the expected text.
→ Returns None if no matching text is found.

CONNECTIONS:

Window OCR perception:
`modules/perception/ocr_perception.py`
→ receives a captured window image
→ calls `read_screen_boxes()`
→ converts each OCR box into a normalized UI element.

OCR text checking:
`contains_text()`
→ `read_screen_text()`
→ full-image OCR text
→ lowercase substring comparison.

Visible-text extraction:
`get_visible_texts()`
→ `read_screen_boxes()`
→ OCR bounding boxes
→ list of visible text strings.

Text matching:
`find_similar_text()`
→ receives already extracted visible texts
→ searches for the expected text using substring matching.

BACKGROUND SYSTEMS:

OpenCV (`cv2`)
→ Loads the image file into an image matrix.

Tesseract through `pytesseract`
→ Performs OCR.
→ `image_to_string()` provides plain extracted text.
→ `image_to_data()` provides extracted text together with positional data.

ROLE IN PROJECT:

`modules/vision/ocr.py` is Ruby's low-level OCR processing layer.

Its main output forms are:

Image
→ OCR text

or

Image
→ OCR text + bounding boxes

The bounding-box output is particularly important for the perception layer
because `modules/perception/ocr_perception.py` can convert detected screen text
into UI elements with spatial coordinates.

66
***

67. FILE: image_info.py
PATH: modules/vision/image_info.py

WORKFLOW:

The file provides a simple utility for extracting basic metadata from an image.

WORKFLOW:

1. `image_info(path)` receives the path of an image file.

2. `Image.open(path)` opens the image using Pillow.

3. `image.size` retrieves the image dimensions:
   → width
   → height

4. `image.mode` retrieves the image's color/image mode.

5. The function returns a dictionary containing:
   → success = True
   → width
   → height
   → mode

FUNCTIONS:

image_info(path)
→ Opens the image at the supplied path using Pillow.
→ Extracts its width and height.
→ Extracts its image mode.
→ Returns the extracted information in a dictionary.

CONNECTIONS:

Input:
→ Image file path

Processing:
→ Pillow `Image.open()`
→ Image size extraction
→ Image mode extraction

Output:
→ Dictionary containing image metadata

BACKGROUND SYSTEMS:

→ Depends on PIL / Pillow for image loading and metadata extraction.

ROLE IN PROJECT:

This is a basic image-metadata utility in the vision subsystem.

It does not perform:
→ OCR
→ image recognition
→ object detection
→ visual understanding
→ image modification

It only extracts basic properties of an image.

67
***

68. FILE: click_text.py
PATH: modules/vision/click_text.py

WORKFLOW:

The file connects text detection with mouse control.

1. `click_text(image_path, target)` receives:
   → an image path
   → the text that should be clicked

2. It calls `find_text()` from `modules.vision.text_locator`:
   → searches the supplied image for the target text
   → returns the detected text location and dimensions

3. If `find_text()` fails:
   → the returned failure result is immediately returned
   → no mouse movement or click occurs

4. If text is found:
   → `center_x` is calculated from the detected x-coordinate and width:
      x + width // 2

   → `center_y` is calculated from:
      y + height + 50

   This means the click position is horizontally centered on the detected text, but vertically placed 50 pixels below the bottom of the detected text box.

5. `move_mouse(center_x, center_y)` moves the mouse to the calculated position.

6. `left_click()` performs the mouse click.

7. The function returns a success dictionary containing:
   → success = True
   → clicked = target
   → x = click position
   → y = click position


FUNCTIONS:

click_text(image_path, target)
→ Finds the target text in an image.
→ Calculates a mouse position based on the detected text box.
→ Moves the mouse to that position.
→ Performs a left click.
→ Returns the click result.


CONNECTIONS:

Image path + target text
→ `find_text()`
→ text location
→ calculate click coordinates
→ `move_mouse()`
→ `left_click()`
→ success result


BACKGROUND SYSTEMS:

→ Text location is provided by `modules/vision/text_locator.py`.
→ Mouse movement and clicking are provided by `modules/automation/mouse_controller.py`.


ROLE IN PROJECT:

This file acts as a bridge between the vision subsystem and mouse automation.

It takes a visual text-location result and converts it into a physical mouse action.

It does not itself perform:
→ OCR/text detection
→ image analysis
→ mouse implementation

Those responsibilities are delegated to the imported modules.

68
***

69. FILE: fast_click_text.py
PATH: modules/vision/fast_click_text.py

WORKFLOW:

The file provides a faster text-clicking path by first reducing the screenshot to a cropped region and then passing that cropped image to the existing `click_text()` function.

1. `fast_click_text(screenshot_path, target)` receives:
   → the screenshot path
   → the target text to click

2. It calls `crop_region(screenshot_path)` from `modules.vision.region_locator`.

3. `crop_region()` returns a result containing the cropped image information.

4. If cropping fails:
   → the failure result is immediately returned
   → `click_text()` is not called

5. If cropping succeeds:
   → the returned cropped image path is obtained from `crop["path"]`

6. The cropped image path and target text are passed to:
   → `click_text(crop["path"], target)`

7. `click_text()` then handles the text-location and mouse-click operation.

FUNCTIONS:

fast_click_text(screenshot_path, target)
→ Crops the supplied screenshot using `crop_region()`.
→ Stops and returns the crop failure if cropping fails.
→ Passes the cropped image and target text to `click_text()`.
→ Returns the result produced by `click_text()`.


CONNECTIONS:

Screenshot path + target text
→ `crop_region()`
→ cropped image path
→ `click_text()`
→ text detection
→ mouse positioning
→ mouse click
→ result


BACKGROUND SYSTEMS:

→ Region processing is provided by `modules/vision/region_locator.py`.
→ Text clicking is provided by `modules/vision/click_text.py`.
→ `click_text()` further connects to the text locator and mouse controller.


ROLE IN PROJECT:

This file acts as a higher-level shortcut around the existing text-clicking system.

Its flow is:

Screenshot
→ Crop region
→ Click target text

It does not itself implement:
→ region cropping
→ text detection
→ mouse movement
→ mouse clicking

Those operations are delegated to other modules.

69
***

70. FILE: region_locator.py
PATH: modules/vision/region_locator.py

WORKFLOW:

The file provides a fixed-region image cropping utility.

1. `crop_region(path)` receives the path of an image.

2. `Image.open(path)` opens the image using Pillow.

3. A fixed rectangular region is extracted using:
   → left = 0
   → top = 400
   → right = 800
   → bottom = 900

   Therefore, the cropped region is:
   → `(0, 400, 800, 900)`

4. The cropped image is saved to:
   → `temp/crop.png`

5. The function returns a success dictionary containing:
   → success = True
   → path = `temp/crop.png`

FUNCTIONS:

crop_region(path)
→ Opens the input image.
→ Crops the fixed region `(0, 400, 800, 900)`.
→ Saves the cropped image as `temp/crop.png`.
→ Returns the path of the cropped image.


CONNECTIONS:

Input image path
→ Pillow `Image.open()`
→ fixed-region crop
→ `temp/crop.png`
→ returned to caller


BACKGROUND SYSTEMS:

→ Uses PIL / Pillow for image loading, cropping, and saving.
→ The generated crop is used by `fast_click_text.py`.


ROLE IN PROJECT:

This file is part of the vision preprocessing layer.

It creates a cropped image containing only a predefined screen region.

It does not:
→ detect text
→ identify UI elements
→ determine the region dynamically
→ perform mouse actions

The crop coordinates are fixed in the function.

70
***

71. FILE: text_locator.py
PATH: modules/vision/text_locator.py

WORKFLOW:

The file locates target text inside an image using Tesseract OCR and returns the detected text's bounding-box coordinates.

1. `find_text(path, target)` receives:
   → image path
   → target text to search for

2. `time.time()` records the starting time of the OCR operation.

3. `Image.open(path)` opens the image using Pillow.

4. `pytesseract.image_to_data()` performs OCR on the image and returns structured OCR data in dictionary form.

5. The target text is converted to lowercase.

6. The function iterates through every OCR-detected text entry:
   → `data["text"][i]`

7. For each detected text:
   → its text is converted to lowercase
   → the function checks whether the target is contained inside the detected text

8. When a match is found:
   → OCR execution time is printed
   → the function returns:
      → success = True
      → detected text
      → x coordinate
      → y coordinate
      → width
      → height

9. If no detected text contains the target:
   → the function returns:
      → success = False


FUNCTIONS:

find_text(path, target)
→ Opens an image.
→ Performs Tesseract OCR with bounding-box information.
→ Searches the OCR results for the target text.
→ Returns the first matching text entry and its bounding-box coordinates.
→ Returns failure if no match is found.


CONNECTIONS:

Image path + target text
→ Pillow opens image
→ Tesseract `image_to_data()`
→ OCR text + coordinates
→ target matching
→ bounding-box result

Used by:
→ `modules/vision/click_text.py`
→ `click_text()` uses the returned x, y, width, and height to calculate a mouse-click position.


BACKGROUND SYSTEMS:

→ PIL / Pillow handles image loading.
→ pytesseract provides the OCR interface.
→ Tesseract OCR performs the actual text recognition.
→ Python `time` is used to measure OCR execution time.


ROLE IN PROJECT:

This file is the text-location component of the vision system.

It converts an image into:
→ recognized text
→ text position
→ text dimensions

This allows higher-level code such as `click_text.py` to use OCR results for mouse interaction.

The function performs text-based visual localization; this source does not perform general object or image recognition.

71
***

72. FILE: vision_agent.py
PATH: modules/vision/vision_agent.py

WORKFLOW:

The file defines a `VisionAgent` that combines screen capture with screen analysis.

1. `VisionAgent.observe()` is called.

2. It calls `capture_screen()` from `modules.vision.screen_capture`.

3. `capture_screen()` produces a screenshot result.

4. If screenshot capture fails:
   → the failure result is returned immediately
   → screen analysis is not performed

5. If screenshot capture succeeds:
   → the screenshot path is obtained from `screenshot["path"]`

6. The screenshot path is passed to:
   → `analyze_screen()`
   → from `modules.vision.screen_analyzer`

7. `analyze_screen()` analyzes the screenshot and returns its analysis result.

8. `observe()` combines both pieces of information into a new result:
   → success = True
   → image = screenshot path
   → analysis = screen analysis result

FUNCTIONS:

VisionAgent.observe()
→ Captures the current screen.
→ Stops and returns the capture failure if screen capture fails.
→ Passes the captured screenshot to `analyze_screen()`.
→ Returns the screenshot path together with the resulting analysis.


CONNECTIONS:

VisionAgent
→ `capture_screen()`
→ screenshot path
→ `analyze_screen()`
→ analysis
→ combined observation result


BACKGROUND SYSTEMS:

→ Screen capture is provided by `modules/vision/screen_capture.py`.
→ Screen analysis is provided by `modules/vision/screen_analyzer.py`.

The examined `screen_analyzer.py` performs analysis based on OCR text and keyword detection.


ROLE IN PROJECT:

This file acts as a high-level wrapper connecting screen acquisition with screen analysis.

Its current flow is:

Screen
→ Screenshot
→ OCR/text-based analysis
→ VisionAgent observation

The source shown here does not itself perform OCR or visual recognition; those operations are delegated to `analyze_screen()`.

72
***

73. FILE: window_analyzer.py
PATH: modules/vision/window_analyzer.py

WORKFLOW:

The file analyzes a window title using simple keyword matching.

1. `analyze_window(title)` receives a window title.

2. An empty `findings` list is created.

3. The window title is converted to lowercase and stored in `title_lower`.

4. The function checks for several keywords independently:

   → `"ai-assistant"`
   → Adds `"Working on AI Assistant project"`

   → `"terminal"`
   → Adds `"Using terminal"`

   → `".py"`
   → Adds `"Editing Python file"`

   → `"firefox"`
   → Adds `"Using Firefox"`

   → `"chatgpt"`
   → Adds `"ChatGPT open"`

5. Because these checks are independent `if` statements, multiple findings can be added for the same window title.

6. The completed `findings` list is returned.

FUNCTIONS:

analyze_window(title)
→ Converts the window title to lowercase.
→ Checks the title for known keywords.
→ Adds corresponding activity descriptions to `findings`.
→ Returns the list of detected findings.


CONNECTIONS:

Window title
→ lowercase conversion
→ keyword checks
→ findings list
→ returned activity information


BACKGROUND SYSTEMS:

→ No external modules are imported.
→ The function only operates on the supplied window-title string.


ROLE IN PROJECT:

This file provides simple window-context analysis.

It attempts to infer what the user is doing from the title of the active/observed window.

It can identify:
→ AI Assistant project activity
→ Terminal usage
→ Python file editing
→ Firefox usage
→ ChatGPT being open

It does not inspect the actual contents of the window or screen. Its analysis is based only on the supplied window title.

73
***

74. FILE: window_context.py
PATH: modules/vision/window_context.py

WORKFLOW:

The file retrieves the title of the currently active window using the Linux `xdotool` command.

1. `get_active_window()` is called.

2. It executes:
   → `xdotool getactivewindow getwindowname`

3. The command output is captured as text.

4. If the command succeeds:
   → leading/trailing whitespace is removed using `strip()`
   → the function returns:
      → success = True
      → title = active window title

5. If an exception occurs:
   → the exception is caught
   → the function returns:
      → success = False
      → error = exception message


FUNCTIONS:

get_active_window()
→ Retrieves the currently active window's title using `xdotool`.
→ Returns the title on success.
→ Returns an error result if the command fails.


CONNECTIONS:

Linux desktop
→ `xdotool`
→ active window
→ window title
→ returned result


BACKGROUND SYSTEMS:

→ Uses the Linux `xdotool` command-line utility.
→ Uses Python's `subprocess` module to execute the external command.


ROLE IN PROJECT:

This file provides a low-level source of active-window context.

It retrieves only the active window's title.

It does not:
→ analyze the title
→ inspect the window contents
→ capture the window
→ perform OCR

Window-title analysis is handled separately by `window_analyzer.py`.

74
***

75. FILE: window_observer.py
PATH: modules/vision/window_observer.py

WORKFLOW:

The file provides several functions for observing window contents through screen capture and OCR.

It supports:
→ observing a window by title and returning plain text
→ observing the active window and returning plain text
→ observing a window and returning visible text strings
→ observing a window by ID and returning OCR text with bounding boxes


FUNCTIONS:

observe_window(title)
→ Captures the specified window using `capture_window()`.
→ Saves the capture to `temp/window_observe.png`.
→ If capture fails, returns an empty string.
→ If successful, passes the captured image to `read_screen_text()`.
→ Returns the OCR-extracted text.

observe_active_window()
→ Captures the currently active window using `capture_active_window()`.
→ If capture fails, returns an empty string.
→ If successful, passes the image to `read_screen_text()`.
→ Returns the OCR-extracted text.

observe_window_boxes(title)
→ Captures the specified window using `capture_window()`.
→ Saves the capture to `temp/window_boxes.png`.
→ If capture fails, returns an empty list.
→ If successful, passes the image to `get_visible_texts()`.
→ Returns the visible OCR-detected text strings.

observe_window_boxes_by_id(window_id)
→ Captures a window using its window ID through `capture_window_by_id()`.
→ Saves the capture to `temp/window_objects.png`.
→ If capture fails, returns an empty list.
→ If successful, passes the image to `read_screen_boxes()`.
→ Returns OCR results containing text and positional bounding-box information.


CONNECTIONS:

Window title
→ `capture_window()`
→ captured image
→ `read_screen_text()`
→ plain OCR text


Active window
→ `capture_active_window()`
→ captured image
→ `read_screen_text()`
→ plain OCR text


Window title
→ `capture_window()`
→ captured image
→ `get_visible_texts()`
→ visible text strings


Window ID
→ `capture_window_by_id()`
→ captured image
→ `read_screen_boxes()`
→ text + coordinates + dimensions


BACKGROUND SYSTEMS:

Window capture:
→ `modules/vision/window_capture.py`

OCR:
→ `modules/vision/ocr.py`

The OCR functions provide the actual text extraction and bounding-box processing.


ROLE IN PROJECT:

This file acts as a window-observation layer between window capture and OCR.

It allows Ruby to obtain textual information from:
→ a named window
→ the active window
→ a window identified by ID

The source supports both plain text observation and positional OCR observation.

It does not itself:
→ perform window capture
→ perform OCR
→ interpret the meaning of the detected text

75
***

76. FILE: logger.py
PATH: core/logger.py

WORKFLOW:
This file provides two logging functions used to write timestamped action and error messages to the log file configured in configs/settings.py.

log_action(action)
→ Receives an action/message to be logged.
→ Gets the current date and time using datetime.now().
→ Formats the timestamp as YYYY-MM-DD HH:MM:SS.
→ Builds a log message in the format:
  [timestamp] action
→ Opens the configured LOG_FILE in append mode.
→ Writes the log message to the file.
→ The existing contents of the log file are preserved because append mode is used.

log_error(error)
→ Receives an error/message to be logged.
→ Gets the current date and time using datetime.now().
→ Formats the timestamp as YYYY-MM-DD HH:MM:SS.
→ Builds a log message in the format:
  [timestamp] ERROR: error
→ Opens the configured LOG_FILE in append mode.
→ Writes the error message to the file.
→ The existing contents of the log file are preserved because append mode is used.

FUNCTIONS:

log_action(action)
→ Records a timestamped action message in LOG_FILE.

log_error(error)
→ Records a timestamped error message in LOG_FILE with an ERROR prefix.

CONNECTIONS:
→ Imports LOG_FILE from configs/settings.py.
→ Receives action/error information from whichever parts of RUBY call these functions.
→ Produces persistent log entries in the configured log file.
→ No other RUBY module is directly called by this file.

BACKGROUND SYSTEMS:
→ File-based logging.
→ Timestamp generation through Python's datetime module.
→ LOG_FILE configuration is provided externally by configs/settings.py.

ROLE IN PROJECT:
→ Acts as a basic centralized logging utility for RUBY.
→ Provides a common mechanism for recording normal actions and errors.
→ Does not perform command processing, planning, execution, perception, or decision-making itself.
→ Its primary role is persistent runtime logging.

76
***

77. FILE: event_bus.py
PATH: core/event_bus.py

WORKFLOW:
This file implements an asynchronous event bus using an in-memory event queue and event-type-based subscriber lists.

Global State:
→ subscribers stores event subscriptions.
→ Each event type maps to a list of handler functions.
→ event_bus_queue is an asyncio.Queue used to hold emitted events until the event bus worker processes them.

subscribe(event_type, handler)
→ Receives an event type and its handler.
→ Checks whether the event type already exists in subscribers.
→ If it does not exist, creates an empty handler list for that event type.
→ Adds the handler to the event type's subscriber list.
→ The handler is therefore registered to receive future events of that type.

emit(event_type, data=None)
→ Receives an event type and optional event data.
→ Creates an event dictionary containing event_type and data.
→ Places the event into event_bus_queue asynchronously.
→ Does not directly execute subscribed handlers.
→ Handler execution is deferred to event_bus_worker().

event_bus_worker()
→ Runs continuously inside an asynchronous loop.
→ Waits for the next event from event_bus_queue.
→ Extracts the event_type and data from the event.
→ Checks whether subscribers exist for that event type.
→ Iterates through every registered handler for the event type.
→ Determines whether each handler is asynchronous.
→ If the handler is asynchronous, awaits handler(data).
→ If the handler is synchronous, calls handler(data) directly.
→ Exceptions raised by individual handlers are caught and printed as Event Bus Error messages.
→ Calls event_bus_queue.task_done() after processing the event.
→ Continues waiting for additional events.
→ If the worker is cancelled, catches asyncio.CancelledError and prints that the event bus has stopped.

FUNCTIONS:

subscribe(event_type, handler)
→ Registers a handler under a specific event type in the global subscribers dictionary.

emit(event_type, data=None)
→ Places an event containing its type and data into the asynchronous event queue.

event_bus_worker()
→ Continuously consumes queued events and dispatches them to registered handlers.

CONNECTIONS:
→ Other RUBY components can register event handlers through subscribe().
→ Other RUBY components can publish events through emit().
→ event_bus_worker() consumes events produced by emit().
→ Events are routed to handlers according to their event_type.
→ Both synchronous and asynchronous handlers are supported.
→ Handler exceptions are isolated and do not directly terminate the event-bus worker.

BACKGROUND SYSTEMS:
→ Uses asyncio.Queue for asynchronous event buffering.
→ Uses an in-memory subscribers dictionary for event registration.
→ Requires an active asyncio event loop for emit() and event_bus_worker().
→ The worker remains active until cancelled or terminated by an unhandled condition outside normal handler execution.

ROLE IN PROJECT:
→ Provides asynchronous event-based communication between RUBY components.
→ Decouples event producers from event consumers by placing events into a queue before dispatch.
→ Serves as part of RUBY's core event/lifecycle infrastructure.

77
***

78. FILE: event_queue.py
PATH: core/event_queue.py

WORKFLOW:
This file provides a priority-based asynchronous event queue and a worker that retrieves and processes queued events according to their priority.

Global State:
→ event_queue is initialized as an asyncio.PriorityQueue.
→ Events placed into the queue are expected to contain a priority value and an event dictionary.

event_worker()
→ Runs continuously inside an asynchronous loop.
→ Waits for the next item from event_queue.
→ Receives a priority value and event dictionary.
→ Prints the priority of the event being processed.
→ Extracts the event type from event["type"].
→ Processes the event according to its event type.

For event_type == "command":
→ Extracts command, handler, and args from the event.
→ If args are present, calls handler(command, args).
→ If args are absent, calls handler().
→ Stores the returned value in result.
→ Prints the handler result.

For event_type == "fixed_command":
→ Extracts command and handler from the event.
→ Calls handler().
→ Stores the returned value in result.
→ Prints the fixed handler result.

For an unknown event type:
→ Prints an unknown event type message.
→ No handler is executed.

Error Handling:
→ Exceptions raised while processing an individual event are caught.
→ The exception is printed as a Worker Error.
→ event_queue.task_done() is executed in the finally block.
→ This ensures the processed queue item is marked complete even when event processing raises an exception.

Worker Cancellation:
→ If event_worker() is cancelled, asyncio.CancelledError is caught.
→ A message indicating that the event worker has stopped is printed.

FUNCTIONS:

event_worker()
→ Continuously retrieves priority/event pairs from event_queue and dispatches them according to the event type.

CONNECTIONS:
→ Events must be placed into event_queue by other parts of RUBY.
→ Each queued item is expected to have the structure:
  (priority, event)
→ command events use an event-provided handler and optional arguments.
→ fixed_command events use an event-provided handler without arguments.
→ Processing results are currently printed directly by the worker.

BACKGROUND SYSTEMS:
→ Uses asyncio.PriorityQueue for priority-based asynchronous event processing.
→ Requires an active asyncio event loop.
→ Queue completion is tracked through event_queue.task_done().
→ The worker continues running until it is cancelled.

ROLE IN PROJECT:
→ Provides a priority-based asynchronous event-processing mechanism.
→ Acts as a worker layer for queued command and fixed-command events.
→ Unlike core/event_bus.py, this system directly associates each queued event with its handler and dispatches it based on the event's type.

78
***

79. FILE: lifecycle_manager.py
PATH: core/lifecycle_manager.py

WORKFLOW:
This file maintains the runtime state of plugins using an in-memory dictionary.

Global State:
→ plugin_states stores plugin names as keys and their current states as values.
→ The dictionary is initially empty.

register_plugin(plugin_name)
→ Receives a plugin name.
→ Adds the plugin to plugin_states.
→ Sets its initial state to "registered".
→ If the same plugin name already exists, its previous state is overwritten with "registered".

set_plugin_state(plugin_name, state)
→ Receives a plugin name and a new state.
→ Stores the provided state for that plugin in plugin_states.
→ If the plugin does not already exist, it is created with the provided state.

get_plugin_state(plugin_name)
→ Receives a plugin name.
→ Looks up the plugin in plugin_states.
→ Returns its stored state.
→ Returns None if the plugin does not exist.

show_plugin_states()
→ Returns the complete plugin_states dictionary.

FUNCTIONS:

register_plugin(plugin_name)
→ Registers a plugin and initializes its state as "registered".

set_plugin_state(plugin_name, state)
→ Updates or creates a plugin's state.

get_plugin_state(plugin_name)
→ Retrieves the current state of a specific plugin.

show_plugin_states()
→ Returns all currently stored plugin states.

CONNECTIONS:
→ Other RUBY components can register plugins using register_plugin().
→ Other components can update plugin lifecycle states using set_plugin_state().
→ Components can query individual plugin states using get_plugin_state().
→ Components can retrieve all plugin states using show_plugin_states().
→ No external modules are imported by this file.

BACKGROUND SYSTEMS:
→ Uses an in-memory Python dictionary for plugin state storage.
→ Plugin state is not persisted to a file or external storage by this file.
→ No asynchronous processing is performed.

ROLE IN PROJECT:
→ Provides a simple centralized state registry for plugins.
→ Tracks whether plugins have been registered and any later state assigned to them.
→ Acts as a lightweight lifecycle/state-management component within RUBY's core infrastructure.

79
***

80. FILE: register_capabilities.py
PATH: core/register_capabilities.py

WORKFLOW:
This file initializes RUBY's capability registry by importing the shared capability registry and registering the capabilities that are available to the system.

Initialization:
→ Imports register_capability from core/capability_registry.py.
→ Imports the shared capabilities object from core/capability_registry.py.
→ Prints the object ID of capabilities for runtime inspection.

Capability Registration:
→ Registers application-opening capabilities for Firefox and Sublime.
→ Registers website-opening capabilities for GitHub and YouTube.
→ Registers the terminal "pwd" capability.
→ Registers file capabilities for listing, creating folders, creating files, deleting folders, reading, and writing.
→ Registers the project analysis capability.
→ Registers the Google search capability.
→ Registers the Python capability.
→ Registers mouse capabilities for move, click, double-click, and right-click.
→ Registers keyboard capabilities for typing, Enter, and hotkeys.
→ Registers window capabilities for focus, close, minimize, maximize, list, and active-window access.
→ Registers screen text interaction capabilities for click, double-click, right-click, and typing at detected text.
→ Registers browser search capabilities for Google and YouTube.
→ Registers the browser capability for asking ChatGPT.

FUNCTIONS:

None.
→ This file performs capability registration directly at module execution time.
→ It does not define its own functions.

CONNECTIONS:
→ Uses register_capability() from core/capability_registry.py.
→ Writes capability definitions into the shared capabilities registry imported from core/capability_registry.py.
→ Registers capabilities across applications, websites, terminal, files, projects, search, Python, mouse, keyboard, windows, screen interaction, and browser operations.
→ The registered capabilities can subsequently be discovered or used by other RUBY components that access the capability registry.

BACKGROUND SYSTEMS:
→ Capability registration occurs when this module is executed/imported.
→ The capabilities object is shared with core/capability_registry.py.
→ The printed object ID provides a runtime check of the registry object being used.
→ No local capability storage is created in this file.

ROLE IN PROJECT:
→ Acts as a capability initialization/registration module for RUBY.
→ Defines the set of concrete capabilities that are registered with the capability registry.
→ Provides the bridge between RUBY's capability definitions and the shared capability registry.

80
***

81. FILE: monitor.py
PATH: core/monitor.py

WORKFLOW:
This file provides a continuously running asynchronous system monitor that periodically reports that the assistant is running.

system_monitor()
→ Starts an asynchronous monitoring loop.
→ Repeatedly prints "[Monitor] Assistant Running...".
→ Waits asynchronously for 5 seconds using asyncio.sleep(5).
→ Repeats the status message and delay indefinitely.
→ If the coroutine is cancelled, catches asyncio.CancelledError.
→ Prints "[Monitor] stopped." and exits.

FUNCTIONS:

system_monitor()
→ Runs a continuous asynchronous heartbeat/status loop for the assistant.
→ Reports the running state every 5 seconds.
→ Stops cleanly when cancelled.

CONNECTIONS:
→ The coroutine must be started by another part of RUBY.
→ Uses asyncio for asynchronous execution and timed waiting.
→ Does not directly communicate with the event bus, event queue, planner, executor, perception system, or memory system.
→ Produces status output through standard console printing.

BACKGROUND SYSTEMS:
→ Requires an active asyncio event loop.
→ Runs indefinitely until cancelled.
→ Uses non-blocking asyncio.sleep() between status messages.

ROLE IN PROJECT:
→ Acts as a lightweight runtime monitor/heartbeat.
→ Provides periodic console confirmation that the assistant process is still running.
→ It does not inspect system state or perform health checks beyond emitting the periodic status message.

81
***

82. FILE: monitor_agent.py
PATH: modules/agents/monitor_agent.py

WORKFLOW:
This file defines MonitorAgent as an agent derived from BaseAgent.

Initialization:
→ MonitorAgent inherits from BaseAgent.
→ When a MonitorAgent instance is created, __init__() calls the parent BaseAgent constructor.
→ The agent is initialized with the name "Monitor Agent".

Event Handling:
→ handle_event(data) is an asynchronous method.
→ Receives event data.
→ Passes a formatted message containing the observed event to self.log().
→ The message format is:
  Observed Event: <data>
→ No further processing of the event is performed in this file.

FUNCTIONS:

__init__()
→ Initializes MonitorAgent through the BaseAgent constructor.
→ Assigns the agent name "Monitor Agent".

handle_event(data)
→ Receives event data asynchronously.
→ Logs the observed event through the inherited self.log() method.

CONNECTIONS:
→ Inherits functionality from modules/agents/base_agent.py.
→ handle_event(data) provides a handler that can receive event data from an external event-dispatch mechanism.
→ Uses the inherited BaseAgent.log() method for output/logging.
→ No direct connection to core/event_bus.py is shown in this file.

BACKGROUND SYSTEMS:
→ Depends on the BaseAgent implementation for inherited behavior, including self.log().
→ Event dispatching to handle_event() is not implemented in this file.
→ The method is asynchronous and therefore can be awaited by an external event-processing system.

ROLE IN PROJECT:
→ Provides an agent-level handler for observing and logging incoming event data.
→ Serves as a monitoring agent within RUBY's agent layer.
→ Its demonstrated responsibility is limited to recording the received event through the inherited logging mechanism.

82
***

83. FILE: goal_retry_agent.py
PATH: modules/agents/goal_retry_agent.py

WORKFLOW:
This file defines GoalRetryAgent as an agent that periodically checks the currently active goals and logs each active goal.

Initialization:
→ GoalRetryAgent inherits from BaseAgent.
→ When an instance is created, __init__() calls the BaseAgent constructor.
→ The agent is initialized with the name "Goal Retry Agent".

Retry Loop:
→ retry_loop() is an asynchronous infinite loop.
→ Calls get_active_goals() from core/goal_manager.py to retrieve the currently active goals.
→ Iterates through each returned goal.
→ Logs each goal using the inherited self.log() method.
→ The log message has the format:
  Goal still active: <goal>
→ Waits asynchronously for 10 seconds.
→ Repeats the active-goal check indefinitely.

FUNCTIONS:

__init__()
→ Initializes GoalRetryAgent through the BaseAgent constructor.
→ Assigns the agent name "Goal Retry Agent".

retry_loop()
→ Continuously retrieves active goals.
→ Logs every active goal.
→ Waits 10 seconds before checking again.

CONNECTIONS:
→ Inherits BaseAgent from modules/agents/base_agent.py.
→ Retrieves active goals through get_active_goals() from core/goal_manager.py.
→ Uses the inherited self.log() method to record active goals.
→ Does not itself retry, modify, or execute a goal; it only checks and logs currently active goals.
→ No explicit connection to the event bus or event queue is shown in this file.

BACKGROUND SYSTEMS:
→ Requires an active asyncio event loop to run retry_loop().
→ Depends on the goal-management system to provide active goals.
→ Runs continuously until the coroutine is stopped externally.
→ Uses a 10-second asynchronous interval between checks.

ROLE IN PROJECT:
→ Acts as a periodic active-goal monitoring agent.
→ Provides visibility into goals that remain active.
→ The source shown does not contain actual goal retry or re-execution logic; its demonstrated behavior is periodic goal inspection and logging.
83
***

84. FILE: reasoning_agent.py
PATH: modules/agents/reasoning_agent.py

WORKFLOW:

The file defines the ReasoningAgent class and several semantic UI-element selection mechanisms.

find_best_element(elements, role=None, text=None)
→ Starts with all provided elements as candidates.
→ If role is "text_input", keeps elements whose role is either "entry" or "combo box".
→ If another role is supplied, keeps elements whose role exactly matches it.
→ If text is supplied, keeps elements whose name contains the requested text, case-insensitively.
→ Prints the remaining candidates.
→ Scores each candidate using accessibility state, bounds, position, and additional semantic rules for text inputs.
→ Visibility, showing, enabled, and editable states increase the score.
→ Focused state receives a larger score increase.
→ Larger width/height and an upper screen position also increase the score.
→ For text inputs, search/address/URL-related names receive positive semantic scores, while ChatGPT/prompt/message-related names receive negative scores.
→ Returns the highest-scoring element, or None when there are no candidates.

find_best_textbox(elements)
→ Calls find_best_element() with role="text_input".
→ Returns the highest-scoring text-input element.

find_best_button(elements, text=None)
→ Calls find_best_element() with role="push button".
→ Optionally filters buttons using the supplied text.
→ Returns the highest-scoring matching button.

find_best_link(elements, text=None)
→ Calls find_best_element() with role="link".
→ Optionally filters links using the supplied text.
→ Returns the highest-scoring matching link.

find_semantic_target(elements, target, action=None)
→ Normalizes the requested target to lowercase and strips surrounding whitespace.
→ First attempts an exact visible-text match.
→ An exact match must have a name matching the target and have bounds/states indicating that the element is showing, visible, and enabled.
→ If an exact match is found, returns it immediately with semantic="literal_text" and score=200.
→ Otherwise determines the semantic target category from the requested target.
→ Recognizes search buttons, search boxes, send buttons, text boxes, and generic buttons.
→ Unknown semantic target types return success=False with an error.
→ Retrieves the allowed accessibility roles and semantic keywords for the selected target type.
→ Filters elements by role, valid bounds, positive dimensions, and showing/visible/enabled states.
→ For search_button and send_button, requires at least one explicit semantic keyword match in the candidate names.
→ Scores remaining candidates using role match, keyword matches, exact semantic phrase matches, focused state, and interactive bounds.
→ Applies negative scoring to likely incorrect UI elements such as sidebar/model/voice/dictation/file/more controls for search buttons, voice/dictation/file/more controls for send buttons, ChatGPT/message/prompt elements for search boxes, and search elements for generic text boxes.
→ Sorts candidates by descending score.
→ Selects the highest-scoring candidate.
→ Calculates confidence using the score difference between the best and second-best candidate, or the best score when only one candidate exists.
→ Prints the semantic reasoning results and selected element.
→ If the confidence gap is below 20, returns success=False with ambiguous=True and up to five candidate elements.
→ Otherwise returns success=True with the selected element, score, and semantic category.

CONNECTIONS:

Input:
→ Receives UI element dictionaries containing fields such as role, name, bounds, and states.

UI reasoning:
→ Uses accessibility roles/states, element names, screen bounds, and semantic keywords to identify the intended UI element.

Output:
→ Returns either a selected UI element or a structured failure/ambiguity result.

BACKGROUND SYSTEMS:

TEXT_INPUT_ROLES
→ Defines "entry" and "combo box" as acceptable accessibility roles for text-input reasoning.

SEMANTIC_TARGETS
→ Defines semantic categories for search buttons, send buttons, search boxes, text boxes, and generic buttons.
→ Each category specifies allowed roles and semantic keywords.

ROLE IN PROJECT:

Provides the UI-element reasoning layer for selecting the most appropriate accessibility/UI element from observed elements.

It performs both general candidate scoring through find_best_element() and higher-level semantic target resolution through find_semantic_target().

The file contains no imports, so no external project module is directly connected through imports.

84
***

85. FILE: decision_engine.py
PATH: modules/agents/decision_engine.py

WORKFLOW:

The file defines the DecisionEngine class, which converts a task interpretation into a concrete decision.

decide(task, interpretation)
→ Receives a task and its interpretation.
→ Checks whether the interpretation was successful.
→ If interpretation.success is False, returns a Decision with action="abort" and the interpretation reason.
→ Checks whether the interpreted browser state is BrowserState.PAGE_LOADING.
→ If the page is still loading, returns action="wait" with the reason "Page is still loading."
→ Checks whether the interpreted browser state is BrowserState.CAPTCHA.
→ If a CAPTCHA is detected, returns action="request_user" with the reason "CAPTCHA detected."
→ Checks whether the interpreted browser state is BrowserState.ERROR_PAGE.
→ If a browser error page is detected, returns action="retry" with the reason "Browser error detected."
→ If none of the above conditions apply, returns action="continue" using interpretation.reason as the decision reason.

CONNECTIONS:

Input:
→ Receives task and interpretation from the caller.

Browser state:
→ Uses BrowserState values to determine whether execution should wait, request user intervention, retry, or continue.

Decision output:
→ Creates and returns a Decision object describing the next action.

Possible decisions:
→ abort
→ wait
→ request_user
→ retry
→ continue

ROLE IN PROJECT:

Acts as a decision layer between task interpretation and subsequent execution.
→ Converts interpretation results and browser state into a structured Decision object.

85
***

86. FILE: planner_validator.py
PATH: modules/agents/planner_validator.py

WORKFLOW:

The file defines PlannerValidator, which validates planner output before it is accepted for further processing.

validate(plan)
→ Receives a planner result.

→ If plan is None:
  → Returns valid=False.
  → Sets reason to "Planner returned no plan."

→ If plan is a dictionary:
  → Reads the dictionary's "status" value.
  → If status is "conversation", "clarification", or "unsupported":
    → Returns valid=True.
  → For any other dictionary status:
    → Returns valid=False.
    → Sets reason to "Planner returned an unknown response."

→ If plan is not None and is not a dictionary:
  → Iterates through plan.tasks.

→ For each task:
  → Calls has_capability(task.intent, task.target).
  → If the capability does not exist:
    → Immediately returns valid=False.
    → Includes reason="Capability does not exist."
    → Includes the task's intent and target.

→ If every task passes the capability check:
  → Returns valid=True.

CONNECTIONS:

Planner output:
→ Receives either a dictionary response or an object containing tasks.

Capability validation:
→ Checks every planned task against the capability registry using its intent and target.

Validation output:
→ Returns a dictionary describing whether the planner result is valid.
→ Invalid results may include a reason, intent, and target.

ROLE IN PROJECT:

Acts as a validation layer between the planner and later plan/task processing.
→ Ensures structured planner responses have recognized statuses.
→ Ensures executable plan tasks reference capabilities that exist in the capability registry.

86
***

87. FILE: keyboard_controller.py
PATH: modules/automation/keyboard_controller.py

WORKFLOW:

The file provides direct keyboard-control functions using PyAutoGUI.

type_text(text)
→ Receives text to type.
→ Calls pyautogui.write(text) to simulate keyboard typing.
→ Returns {"success": True}.

press_key(key)
→ Receives a keyboard key.
→ Calls pyautogui.press(key) to simulate pressing that key.
→ Returns {"success": True}.

hotkey(*keys)
→ Receives one or more keys.
→ Calls pyautogui.hotkey(*keys) to simulate a keyboard shortcut.
→ Returns {"success": True}.

CONNECTIONS:

Input:
→ Receives text or key values from the caller.

Automation:
→ Uses PyAutoGUI to send keyboard input to the active desktop application.

Output:
→ Each function returns a success dictionary after the PyAutoGUI call completes.

ROLE IN PROJECT:

Provides low-level keyboard automation primitives for RUBY.
→ Handles text typing, individual key presses, and multi-key shortcuts.
→ Does not contain task planning, target selection, or verification logic.

87
***

88. FILE: mouse_controller.py
PATH: modules/automation/mouse_controller.py

WORKFLOW:

The file provides low-level mouse-control functions using PyAutoGUI.

get_mouse_position()
→ Calls pyautogui.position() to obtain the current mouse coordinates.
→ Returns {"success": True, "x": x, "y": y}.

move_mouse(x, y)
→ Receives target x and y coordinates.
→ Calls pyautogui.moveTo(x, y, duration=0.1).
→ Moves the mouse to the specified position over 0.1 seconds.
→ Returns {"success": True}.

left_click(x=None, y=None)
→ Optionally receives x and y coordinates.
→ Calls pyautogui.click() at the supplied coordinates.
→ Returns {"success": True}.

right_click(x=None, y=None)
→ Optionally receives x and y coordinates.
→ Calls pyautogui.rightClick() at the supplied coordinates.
→ Returns {"success": True}.

double_click(x=None, y=None)
→ Optionally receives x and y coordinates.
→ Calls pyautogui.doubleClick() at the supplied coordinates.
→ Returns {"success": True}.

scroll(amount)
→ Receives a scroll amount.
→ Calls pyautogui.scroll(amount).
→ Returns {"success": True}.

CONNECTIONS:

Input:
→ Receives mouse coordinates or scroll values from callers.

Automation:
→ Uses PyAutoGUI to interact with the desktop mouse.

Output:
→ Mouse-position queries return coordinates.
→ Mouse-control operations return a success dictionary.

ROLE IN PROJECT:

Provides low-level mouse automation primitives for RUBY.
→ Handles mouse position retrieval, movement, clicking, double-clicking, right-clicking, and scrolling.
→ Does not perform target detection, planning, or verification itself.

88
***

89. FILE: python_runner.py
PATH: modules/automation/python_runner.py

WORKFLOW:

The file provides a function for executing a Python file through a subprocess.

run_python_file(file_name)
→ Receives the Python file name/path to execute.
→ Calls subprocess.run() with ["python3", file_name].
→ Captures standard output and standard error.
→ Enables text mode so stdout and stderr are returned as strings.
→ Checks result.returncode.
→ Sets success=True when the subprocess exits with return code 0.
→ Sets success=False when the subprocess exits with a non-zero return code.
→ Returns success status together with stdout and stderr.
→ If an exception occurs while starting or executing the subprocess:
  → Returns success=False.
  → Returns the exception message in the "error" field.

CONNECTIONS:

Input:
→ Receives a Python file path/name from the caller.

Process execution:
→ Launches a separate "python3" subprocess to execute the supplied file.

Output:
→ Successful or failed execution status.
→ Captured stdout and stderr.
→ Exception information when subprocess invocation raises an exception.

ROLE IN PROJECT:

Provides a low-level Python-file execution capability for RUBY.
→ Responsible only for launching the Python subprocess and collecting its execution result.
→ Does not perform planning, validation, or interpretation of the executed program's output.

89
***

90. FILE: window_session.py
PATH: modules/automation/window_session.py

WORKFLOW:

The file provides a helper for focusing a window and then retrieving the active window.

focus_and_lock(title)
→ Receives a window title.
→ Calls focus_window(title) to focus the requested window.
→ Checks the returned result's "success" field.
→ If focusing fails, immediately returns the focus result without continuing.
→ If focusing succeeds, waits for 1 second using time.sleep().
→ Calls get_active_window_id() to retrieve the currently active window ID.
→ Returns the result from get_active_window_id().

CONNECTIONS:

Input:
→ Receives a window title.

Window control:
→ Uses focus_window() to activate the requested window.
→ Uses get_active_window_id() to obtain the active window after focusing.

Timing:
→ Waits 1 second between focusing the window and retrieving the active window ID.

Output:
→ Returns either the failed focus result or the active-window result.

ROLE IN PROJECT:

Provides a small window-session helper that combines window focusing with active-window identification.
→ It does not itself perform window manipulation; it coordinates functions from window_controller.py.

90
***

91. FILE: warmup.py
PATH: modules/llm/warmup.py

WORKFLOW:

warmup_models()
→ Iterates through the configured local Ollama models:
  - qwen2.5:7b
  - llama3.2:3b

→ Sends a POST request to the local Ollama generation API for each model.

→ Uses the prompt "hi" to trigger model generation.

→ Sets keep_alive to "30m", keeping the loaded model available for 30 minutes.

→ Sets stream to False, requesting a non-streaming response.

→ The function completes after sending the warmup requests for both models.

FUNCTIONS:

warmup_models()
→ Sends a warmup generation request to each configured Ollama model.

CONNECTIONS:

warmup_models()
→ Local Ollama API
→ http://localhost:11434/api/generate

→ Uses the requests library to communicate with the local Ollama server.

→ Warms up:
  qwen2.5:7b
  llama3.2:3b

BACKGROUND SYSTEMS:

Ollama
→ Provides the local LLM generation endpoint used by this module.

ROLE IN PROJECT:

Provides model warmup functionality for RUBY's local LLM environment.

It initializes the configured Ollama models by sending a small generation request before they are needed by other LLM components.

91
***

92. FILE: accessibility_reader.py
PATH: modules/perception/accessibility_reader.py

WORKFLOW:

AccessibilityReader.read(app)
→ Uses find_application(app) to locate the accessibility application object.

→ If no application is found, returns an empty list.

→ Uses find_active_document(application) to obtain the currently active document.

→ Uses get_ui_elements(document) to retrieve UI elements from the active document.

→ Iterates through all retrieved UI elements.

→ Extracts the element's "name" field.

→ Skips elements whose name is missing, empty, or becomes empty after stripping whitespace.

→ Extracts the element's "role" field.

→ Keeps only elements whose role is contained in DOCUMENT_ROLES:
  - document web
  - heading
  - paragraph
  - text
  - static

→ Appends the cleaned element names to the text list.

→ Creates a TextCleaner instance.

→ Passes the collected text list to TextCleaner.clean().

→ Returns the cleaned text result.

FUNCTIONS:

AccessibilityReader.read(app)
→ Reads document-oriented text from the active accessibility document of the specified application and returns the cleaned text.

CONNECTIONS:

AccessibilityReader.read(app)
→ modules.automation.accessibility.find_application()
→ Locates the requested application.

AccessibilityReader.read()
→ modules.automation.accessibility.find_active_document()
→ Retrieves the application's active document.

AccessibilityReader.read()
→ modules.automation.accessibility.get_ui_elements()
→ Retrieves UI elements from the active document.

AccessibilityReader.read()
→ modules.perception.text_cleaner.TextCleaner
→ Cleans the collected document text.

BACKGROUND SYSTEMS:

Accessibility system
→ Provides application, document, and UI-element information through the accessibility automation layer.

ROLE IN PROJECT:

Acts as a perception reader for document-oriented accessibility content.

It extracts textual content from accessibility UI elements, filters the content to document-related roles, and passes the resulting text through TextCleaner before returning it.

92
***

93. FILE: browser_observer.py
PATH: modules/perception/browser_observer.py

WORKFLOW:

BrowserObserver.__init__()
→ Creates a PerceptionManager instance and stores it in self.perception.

→ Creates an ObservationBuilder instance and stores it in self.builder.

BrowserObserver.observe()
→ Calls self.perception.observe_page("firefox") to obtain page elements from Firefox.

→ Passes the returned elements to self.builder.build(elements).

→ Returns the observation produced by ObservationBuilder.

FUNCTIONS:

BrowserObserver.__init__()
→ Initializes the perception manager and observation builder used by the observer.

BrowserObserver.observe()
→ Observes the Firefox page through PerceptionManager and converts the returned elements into an observation through ObservationBuilder.

CONNECTIONS:

BrowserObserver
→ modules.perception.manager.PerceptionManager
→ Provides page-level perception through observe_page("firefox").

BrowserObserver
→ modules.perception.observation_builder.ObservationBuilder
→ Converts the perceived page elements into the final observation.

ROLE IN PROJECT:

Acts as a browser-specific perception wrapper.

It connects the generic PerceptionManager to the ObservationBuilder and currently targets Firefox explicitly.

93
***

94. FILE: observation_builder.py
PATH: modules/perception/observation_builder.py

WORKFLOW:

ObservationBuilder.build(elements)
→ Creates a new Observation object.

→ Stores the complete elements list in observation.accessibility_tree.

→ Iterates through every element.

→ Extracts the element's "name" field, defaulting to an empty string if absent.

→ Extracts the element's "role" field, defaulting to an empty string and converting it to lowercase.

→ Skips elements that do not have a name.

→ Adds each named element to observation.visible_text.

→ Classifies the element according to its role:

  Button roles:
  → "push button"
  → "toggle button"
  → "check box"
  → "radio button"
  → "menu item"
  → Adds the element name to observation.buttons.

  Link role:
  → "link"
  → Adds the element name to observation.links.

  Heading role:
  → "heading"
  → Adds the element name to observation.headings.

  Input roles:
  → "entry"
  → "password text"
  → "combo box"
  → Adds the element name to observation.inputs.

  Other roles:
  → Adds the element name to observation.page_text.

→ Removes duplicate entries from buttons, links, headings, inputs, page_text, and visible_text while preserving dictionary-based insertion order.

→ Returns the completed Observation object.

FUNCTIONS:

ObservationBuilder.build(elements)
→ Converts a list of accessibility elements into an Observation object containing the accessibility tree and categorized textual information.

CONNECTIONS:

ObservationBuilder.build()
→ core.observation.Observation
→ Creates and populates the observation structure.

Input:
→ Accessibility elements containing fields such as "name" and "role".

Output:
→ Observation object containing:
  - accessibility_tree
  - visible_text
  - buttons
  - links
  - headings
  - inputs
  - page_text

ROLE IN PROJECT:

Acts as the transformation layer between raw accessibility elements and the structured Observation representation used by RUBY's perception system.

It categorizes UI elements by accessibility role and organizes their names into observation fields for downstream perception or browser interaction logic.

94
***

95. FILE: perception_manager.py
PATH: modules/perception/perception_manager.py

WORKFLOW:

PerceptionManager.__init__(interval=5)
→ Stores the supplied monitoring interval in self.interval.
→ Sets self.running to True.

PerceptionManager.run()
→ Continues running while self.running is True.
→ Calls check_internet() on each iteration.
→ Waits for self.interval seconds using time.sleep().
→ Repeats the internet check and sleep cycle.

PerceptionManager.stop()
→ Sets self.running to False.
→ Causes the run() loop to terminate after its current iteration reaches the loop condition.

FUNCTIONS:

PerceptionManager.__init__(interval=5)
→ Initializes the perception manager with a monitoring interval and enables its running state.

PerceptionManager.run()
→ Continuously checks internet connectivity and waits for the configured interval between checks.

PerceptionManager.stop()
→ Disables the running state so the monitoring loop can stop.

CONNECTIONS:

PerceptionManager.run()
→ modules.perception.internet_sensor.check_internet()
→ Performs the internet connectivity check.

PerceptionManager.run()
→ Python time.sleep()
→ Controls the delay between connectivity checks.

ROLE IN PROJECT:

Provides a continuous perception/monitoring loop focused on internet connectivity.

In the current source, this PerceptionManager implementation is specifically an internet-status monitor. It does not itself implement page observation or accessibility-element extraction.

95
***

96. FILE: capability_registry.py
PATH: core/capability_registry.py

WORKFLOW:

Global capabilities
→ Stores RUBY's registered capabilities in a dictionary.

register_capability(intent, target=None)
→ Checks whether the intent already exists in capabilities.
→ If the intent does not exist, initializes it with an empty list.
→ If target is provided, appends the target to the intent's capability list.
→ If target is not provided, sets the intent's capability value to True.

has_capability(intent, target=None)
→ Checks whether the requested intent exists.
→ If the intent does not exist, returns False.
→ Retrieves the registered capability for the intent.
→ If the capability is True, returns True regardless of target.
→ If target is not provided while the capability is target-specific, returns False.
→ Otherwise checks whether the requested target exists in the registered target list.
→ Returns the resulting boolean.

show_capabilities()
→ Returns the complete capabilities dictionary.

FUNCTIONS:

register_capability(intent, target=None)
→ Registers an intent either as a general capability or as a capability associated with a specific target.

has_capability(intent, target=None)
→ Checks whether RUBY has the requested intent capability, optionally for a specific target.

show_capabilities()
→ Returns all currently registered capabilities.

CONNECTIONS:

core/register_capabilities.py
→ register_capability()
→ Populates the global capabilities registry during capability registration.

modules/agents/planner_validator.py
→ has_capability()
→ Validates whether planned tasks correspond to registered capabilities.

core/register_capabilities.py
→ capabiliti*es
→ Accesses the global registry directly.

ROLE IN PROJECT:

Acts as the central registry for one of RUBY's capability systems.

It stores supported intents and, when applicable, the targets associated with those intents. Other components can query this registry to determine whether a capability is available before execution.

96
***

97. FILE: base_agent.py
PATH: modules/agents/base_agent.py

WORKFLOW:

BaseAgent.__init__(name)
→ Stores the supplied agent name in self.name.

BaseAgent.log(message)
→ Prints the message prefixed with the agent's name.

BaseAgent.initialize()
→ Calls self.log() with "Initialized.".

BaseAgent.shutdown()
→ Calls self.log() with "Shutdown.".

FUNCTIONS:

BaseAgent.__init__(name)
→ Initializes the agent with a name.

BaseAgent.log(message)
→ Prints a standardized agent-prefixed log message.

BaseAgent.initialize()
→ Logs that the agent has been initialized.

BaseAgent.shutdown()
→ Logs that the agent has been shut down.

CONNECTIONS:

MonitorAgent
→ Inherits from BaseAgent and uses self.log() for event logging.

GoalRetryAgent
→ Inherits from BaseAgent and uses self.log() for active-goal logging.

ROLE IN PROJECT:

Provides the common base functionality for RUBY agents.

It supplies agent naming and basic initialization, shutdown, and logging behavior that can be inherited by specialized agent classes.

97
***

98. FILE: goal_manager.py
PATH: core/goal_manager.py

WORKFLOW:

Global active_goals
→ Stores the goals currently managed by RUBY.

add_goal(goal, priority=5)
→ Creates a new goal record containing:
  - goal
  - status = "active"
  - attempts = 0
  - priority
→ Appends the goal record to active_goals.
→ Prints a message indicating that the goal was added.

complete_goal(goal)
→ Iterates through active_goals.
→ Finds entries whose "goal" matches the supplied goal.
→ Changes their status to "completed".
→ Prints a completion message.

fail_goal(goal)
→ Iterates through active_goals.
→ Finds entries whose "goal" matches the supplied goal.
→ Increments their "attempts" counter.
→ Prints a failed-attempt message.
→ The goal remains in the active state.

get_active_goals()
→ Filters active_goals for entries whose status is "active".
→ Returns the matching goal records.

FUNCTIONS:

add_goal(goal, priority=5)
→ Adds a new active goal with an initial attempt count of zero and the supplied priority.

complete_goal(goal)
→ Marks the matching goal as completed.

fail_goal(goal)
→ Records another failed attempt for the matching goal without changing its active status.

get_active_goals()
→ Returns all goal records that currently have status "active".

CONNECTIONS:

modules/agents/goal_retry_agent.py
→ get_active_goals()
→ Retrieves goals that are still active for the retry loop.

Goal records
→ Stored directly in the global active_goals list.

ROLE IN PROJECT:

Acts as RUBY's basic goal-state manager.

It maintains active goals, their status, attempt counts, and priorities, and provides the goal operations used by the goal retry system.

98
***

99. FILE: text_cleaner.py
PATH: modules/perception/text_cleaner.py

WORKFLOW:

TextCleaner.IGNORE
→ Defines a set of UI/system phrases that should be removed from extracted text.

TextCleaner.clean(lines)
→ Creates an empty cleaned list and a set for tracking already-seen text.

→ Iterates through each line.

→ Removes leading and trailing whitespace.

→ Skips empty lines.

→ Converts the line to lowercase for filtering and duplicate detection.

→ Skips lines that exactly match an entry in IGNORE.

→ Skips lines shorter than 3 characters.

→ Skips lines whose lowercase form has already been processed.

→ Records the lowercase form in seen.

→ Adds the original, stripped line to cleaned.

→ Returns the cleaned list.

FUNCTIONS:

TextCleaner.clean(lines)
→ Filters extracted text by removing ignored UI phrases, very short lines, and case-insensitive duplicates while preserving the original text casing.

CONNECTIONS:

modules/perception/accessibility_reader.py
→ TextCleaner.clean()
→ Passes extracted document text to this cleaner before returning it.

Input:
→ A list of text lines.

Output:
→ A filtered list of unique, non-empty text lines.

ROLE IN PROJECT:

Acts as a text post-processing component in RUBY's perception system.

It removes known interface/system text and duplicate content from text extracted through accessibility perception.

99
***

100. FILE: observation.py
PATH: core/observation.py

WORKFLOW:

Observation.__init__()
→ Initializes a new observation with success set to True.

→ Initializes window information:
  - window_title = None
  - window_id = None

→ Initializes page information:
  - url = None
  - page_title = None
  - page_text = []
  - buttons = []
  - links = []
  - headings = []
  - inputs = []
  - visible_text = []

→ Initializes OCR and accessibility information:
  - ocr_text = None
  - accessibility_tree = None

→ Records the creation time using datetime.now() in timestamp.

Observation.__repr__()
→ Produces a compact string representation containing the observation URL and page title.

FUNCTIONS:

Observation.__init__()
→ Creates and initializes the complete observation data structure used to represent the current perceived state.

Observation.__repr__()
→ Returns a readable representation in the form of Observation(url=..., title=...).

CONNECTIONS:

modules/perception/observation_builder.py
→ Creates an Observation instance and populates its accessibility_tree, visible_text, buttons, links, headings, inputs, and page_text fields.

Observation fields
→ Provide structured storage for window state, page information, extracted text, OCR information, and accessibility information.

ROLE IN PROJECT:

Acts as the core data structure for RUBY's perception observations.

It provides a common container in which different perception systems can store information about the currently observed window, page, UI elements, OCR text, and accessibility tree.

100
***

101. FILE: internet_sensor.py
PATH: modules/perception/internet_sensor.py

WORKFLOW:
check_internet()
→ Attempts to create a network connection to 8.8.8.8 on port 53 with a 2-second timeout.
→ If the connection succeeds, updates the blackboard state "internet_available" to True.
→ If an OSError occurs, updates the blackboard state "internet_available" to False.

FUNCTIONS:
check_internet()
→ Checks whether a network connection can be established.
→ Uses socket.create_connection(("8.8.8.8", 53), timeout=2).
→ Stores the resulting internet availability state through set_state().

CONNECTIONS:
PerceptionManager
→ Calls check_internet() during its monitoring loop.

check_internet()
→ Calls core.blackboard.set_state()
→ Writes the "internet_available" state as True or False.

BACKGROUND SYSTEMS:
Uses the blackboard system to expose the current internet availability state.
The source provided does not show how the blackboard state is later consumed.

ROLE IN PROJECT:
Provides a simple internet-connectivity sensor for RUBY's perception/background monitoring system.
It converts the result of a network connectivity check into the shared "internet_available" state.

101
***

102. FILE: blackboard.py
PATH: core/blackboard.py

WORKFLOW:
The module maintains a shared in-memory dictionary named blackboard.

set_state(key, value)
→ Stores or updates a value in the shared blackboard dictionary using the provided key.

get_state(key)
→ Retrieves the value associated with the provided key.
→ Returns None when the key does not exist.

remove_state(key)
→ Checks whether the key exists in the blackboard.
→ Removes the key and its associated value when present.

show_blackboard()
→ Returns the complete current blackboard dictionary.

FUNCTIONS:
set_state(key, value)
→ Writes a key-value pair into the shared blackboard.

get_state(key)
→ Reads a value from the blackboard.

remove_state(key)
→ Removes a key from the blackboard if it exists.

show_blackboard()
→ Returns the complete blackboard contents.

CONNECTIONS:
modules/perception/internet_sensor.py
→ Uses set_state() to store "internet_available" as True or False.

Other modules
→ Can use get_state(), remove_state(), or show_blackboard() to access or modify shared runtime state.

BACKGROUND SYSTEMS:
The blackboard is a module-level Python dictionary.
Its state exists in memory for the lifetime of the Python process.

ROLE IN PROJECT:
Provides a shared in-memory state store for RUBY.
It allows independent modules to publish and retrieve runtime state without directly depending on each other's internal implementation.

102
***

103. FILE: long_term_memory.py
PATH: modules/memory/long_term_memory.py

WORKFLOW:
The module maintains persistent key-value memory using a JSON file.

MEMORY_FILE
→ Defines the storage location as data/long_term_memory.json.

memory_data
→ Holds the currently loaded memory contents in an in-memory dictionary.

load_memory()
→ Checks whether the memory file exists.
→ If the file does not exist, resets memory_data to an empty dictionary and returns.
→ If the file exists, opens it and attempts to load its JSON contents into memory_data.
→ If the JSON is invalid, resets memory_data to an empty dictionary.

save_memory()
→ Opens the memory file for writing.
→ Serializes the current memory_data dictionary into JSON.
→ Writes the JSON with an indentation level of 4.

remember(key, value)
→ Stores or updates a key-value pair in memory_data.
→ Calls save_memory() immediately to persist the updated memory.

recall(key)
→ Retrieves the value associated with the requested key.
→ Returns None if the key does not exist.

FUNCTIONS:
load_memory()
→ Loads persistent memory from data/long_term_memory.json into memory_data.

save_memory()
→ Writes the current memory_data dictionary to the JSON memory file.

remember(key, value)
→ Adds or updates a memory entry and immediately saves it to disk.

recall(key)
→ Retrieves a stored memory value by key.

CONNECTIONS:
core/bootstrap.py
→ Imports load_memory() and uses it during runtime initialization.

remember()
→ Updates memory_data and persists the change through save_memory().

recall()
→ Reads values from the in-memory memory_data dictionary.

BACKGROUND SYSTEMS:
Persistent storage
→ data/long_term_memory.json is used as the backing storage.

In-memory state
→ memory_data holds the currently loaded memory during runtime.

ROLE IN PROJECT:
Provides RUBY with a simple persistent key-value memory mechanism.
It loads saved memory during startup and allows individual values to be stored and retrieved during runtime.

103
***

104. FILE: open_url.py
PATH: modules/capabilities/browser/open_url.py

WORKFLOW:
BrowserOpenURLCapability
→ Extends the base Capability class.
→ Provides the capability lifecycle for opening a URL in the browser.

prepare(step, mission)
→ Checks whether a mission is provided.
→ If a mission exists, stores step.query in the mission context under the key "url".

build_plan(step, mission)
→ Reads the URL from step.query.
→ Returns None when no URL is provided.
→ Adds "https://" when the URL does not already start with "http://" or "https://".
→ Creates a Task named "Open URL".
→ Assigns the capability identifier "browser.open_url".
→ Stores the normalized URL in the task parameters.
→ Creates a Plan with the goal "Open <url>".
→ Adds the URL-opening task to the plan.
→ Returns the constructed plan.

execute(task, mission)
→ Retrieves the URL from task.parameters.
→ Returns a failed result when no URL is provided.
→ Otherwise calls modules/skills/open_url.py: open_url().
→ Returns the result produced by open_url().

observe()
→ Returns None.
→ This capability does not perform a separate observation step.

interpret(observation)
→ Returns the observation unchanged.

decide(interpretation, mission)
→ Returns the interpretation unchanged.
→ No additional decision logic is implemented here.

apply_result(mission, interpretation)
→ Returns the interpretation unchanged.
→ No additional result-processing logic is implemented here.

cleanup(mission)
→ Performs no operation.

FUNCTIONS:
prepare(step, mission)
→ Stores the requested URL in the mission context when a mission is available.

build_plan(step, mission)
→ Converts a URL request into a Plan containing one browser.open_url Task.

execute(task, mission)
→ Executes the URL-opening task through the open_url skill.

observe()
→ Returns None.

interpret(observation)
→ Passes the observation through unchanged.

decide(interpretation, mission)
→ Passes the interpretation through unchanged.

apply_result(mission, interpretation)
→ Passes the interpretation through unchanged.

cleanup(mission)
→ Does nothing.

CONNECTIONS:
core/bootstrap.py
→ Registers BrowserOpenURLCapability as the "browser.open_url" capability.

BrowserOpenURLCapability.build_plan()
→ Creates core.task.Task and core.plan.Plan objects.

BrowserOpenURLCapability.execute()
→ Calls modules/skills/open_url.py: open_url() to perform the actual URL-opening operation.

BrowserOpenURLCapability
→ Inherits the capability interface from modules/capabilities/base.py.

BACKGROUND SYSTEMS:
Mission context
→ prepare() can store the requested URL under the "url" key.

Browser URL execution
→ The actual browser operation is delegated to the open_url skill.

ROLE IN PROJECT:
Provides RUBY's capability-level implementation for opening a URL.
It converts a requested URL into a standardized browser.open_url task and delegates the actual browser operation to the open_url skill.

104
***

105. FILE: actions.py
PATH: modules/capabilities/screen/actions.py

WORKFLOW:
ScreenCapability
→ Initializes a PerceptionManager, ReasoningAgent, and UIAgent.
→ Provides planning and execution for screen-based actions including scrolling, clicking text, double-clicking text, right-clicking text, and typing at detected text.

__init__()
→ Creates a PerceptionManager for screen/application observation.
→ Creates a ReasoningAgent for semantic UI target selection.
→ Creates a UIAgent for UI interaction.
→ Initializes last_execution to None.

prepare(step, mission)
→ Performs no operation.

build_plan(step, mission)
→ Reads step.target and creates an appropriate Plan based on the requested screen action.

When target == "scroll":
→ Reads step.query as the scroll direction or numeric amount.
→ "down" becomes -5.
→ "up" becomes 5.
→ A numeric query is converted to an integer amount.
→ Invalid non-numeric directions return None.
→ Creates an ActionQueue containing a scroll Action.
→ Creates a Task named "Scroll" using the ActionQueue.
→ Creates and returns a Plan with goal "Scroll screen".

When target == "click_text":
→ Reads and strips the target text.
→ Returns None if the text is empty.
→ Creates a screen.click_text Task containing the text and the mission application's value when available.
→ Creates and returns a Plan for clicking the requested text.

When target == "double_click_text":
→ Reads and strips the target text.
→ Returns None if the text is empty.
→ Creates a screen.double_click_text Task.
→ Creates and returns a Plan for double-clicking the requested text.

When target == "right_click_text":
→ Reads and strips the target text.
→ Returns None if the text is empty.
→ Creates a screen.right_click_text Task.
→ Creates and returns a Plan for right-clicking the requested text.

When target == "type_at_text":
→ Requires "|" in step.query.
→ Splits the query into text_to_find and text_to_type.
→ Strips both values.
→ Returns None when text_to_find is empty.
→ Creates a screen.type_at_text Task containing both values.
→ Creates and returns a Plan for typing into the requested text location.

For any other target:
→ Returns None.

execute(task, mission)
→ Reads the capability identifier and task parameters.
→ Routes execution according to the task capability.

For "screen.scroll":
→ Calls mouse_controller.scroll() with the requested amount.

For "screen.click_text":
→ Reads the target text.
→ Gets the current world state.
→ Retrieves the active application from the "active_app" state.
→ Returns a failure result if no active application exists.
→ Uses PerceptionManager.observe(app_name) to obtain UI elements.
→ Uses ReasoningAgent.find_semantic_target() to identify the best semantic UI target for clicking.
→ Returns the semantic reasoning result if target selection fails.
→ Passes the selected element to UIAgent.click().
→ On successful clicking, adds method, target, semantic result, and score information to the result.
→ Returns the final result.

For "screen.double_click_text":
→ Calls double_click_text() with the requested text.

For "screen.right_click_text":
→ Calls right_click_text() with the requested text.

For "screen.type_at_text":
→ Calls type_at_text() with the text to find and text to type.

For an unknown capability:
→ Returns a failed result containing the unknown capability identifier.

observe()
→ Gets the current world state.
→ Retrieves the active application.
→ If no active application exists, prints a message and returns None.
→ Otherwise prints the application being observed.
→ Calls PerceptionManager.observe(app_name).
→ Returns the resulting observation.

interpret(observation)
→ Returns the observation unchanged.

decide(interpretation, mission)
→ Creates a local Decision object.
→ Sets action to "continue".
→ Sets reason to "Screen action completed."
→ Returns the Decision object.

apply_result(mission, decision)
→ Converts the decision into a dictionary containing action and reason.
→ Returns the dictionary.

cleanup(mission)
→ Performs no operation.

FUNCTIONS:
__init__()
→ Initializes the perception, reasoning, and UI interaction components.

prepare(step, mission)
→ No operation.

build_plan(step, mission)
→ Converts a screen-action request into a Plan containing the appropriate Task or ActionQueue.

execute(task, mission)
→ Executes the requested screen capability and routes it to the corresponding automation or semantic UI mechanism.

observe()
→ Observes the currently active application through PerceptionManager.

interpret(observation)
→ Passes the observation through unchanged.

decide(interpretation, mission)
→ Produces a continuation decision indicating that the screen action completed.

apply_result(mission, decision)
→ Converts the decision into a result dictionary.

cleanup(mission)
→ No operation.

CONNECTIONS:
core/bootstrap.py
→ Registers ScreenCapability as the screen capability implementation.

core/plan.py
→ Used to construct execution plans.

core/task.py
→ Used to construct screen-action tasks.

core/action.py
→ Used to construct the scroll action.

core/action_queue.py
→ Stores the scroll Action before it is attached to a Task.

core/world_state.py
→ Provides the active application through get_state().

modules/perception/manager.py
→ Provides application/UI observation through PerceptionManager.observe().

modules/agents/reasoning_agent.py
→ Selects semantic UI targets for screen.click_text.

modules/agents/ui_agent.py
→ Performs the semantic UI click on the selected element.

modules/automation/mouse_controller.py
→ Performs scrolling.

modules/automation/screen_actions.py
→ Provides text-based click, double-click, right-click, and typing operations.

BACKGROUND SYSTEMS:
World state
→ The active application is obtained from the shared world state using the "active_app" key.

Perception
→ ScreenCapability can observe the active application through PerceptionManager.

Semantic UI reasoning
→ click_text uses ReasoningAgent to select a suitable UI element before UIAgent performs the click.

ROLE IN PROJECT:
Provides RUBY's capability-level interface for screen interaction.
It converts screen commands into executable plans and tasks, then routes execution either through semantic UI reasoning or direct screen automation.

105
***

106. FILE: screen_actions.py
PATH: modules/automation/screen_actions.py

WORKFLOW:
This module provides low-level screen interaction functions that combine accessibility-based UI detection with OCR fallback.

normalize_ocr_text(text)
→ Strips surrounding whitespace and quote characters.
→ Converts the text to lowercase.
→ Produces a normalized form for OCR text comparison.

find_all_text(text, image_path)
→ Reads OCR bounding boxes from the supplied image using read_screen_boxes().
→ Normalizes the requested text and each OCR candidate.
→ Finds exact normalized text matches.
→ Converts each matching bounding box into its center coordinates.
→ Returns a list of matching text/position dictionaries.

find_accessibility_text(text, app="Firefox")
→ Creates a PerceptionManager.
→ Observes the specified application.
→ Normalizes the requested target text.
→ Examines each observed accessibility element.
→ Rejects elements without names or valid bounds.
→ Rejects elements that are not showing, visible, or enabled.
→ Creates candidate records containing text, center coordinates, source, role, bounds, and states.
→ Separates exact matches from partial matches.
→ Prefers exact matches when available.
→ Sorts candidates by interactive role priority.
→ Selects the highest-priority candidate.
→ Returns the selected accessibility candidate or a failed result.

find_text(text, image_path)
→ First attempts to locate the requested text through accessibility.
→ If accessibility succeeds, returns the accessibility result.
→ If accessibility fails, uses OCR through find_all_text().
→ Returns the first OCR match when available.
→ Marks the fallback result with source="ocr".

click_text(text, window_id=None, app="firefox", delay=0.5)
→ Resolves the application window when a window ID is not provided.
→ Attempts accessibility-based text detection first.
→ If accessibility finds the target, moves the mouse to the returned coordinates and performs one left click.
→ If accessibility fails, captures the target window.
→ If the capture fails, attempts to reacquire the application window and capture it again.
→ Uses find_text() to locate the target in the captured image.
→ Returns failure when the target cannot be located.
→ Uses accessibility coordinates directly as global screen coordinates.
→ Converts OCR window-relative coordinates into global screen coordinates using the captured window position.
→ Moves the mouse to the calculated position.
→ Performs one left click.
→ Waits for the configured delay.
→ Returns the click result with coordinates, source, and verified=False.
→ Verification is explicitly left outside this low-level function.

screenshot(window_id=None)
→ Captures the full screen when no window ID is supplied.
→ Captures the specified window when a window ID is supplied.
→ Returns None when the capture operation fails.
→ Otherwise returns the capture result.

double_click_text(text)
→ Captures a screenshot.
→ Uses find_text() to locate the requested text.
→ Returns the failed search result when the text is not found.
→ Moves the mouse to the detected coordinates.
→ Performs a double click.
→ Returns a successful result.

right_click_text(text)
→ Captures a screenshot.
→ Uses find_text() to locate the requested text.
→ Returns the failed search result when the text is not found.
→ Moves the mouse to the detected coordinates.
→ Performs a right click.
→ Returns a successful result.

type_at_text(text_to_find, text_to_type, window_id=None)
→ Retrieves and prints the active window ID.
→ Calls click_text() to locate and click the requested text.
→ Returns the click failure if the click fails.
→ Waits briefly after the click.
→ Types the supplied text using type_text().
→ Returns a successful result.

FUNCTIONS:
normalize_ocr_text(text)
→ Normalizes text for OCR comparison.

find_all_text(text, image_path)
→ Finds exact normalized OCR text matches and returns their center coordinates.

find_accessibility_text(text, app="Firefox")
→ Searches observed accessibility elements for an exact or partial visible/enabled match.

find_text(text, image_path)
→ Performs accessibility-first text detection with OCR fallback.

click_text(text, window_id=None, app="firefox", delay=0.5)
→ Finds text and performs one left click using accessibility or OCR coordinates.

screenshot(window_id=None)
→ Captures either the full screen or a specific window.

double_click_text(text)
→ Finds text and performs a double click.

right_click_text(text)
→ Finds text and performs a right click.

type_at_text(text_to_find, text_to_type, window_id=None)
→ Finds and clicks text, then types the requested text.

CONNECTIONS:
modules/capabilities/screen/actions.py
→ Imports click_text, double_click_text, right_click_text, and type_at_text from this module.

modules/automation/mouse_controller.py
→ Provides mouse movement and click operations used by this module.

modules/automation/keyboard_controller.py
→ Provides text typing for type_at_text().

modules/vision/screen_capture.py
→ Provides full-screen capture for screenshot().

modules/vision/window_capture.py
→ Provides window-specific capture for screenshot().

modules/vision/ocr.py
→ Provides OCR bounding-box detection through read_screen_boxes().

modules/automation/window_controller.py
→ Provides application window lookup and active-window identification.

modules/perception/manager.py
→ Provides accessibility/application observation for find_accessibility_text().

BACKGROUND SYSTEMS:
Accessibility detection
→ Accessibility information is attempted before OCR when locating text.

OCR fallback
→ OCR is used when accessibility-based detection cannot find the requested target.

Window coordinate conversion
→ Accessibility coordinates are treated as global screen coordinates.
→ OCR coordinates are treated as relative to the captured window and are adjusted using the window's screen position.

Verification boundary
→ click_text() returns verified=False and leaves verification to an external system.

ROLE IN PROJECT:
Provides RUBY's low-level text-oriented screen automation layer.
It bridges perception and physical UI interaction by locating text through accessibility or OCR and then translating the result into mouse and keyboard actions.
106
***

107. FILE: experience_manager.py
PATH: modules/memory/experience_manager.py

WORKFLOW:
store_experience(command)
→ Stores the supplied command as the "last_command" memory entry.
→ Retrieves the existing "command_usage" dictionary using recall().
→ If no usage dictionary exists, initializes an empty dictionary.
→ Increments the usage count for the supplied command.
→ Stores the updated "command_usage" dictionary back into persistent memory.

FUNCTIONS:
store_experience(command)
→ Records the latest command.
→ Tracks how many times each command has been used.
→ Persists both memory entries through the long-term memory system.

CONNECTIONS:
core/router.py
→ Uses store_experience() to record command experience.

modules/memory/long_term_memory.py
→ remember() stores "last_command" and "command_usage".
→ recall() retrieves the existing "command_usage" data.

BACKGROUND SYSTEMS:
Persistent long-term memory
→ Experience data is stored through the long-term memory JSON system.

ROLE IN PROJECT:
Provides RUBY's command-experience tracking layer.
It records the most recent command and maintains cumulative usage counts for previously executed commands.

107
***

108. FILE: strategy_memory.py
PATH: modules/memory/strategy_memory.py

WORKFLOW:
This module provides persistent JSON-based storage for strategy performance.

load_memory()
→ Opens data/strategy_memory.json in read mode and loads the stored JSON data.
→ If any exception occurs while opening or loading the file, returns an empty dictionary.

save_memory(memory)
→ Opens data/strategy_memory.json in write mode.
→ Serializes the supplied memory dictionary to JSON with 4-space indentation.

record_strategy(strategy, success)
→ Loads the current strategy memory.
→ If the strategy does not already exist, creates an entry with success and failure counters initialized to 0.
→ If success is True, increments the strategy's success counter.
→ If success is False, increments the strategy's failure counter.
→ Saves the updated strategy memory back to the JSON file.

get_best_strategies()
→ Loads the current strategy memory.
→ Sorts strategies by their success count in descending order.
→ Returns the sorted list of strategy entries.

FUNCTIONS:

load_memory()
→ Loads strategy memory from data/strategy_memory.json and returns it.
→ Returns an empty dictionary if loading fails.

save_memory(memory)
→ Persists the supplied strategy memory dictionary to data/strategy_memory.json.

record_strategy(strategy, success)
→ Records whether a particular strategy succeeded or failed by updating its counters.

get_best_strategies()
→ Returns strategies sorted by descending success count.

CONNECTIONS:
→ Reads from and writes to data/strategy_memory.json.
→ Provides strategy-performance data to other modules that import this module.
→ core/intent_executor.py imports this module's functionality.

BACKGROUND SYSTEMS:
→ Persistent strategy memory is stored as a JSON file.
→ Strategy ranking is based only on the recorded success count.

ROLE IN PROJECT:
→ Acts as the persistent strategy-performance memory layer.
→ Allows RUBY to record strategy successes/failures and retrieve strategies ordered by historical success count.

108
***

109. FILE: execution_history.py
PATH: modules/memory/execution_history.py

WORKFLOW:
This module provides persistent storage for execution history using a JSON file.

load_history()
→ Opens data/execution_history.json in read mode.
→ Loads and returns the JSON contents.
→ If any exception occurs while opening or parsing the file, returns an empty list.

save_history(history)
→ Opens data/execution_history.json in write mode.
→ Serializes the supplied history to JSON with 4-space indentation.

record_execution(task, result)
→ Loads the existing execution history.
→ Checks whether task is a dataclass.
→ If task is a dataclass, converts it into a dictionary using asdict().
→ Appends a new execution record containing the current timestamp, task, and result.
→ Saves the updated history to the JSON file.

FUNCTIONS:

load_history()
→ Loads execution history from data/execution_history.json.
→ Returns an empty list if loading fails.

save_history(history)
→ Persists the supplied execution history to data/execution_history.json.

record_execution(task, result)
→ Records one task execution with its timestamp, task data, and execution result.
→ Converts dataclass task objects into dictionaries before storing them.

CONNECTIONS:
→ Reads from and writes to data/execution_history.json.
→ Provides persistent execution-history functionality to modules that import it.
→ core/intent_executor.py imports this module's functionality.

BACKGROUND SYSTEMS:
→ Execution records are stored persistently in JSON format.
→ Each record contains a timestamp, task, and result.

ROLE IN PROJECT:
→ Acts as RUBY's persistent execution-history storage layer.
→ Allows task executions and their results to be recorded for later retrieval.

109
***

110. FILE: telemetry.py
PATH: core/telemetry.py

WORKFLOW:
This module maintains in-memory telemetry statistics for plugin failures, plugin recoveries, intent executions, and execution times.

record_failure(plugin_name)
→ Looks up the failure count for the specified plugin.
→ Increments the count by 1.
→ Stores the updated count in telemetry["plugin_failures"].

record_recovery(plugin_name)
→ Looks up the recovery count for the specified plugin.
→ Increments the count by 1.
→ Stores the updated count in telemetry["plugin_recoveries"].

record_execution(intent)
→ Looks up the execution count for the specified intent.
→ Increments the count by 1.
→ Stores the updated count in telemetry["execution_counts"].

record_execution_time(intent, duration)
→ Stores the supplied duration for the specified intent in telemetry["execution_times"].
→ The stored value replaces any previously recorded duration for that intent.

show_telemetry()
→ Returns the complete telemetry dictionary.

FUNCTIONS:

record_failure(plugin_name)
→ Records one failure for a plugin.

record_recovery(plugin_name)
→ Records one recovery for a plugin.

record_execution(intent)
→ Records one execution for an intent.

record_execution_time(intent, duration)
→ Records the supplied execution duration for an intent.

show_telemetry()
→ Returns the current telemetry data.

CONNECTIONS:
→ Provides telemetry functions to modules that import core.telemetry.
→ core/intent_executor.py imports functionality from this module.

BACKGROUND SYSTEMS:
→ Telemetry is maintained in the module-level telemetry dictionary.
→ The data is in-memory and this file contains no persistence mechanism.

ROLE IN PROJECT:
→ Acts as RUBY's runtime execution telemetry store.
→ Tracks plugin failures, plugin recoveries, intent execution counts, and execution durations.

110
***

111. FILE: project_understanding_agent.py
PATH: modules/agents/project_understanding_agent.py

WORKFLOW:
This module provides project-level understanding by delegating analysis to ArchitectureAgent.

analyze()
→ Creates a new ArchitectureAgent instance.
→ Calls ArchitectureAgent.analyze().
→ Reads the project_summary data returned by the architecture analysis.
→ Extracts the number of Python files from project_summary["python_files"].
→ Extracts the total line count from project_summary["total_lines"].
→ Returns a project-understanding dictionary containing the project type, Python file count, total lines, and a fixed list of major components.

FUNCTIONS:

analyze()
→ Creates ArchitectureAgent.
→ Runs its analyze() method.
→ Builds and returns a summarized project-understanding dictionary.

CONNECTIONS:
→ Imports ArchitectureAgent from modules/agents/architecture_agent.py.
→ Depends on ArchitectureAgent.analyze() returning a project_summary containing "python_files" and "total_lines".
→ core/intent_executor.py imports this module as part of its project-understanding functionality.

BACKGROUND SYSTEMS:
→ Project analysis is delegated to ArchitectureAgent.
→ The returned major_components list is defined directly in this module.

ROLE IN PROJECT:
→ Acts as a project-understanding layer for RUBY.
→ Converts the broader ArchitectureAgent analysis into a smaller project summary focused on project type, Python file count, total lines, and major architectural components.

111
***

112. FILE: architecture_agent.py
PATH: modules/agents/architecture_agent.py

WORKFLOW:

ArchitectureAgent
→ Provides project-level architecture analysis.

analyze()
→ Creates a ProjectInspector instance.
→ Creates a DependencyGraph instance.
→ Calls ProjectInspector.summarize() to obtain the project summary.
→ Calls DependencyGraph.analyze() for "modules/agents/execution_agent.py".
→ Stores the returned dependency information as execution_agent_dependencies.
→ Returns both the project summary and execution-agent dependency information in a dictionary.

FUNCTIONS:

ArchitectureAgent.analyze()
→ Instantiates ProjectInspector.
→ Instantiates DependencyGraph.
→ Retrieves the project summary through inspector.summarize().
→ Analyzes dependencies of modules/agents/execution_agent.py through graph.analyze().
→ Returns:
  - project_summary
  - execution_agent_dependencies

CONNECTIONS:

ProjectInspector
→ Used to obtain the overall project summary.

DependencyGraph
→ Used to analyze dependencies for:
  modules/agents/execution_agent.py

analyze()
→ Called by modules/agents/project_understanding_agent.py.
→ Its returned dictionary is consumed by ProjectUnderstandingAgent, which extracts:
  project_summary["python_files"]
  project_summary["total_lines"]

BACKGROUND SYSTEMS:

None directly shown in this file.

ROLE IN PROJECT:

ArchitectureAgent acts as a project-architecture analysis layer.
It combines project-level information from ProjectInspector with dependency information from DependencyGraph and exposes both through a single analyze() method.

112
***

113. FILE: project_inspector.py
PATH: modules/agents/project_inspector.py

WORKFLOW:

ProjectInspector
→ Inspects Python files in the project using the file automation layer.

inspect()
→ Calls list_files() to retrieve project files.
→ If list_files() fails, immediately returns the failure result.
→ Creates an empty summary list.
→ Examines only the first 10 entries from files["files"].
→ For each entry ending with ".py", calls read_file(name).
→ If reading succeeds, records:
  - file name
  - content size in characters
  - number of lines
→ Returns the collected summary list.

summarize()
→ Calls list_files() to retrieve project files.
→ If list_files() fails, immediately returns the failure result.
→ Initializes counters for:
  - Python file count
  - total line count
  - largest Python file
  - largest file size
→ Iterates through every entry in files["files"].
→ Ignores files that do not end with ".py".
→ Calls read_file(name) for each Python file.
→ Skips files whose read operation fails.
→ Calculates the content size and line count for each successfully read Python file.
→ Increments the Python file count and total line count.
→ Tracks the Python file with the largest content size.
→ Returns the aggregated project summary.

FUNCTIONS:

ProjectInspector.inspect()
→ Produces a detailed summary for up to the first 10 listed project files, limited to Python files.
→ Uses list_files() for discovery and read_file() for file contents.

ProjectInspector.summarize()
→ Produces aggregate statistics across all successfully readable Python files.
→ Counts Python files.
→ Calculates total Python source lines.
→ Identifies the largest Python file by character count.
→ Returns the statistics as a dictionary.

CONNECTIONS:

list_files
→ modules/automation/files.py

read_file
→ modules/automation/files.py

ArchitectureAgent
→ Instantiates ProjectInspector and calls summarize().
→ Receives the returned project summary.

ProjectUnderstandingAgent
→ Receives the summary indirectly through ArchitectureAgent.
→ Uses project_summary["python_files"] and project_summary["total_lines"].

BACKGROUND SYSTEMS:

None directly shown in this file.

ROLE IN PROJECT:

ProjectInspector provides project-level source inspection.
It uses the existing file automation layer to discover Python files, read their contents, and calculate basic project statistics.

113
***

114. FILE: dependency_graph.py
PATH: modules/agents/dependency_graph.py

WORKFLOW:
The file analyzes a Python source file and extracts the module names referenced by its import statements.

The analyze(file_name) method:
→ Creates a Path object from the supplied file_name.
→ Checks whether the file exists.
→ If the file does not exist, returns an empty list.
→ Reads the complete file contents as text.
→ Splits the source into individual lines.
→ Strips whitespace from each line.
→ Detects lines beginning with "from ".
→ For "from " imports, splits the line and records the second token as the imported module.
→ Detects lines beginning with "import ".
→ For "import " statements, splits the line and records the second token as the imported module.
→ Uses a set to prevent duplicate import entries.
→ Converts the collected imports into a sorted list.
→ Returns the sorted list of detected import/module names.

FUNCTIONS:
analyze(file_name)
→ Analyzes the specified Python file and returns its detected import module names.

CONNECTIONS:
ArchitectureAgent
→ Instantiates DependencyGraph.
→ Calls analyze("modules/agents/execution_agent.py").
→ Receives the returned list as execution_agent_dependencies.
→ Places that list into the architecture analysis result.

INPUT:
file_name
→ Path of the Python source file to analyze.

OUTPUT:
→ Sorted list of unique module names extracted from import statements.
→ Returns [] when the specified file does not exist.

ROLE IN PROJECT:
Provides basic static dependency extraction for ArchitectureAgent.
It allows the architecture analysis system to inspect the imports of a specified Python file, currently execution_agent.py.

114
***

115. FILE: research_agent.py
PATH: modules/agents/research_agent.py

WORKFLOW:
The file provides a research-topic search interface by delegating the actual search operation to BrowserAgent.

The search_topic(topic) method:
→ Receives a research topic.
→ Creates a BrowserAgent instance.
→ Passes the topic to browser.search().
→ Returns the result produced by BrowserAgent.search() directly.

FUNCTIONS:
search_topic(topic)
→ Creates a BrowserAgent and searches for the supplied topic.
→ Returns the browser search result without additional processing.

CONNECTIONS:
Research topic/input
→ ResearchAgent.search_topic(topic)
→ BrowserAgent.search(topic)
→ Returns BrowserAgent's search result.

ResearchAgent
→ Depends directly on BrowserAgent for topic searching.

ROLE IN PROJECT:
Acts as a thin research-layer wrapper around BrowserAgent.
It provides a research-oriented interface while delegating browser-based search execution to the browser agent.
115
***

116. FILE: browser_agent.py
PATH: modules/agents/browser_agent.py

WORKFLOW:
The BrowserAgent provides browser-specific goal-to-plan conversion and execution for Google search, YouTube search, and ChatGPT prompts.

INITIALIZATION:
__init__()
→ Creates a UIAgent for browser UI interaction.
→ Creates a TaskBuilder for constructing browser interaction tasks.
→ Creates a GoalExecutor for executing generated plans.

search_google_plan(query):
→ Focuses and locks the Firefox window.
→ Returns None if Firefox cannot be focused.
→ Opens Google.
→ Waits 3 seconds for the browser page to load.
→ Focuses and locks Firefox again.
→ Searches the Firefox UI for the best text input element.
→ Returns None if no suitable text input is found.
→ Builds a search task using the located textbox and query.
→ Creates a Plan with goal "Search Google".
→ Adds the search task to the plan.
→ Returns the constructed plan.

search_youtube_plan(query):
→ Focuses and locks Firefox.
→ Returns None if Firefox cannot be focused.
→ Opens YouTube.
→ Waits 3 seconds.
→ Focuses and locks Firefox again.
→ Searches for the best Firefox text input.
→ Returns None if no suitable textbox is found.
→ Builds a search task using the textbox and query.
→ Creates a Plan with goal "Search YouTube".
→ Adds the task to the plan.
→ Returns the constructed plan.

ask_chatgpt_plan(prompt):
→ Focuses and locks Firefox.
→ Returns None if Firefox cannot be focused.
→ Opens ChatGPT.
→ Waits 5 seconds.
→ Focuses and locks Firefox again.
→ Searches for the best Firefox text input.
→ Returns None if no suitable textbox is found.
→ Builds a search task using the textbox and prompt.
→ Creates a Plan with goal "Ask ChatGPT".
→ Adds the task to the plan.
→ Returns the constructed plan.

search_google(query):
→ Creates a Google search plan.
→ If plan creation fails, returns a failure result.
→ Sends the generated plan to GoalExecutor.run().
→ If execution fails, returns the executor result.
→ On success, returns success=True with the original query.

search_youtube(query):
→ Creates a YouTube search plan.
→ If plan creation fails, returns a failure result.
→ Sends the plan to GoalExecutor.run().
→ If execution fails, returns the executor result.
→ On success, returns success=True with the original query.

ask_chatgpt(prompt):
→ Creates a ChatGPT plan.
→ If plan creation fails, returns a failure result.
→ Sends the plan to GoalExecutor.run().
→ If execution fails, returns the executor result.
→ On success, returns success=True with the original prompt.

goal_to_plan(goal):
→ Converts a goal object into the corresponding browser plan.
→ For search + google, calls search_google_plan().
→ For search + youtube, calls search_youtube_plan().
→ For ask + chatgpt, calls ask_chatgpt_plan().
→ Returns None for unsupported goal combinations.

execute_goal(goal):
→ Converts the supplied goal into an executable browser operation.
→ For search + google, calls search_google().
→ For search + youtube, calls search_youtube().
→ For ask + chatgpt, calls ask_chatgpt().
→ Returns a failure result for unknown goals.

FUNCTIONS:
__init__()
→ Initializes UIAgent, TaskBuilder, and GoalExecutor.

search_google_plan(query)
→ Builds a Google search plan through Firefox UI interaction.

search_youtube_plan(query)
→ Builds a YouTube search plan through Firefox UI interaction.

ask_chatgpt_plan(prompt)
→ Builds a ChatGPT interaction plan through Firefox UI interaction.

search_google(query)
→ Creates and executes a Google search plan.

search_youtube(query)
→ Creates and executes a YouTube search plan.

ask_chatgpt(prompt)
→ Creates and executes a ChatGPT plan.

goal_to_plan(goal)
→ Converts supported browser goals into plans.

execute_goal(goal)
→ Executes supported browser goals directly.

CONNECTIONS:
ResearchAgent
→ Calls BrowserAgent.search(topic).
→ In this source, BrowserAgent does not define a generic search() method; it defines search_google(), search_youtube(), and ask_chatgpt().
→ Therefore, the provided source does not show an implementation for ResearchAgent.search().

BrowserAgent
→ Uses UIAgent for locating browser UI elements and waiting.
→ Uses TaskBuilder for creating search tasks.
→ Uses Plan for representing browser goals.
→ Uses GoalExecutor for executing plans.
→ Uses browser automation functions to open Google, YouTube, and ChatGPT.
→ Uses window_session to focus Firefox.

GOAL FLOW:
Goal
→ goal_to_plan()
→ Specific browser plan
→ GoalExecutor.run(plan)

GOAL EXECUTION FLOW:
Goal
→ execute_goal()
→ search_google() / search_youtube() / ask_chatgpt()
→ *_plan()
→ GoalExecutor.run(plan)
→ Result

BROWSER SEARCH FLOW:
Query
→ Focus Firefox
→ Open target website
→ Wait for page
→ Focus Firefox again
→ Locate text input
→ Build search task
→ Create Plan
→ Add task
→ Execute through GoalExecutor

FAILURE POINTS:
Firefox focus failure
→ Plan creation returns None.

Textbox detection failure
→ Plan creation returns None.

Plan creation failure
→ Public search/ask method returns {"success": False, "error": "Could not create plan"}.

Goal execution failure
→ Public method returns the GoalExecutor result.

Unsupported goal
→ goal_to_plan() returns None.
→ execute_goal() returns a failure result.

ROLE IN PROJECT:
Acts as the browser-specific agent connecting high-level browser goals with the lower-level planning and UI automation systems.

It bridges:
Browser goal
→ Browser-specific planning
→ UI element detection
→ Task construction
→ Plan representation
→ Goal execution

It is also used as the browser backend for ResearchAgent, although the supplied source does not contain the generic search() method that ResearchAgent calls.

116
***

117. FILE: goal_executor.py
PATH: modules/agents/goal_executor.py

WORKFLOW:
The GoalExecutor executes all tasks contained within a Plan and records the current goal, task, and final execution status in the shared world state.

INITIALIZATION:
__init__()
→ Creates an Executor instance.
→ Stores it as self.executor.

run(plan):
→ Receives a Plan containing a goal and a collection of tasks.
→ Updates the world state with "last_goal" using plan.goal.
→ Iterates through each task in plan.tasks.
→ Updates the world state with "last_task" using task.name.
→ Passes the task's action_queue to Executor.execute_queue().
→ Checks the execution result.
→ If execution fails, updates "last_result" to "failed".
→ Immediately returns the failed execution result.
→ If all tasks execute successfully, updates "last_result" to "success".
→ Returns {"success": True}.

FUNCTIONS:
__init__()
→ Initializes the underlying Executor used for action-queue execution.

run(plan)
→ Executes every task in the supplied plan sequentially.
→ Updates world-state information for the active goal, active task, and final result.
→ Stops immediately when a task execution fails.
→ Returns the execution result on failure or a success result after all tasks complete.

CONNECTIONS:
BrowserAgent
→ Creates a Plan.
→ Passes the Plan to GoalExecutor.run().

GoalExecutor
→ Receives Plan objects.
→ Iterates through Plan.tasks.
→ Extracts each task's action_queue.
→ Sends each action queue to Executor.execute_queue().

World State:
Plan.goal
→ update_state("last_goal", plan.goal)

Task.name
→ update_state("last_task", task.name)

Task execution result
→ update_state("last_result", "failed") or
→ update_state("last_result", "success")

EXECUTION FLOW:
Plan
→ GoalExecutor.run()
→ Update last_goal
→ Task 1
→ Update last_task
→ Executor.execute_queue(task.action_queue)
→ Check result
→ Failure: update last_result → return
→ Success: continue to next task
→ All tasks complete
→ Update last_result = success
→ Return success

FAILURE BEHAVIOR:
If any task's action queue returns a result where result["success"] is False:
→ Execution stops immediately.
→ The world state records "last_result" as "failed".
→ The original failure result is returned.

ROLE IN PROJECT:
Acts as the execution bridge between high-level Plans and the lower-level Executor.

It converts:
Plan
→ Tasks
→ Action queues
→ Executor execution

It also exposes the latest goal, task, and execution result through the shared world state.

117
***

118. FILE: executor.py
PATH: core/executor.py

WORKFLOW:
The Executor is responsible for translating individual Action objects into concrete UI or mouse operations and for executing complete action queues sequentially.

INITIALIZATION:
__init__()
→ Creates a UIAgent instance for UI interaction.
→ Creates a VerificationAgent instance.
→ Stores both as executor components.

execute(action):
→ Receives an Action object.
→ Checks action.action to determine which operation should be performed.
→ Dispatches the action to the corresponding UIAgent method or mouse scroll function.
→ For click and type actions, explicitly checks the returned success value.
→ Returns the operation result.
→ If the action type is not recognized, returns a failure result containing the unknown action name.

SUPPORTED ACTIONS:

click:
→ Calls UIAgent.click(action.target).
→ If the click fails, returns the failure result.
→ Otherwise returns success=True with "action": "click_executed".

double_click:
→ Calls UIAgent.double_click(action.target).

right_click:
→ Calls UIAgent.right_click(action.target).

hover:
→ Calls UIAgent.hover(action.target).

type:
→ Calls UIAgent.type(action.text).
→ If typing fails, returns the failure result.
→ Otherwise returns success=True.

press:
→ Calls UIAgent.press(action.key).

hotkey:
→ Calls UIAgent.hotkey(action.keys).

wait:
→ Calls UIAgent.wait(action.seconds).

scroll:
→ Calls the imported scroll() function with action.amount.

UNKNOWN ACTION:
→ Returns success=False.
→ Includes an error identifying the unsupported action type.

execute_queue(queue):
→ Receives an action queue.
→ Creates an empty results list.
→ Iterates through each action in the queue.
→ Passes each action to execute().
→ Appends each individual result to results.
→ If any action fails, immediately stops execution.
→ Returns success=False together with all results collected up to the failure.
→ If every action succeeds, returns success=True together with all individual results.

FUNCTIONS:
__init__()
→ Initializes UIAgent and VerificationAgent instances.

execute(action)
→ Dispatches one Action to the appropriate UI or mouse operation and returns its result.

execute_queue(queue)
→ Executes actions sequentially until the queue is complete or an action fails.

CONNECTIONS:
GoalExecutor
→ Calls Executor.execute_queue(task.action_queue).

Executor
→ Receives action queues from tasks.
→ Extracts individual Action objects.
→ Dispatches them to UIAgent or mouse automation.

UIAgent
→ Handles click, double-click, right-click, hover, type, key press, hotkey, and wait operations.

Mouse automation:
→ scroll() from modules/automation/mouse_controller.py handles scrolling.

VerificationAgent:
→ Instantiated by Executor.
→ The provided source does not call self.verifier anywhere in execute() or execute_queue().
→ Therefore, this source establishes the dependency but does not establish an active verification call in this execution path.

EXECUTION FLOW:
Goal
→ Plan
→ Task
→ Action Queue
→ GoalExecutor.run()
→ Executor.execute_queue()
→ Executor.execute()
→ UIAgent / mouse automation
→ Individual result
→ Queue result
→ GoalExecutor
→ World State / final result

FAILURE FLOW:
Action
→ execute()
→ Action operation fails
→ Failure result returned
→ execute_queue() stops
→ Returns collected results + success=False
→ GoalExecutor stops the current plan execution.

ROLE IN PROJECT:
Acts as the low-level action execution layer between task/action planning and concrete desktop interaction.

It is the point where abstract Action objects become actual UI or mouse operations.

118
***

119. FILE: verification_agent.py
PATH: modules/agents/verification_agent.py

WORKFLOW:
The VerificationAgent provides basic verification utilities for checking whether expected text exists and whether UI elements satisfy specific state conditions.

text_exists(expected_text, visible_texts):
→ Converts the expected text to lowercase.
→ Iterates through the supplied visible texts.
→ Converts each visible text to lowercase.
→ Checks whether the expected text is contained within each visible text.
→ Returns True immediately when a match is found.
→ Returns False if no match is found.

verify(expected_text, visible_texts):
→ Calls text_exists() with the expected text and visible texts.
→ Returns the result inside a dictionary under "success".

missing_text(expected_text, visible_texts):
→ Calls text_exists().
→ Returns the inverse of its result.
→ Returns True when the expected text is not found.

verify_focus(element):
→ Returns False when the element is None.
→ Retrieves the element's "states" collection.
→ Joins the states into a single lowercase string.
→ Checks whether "focused" is present.
→ Returns True when the element is focused.

verify_exists(element):
→ Checks whether the supplied element is not None.
→ Returns True when an element exists.
→ Returns False when the element is None.

verify_enabled(element):
→ Returns False when the element is None.
→ Retrieves and combines the element's states.
→ Converts the combined states to lowercase.
→ Checks whether "enabled" is present.
→ Returns the result.

verify_visible(element):
→ Returns False when the element is None.
→ Retrieves and combines the element's states.
→ Converts the combined states to lowercase.
→ Checks that both "visible" and "showing" are present.
→ Returns True only when both states are present.

FUNCTIONS:
text_exists(expected_text, visible_texts)
→ Performs case-insensitive substring matching against visible text values.

verify(expected_text, visible_texts)
→ Wraps text_exists() into a {"success": ...} result.

missing_text(expected_text, visible_texts)
→ Determines whether expected text is absent.

verify_focus(element)
→ Checks whether a UI element has the "focused" state.

verify_exists(element)
→ Checks whether a UI element object exists.

verify_enabled(element)
→ Checks whether a UI element has the "enabled" state.

verify_visible(element)
→ Checks whether a UI element has both "visible" and "showing" states.

CONNECTIONS:
Executor
→ Instantiates VerificationAgent during initialization.

Executor → VerificationAgent:
→ The provided Executor source creates self.verifier = VerificationAgent().
→ The provided Executor source does not call any VerificationAgent methods during execute() or execute_queue().
→ Therefore, this file is connected to Executor by instantiation, but an active verification call is not demonstrated in the inspected Executor workflow.

INPUTS:
Text verification:
→ expected_text
→ visible_texts

Element verification:
→ element containing a possible "states" collection.

OUTPUTS:
→ Boolean verification results.
→ verify() returns a dictionary containing "success".

ROLE IN PROJECT:
Provides reusable verification primitives for the UI automation system.

It can verify:
→ Expected text presence
→ Missing text
→ Element existence
→ Element focus
→ Element enabled state
→ Element visibility/showing state

The supplied source does not contain any imports or external dependencies.

119
***

120. FILE: pipeline_executor.py
PATH: core/pipeline_executor.py

WORKFLOW:
The PipelineExecutor runs the lifecycle of a capability from preparation through planning, execution, observation, interpretation, decision-making, result application, and cleanup.

INITIALIZATION:
__init__()
→ Creates an Executor instance.
→ Stores it as self.executor for action-queue execution.

run(capability, step, mission=None):
→ Receives a capability, execution step, and optional mission.
→ Calls capability.prepare(step, mission).
→ Calls capability.build_plan(step, mission).
→ Checks whether a plan was produced.
→ If no plan is produced, returns success=False with "Unable to build plan".

PLAN EXECUTION:
→ Iterates through every task in plan.tasks.

If task.capability is not None:
→ Executes the task through capability.execute(task, mission).

Else if task.action_queue is not None:
→ Executes the task's action queue through self.executor.execute_queue(task.action_queue).

Else:
→ Creates a failure result indicating that the task has neither a capability nor an action queue.

EXECUTION RESULT HANDLING:
→ If execution returns a dictionary, checks its "success" value.
→ If dictionary execution fails, calls capability.cleanup(mission) and immediately returns the failure result.
→ If execution returns False, calls capability.cleanup(mission) and returns a task-failure result.
→ Otherwise continues with the remaining tasks.

OBSERVATION:
→ After all plan tasks execute successfully, calls capability.observe().
→ Stores the resulting observation.

INTERPRETATION:
→ Passes the observation to capability.interpret().
→ Stores the resulting interpretation.

DECISION:
→ Passes the interpretation and mission to capability.decide().
→ Stores the resulting decision.

ACTION-ONLY CAPABILITY:
→ If the decision is None, the capability is treated as an action-only capability.
→ Calls capability.cleanup(mission).
→ Returns success=True with a completed-action result and a fixed success reason.

DECISION-BASED CAPABILITY:
→ Calls capability.apply_result(mission, decision).
→ Extracts decision.action and decision.reason into decision_data.
→ Calls capability.cleanup(mission).
→ Returns:
  → success=True only when decision.action == "continue".
  → the decision action and reason.
  → the result returned by capability.apply_result().

FUNCTIONS:
__init__()
→ Creates the lower-level Executor used when a task contains an action queue.

run(capability, step, mission=None)
→ Runs the complete capability lifecycle.
→ Handles planning, task execution, observation, interpretation, decision, result application, and cleanup.

CONNECTIONS:
Capability lifecycle:
→ capability.prepare()
→ capability.build_plan()
→ task execution
→ capability.observe()
→ capability.interpret()
→ capability.decide()
→ capability.apply_result()
→ capability.cleanup()

Task execution:
Task with capability
→ capability.execute(task, mission)

Task with action queue
→ Executor.execute_queue(task.action_queue)

Goal/Capability execution architecture:
Capability
→ PipelineExecutor
→ Plan
→ Tasks
→ Capability execution OR Action Queue execution
→ Observation
→ Interpretation
→ Decision
→ Result application
→ Cleanup

FAILURE CONNECTIONS:
Plan creation failure
→ cleanup is not called
→ returns {"success": False, "error": "Unable to build plan"}

Task execution failure
→ cleanup()
→ returns failure

Task returning False
→ cleanup()
→ returns task-specific failure

DECISION CONNECTION:
decision is None
→ action-only capability
→ success=True

decision.action == "continue"
→ decision-based execution returns success=True

Any other decision.action
→ returned success=False while still including decision and result.

ROLE IN PROJECT:
PipelineExecutor is a lifecycle orchestration layer for capability-based execution.

It sits between higher-level capability invocation and the lower-level Executor, coordinating the complete capability lifecycle:

Prepare
→ Build Plan
→ Execute
→ Observe
→ Interpret
→ Decide
→ Apply Result
→ Cleanup

It supports two execution mechanisms inside a plan:
→ Capability-backed tasks
→ Direct action-queue tasks

120
***

121. FILE: mission.py
PATH: core/mission.py

WORKFLOW:
The Mission class represents a high-level mission with a goal, a collection of execution steps, associated plans, shared mission context, and a lifecycle status.

INITIALIZATION:
__init__(goal="")
→ Stores the supplied goal.
→ Creates an empty steps list.
→ Creates an empty plans list.
→ Creates a MissionContext instance.
→ Initializes the mission status as "pending".

add_step(step):
→ Adds the supplied step to self.steps.

add_plan(plan):
→ Adds the supplied plan to self.plans.

started():
→ Changes the mission status from its current value to "running".

finished():
→ Changes the mission status to "completed".

__repr__():
→ Produces a textual representation of the Mission.
→ Includes the mission goal.
→ Includes the number of stored steps.
→ Includes the number of stored plans.
→ Includes the current status.

FUNCTIONS:
__init__(goal="")
→ Initializes the mission's goal, steps, plans, context, and status.

add_step(step)
→ Appends a step to the mission's step collection.

add_plan(plan)
→ Appends a plan to the mission's plan collection.

started()
→ Marks the mission as running.

finished()
→ Marks the mission as completed.

__repr__()
→ Returns a compact representation containing goal, step count, plan count, and status.

CONNECTIONS:
Mission
→ Creates and owns a MissionContext instance.

Mission steps:
step
→ add_step()
→ self.steps

Mission plans:
plan
→ add_plan()
→ self.plans

Mission lifecycle:
"pending"
→ started()
→ "running"
→ finished()
→ "completed"

ROLE IN PROJECT:
Represents the state container for a high-level mission.

It groups:
→ Mission goal
→ Execution steps
→ Generated plans
→ Mission context
→ Lifecycle status

The provided source does not show how MissionContext is used beyond being created and stored in self.context.

121
***

122. FILE: mission_context.py
PATH: core/mission_context.py

WORKFLOW:
The MissionContext class provides a simple key-value storage container for data associated with a mission.

INITIALIZATION:
__init__()
→ Creates an empty dictionary named data.
→ This dictionary stores mission context values by key.

set(key, value):
→ Stores the supplied value under the supplied key.
→ Replaces the existing value if the key already exists.

get(key, default=None):
→ Looks up the supplied key in the context data.
→ Returns the stored value when the key exists.
→ Returns the supplied default value when the key does not exist.

has(key):
→ Checks whether the supplied key exists in the context data.
→ Returns True when the key exists.
→ Returns False otherwise.

clear():
→ Removes all stored context data from the dictionary.

__repr__():
→ Returns a textual representation of the MissionContext.
→ Includes the complete contents of the internal data dictionary.

FUNCTIONS:
__init__()
→ Initializes an empty mission context dictionary.

set(key, value)
→ Stores or updates a key-value pair.

get(key, default=None)
→ Retrieves a stored value or returns the specified default.

has(key)
→ Checks whether a key exists.

clear()
→ Removes all stored context values.

__repr__()
→ Returns a string representation of the stored context.

CONNECTIONS:
Mission
→ Creates a MissionContext instance during Mission initialization.
→ Stores it as self.context.

Mission
→ Can therefore associate arbitrary key-value context data with a mission.

ROLE IN PROJECT:
Provides the shared key-value context container used by Mission.

The supplied source does not show any other consumers or runtime usage of MissionContext.

122
***

123. FILE: browser_states.py
PATH: core/browser_states.py

WORKFLOW:
The file defines the possible browser states used by RUBY's browser-related decision and control logic.

BrowserState:
→ Defines a fixed enumeration of browser/application states.
→ Each state has a string value representing its state name.
→ Other components can use these states to classify the current browser situation and make decisions based on that classification.

STATE DEFINITIONS:
UNKNOWN
→ Represents an unknown browser state.

PAGE_LOADING
→ Represents a page that is currently loading.

GOOGLE_HOME
→ Represents the Google home page.

SEARCH_RESULTS
→ Represents a page containing search results.

SEARCH_EMPTY
→ Represents a search with no results.

LOGIN_PAGE
→ Represents a login page.

LOGIN_REQUIRED
→ Represents a state where authentication is required.

CAPTCHA
→ Represents a CAPTCHA state.

ERROR_PAGE
→ Represents a browser error page.

YOUTUBE_HOME
→ Represents the YouTube home page.

CHATGPT_HOME
→ Represents the ChatGPT home page.

CHATGPT_RESPONDING
→ Represents ChatGPT while it is generating a response.

CHATGPT_FINISHED
→ Represents ChatGPT after its response has finished.

FUNCTIONS:
No custom functions are defined.

The Enum base class provides the enumeration behavior.

CONNECTIONS:
BrowserState
→ Provides named browser-state values to components that need to classify or reason about browser conditions.

The previously documented DecisionEngine imports BrowserState and uses states such as:
→ PAGE_LOADING
→ CAPTCHA
→ ERROR_PAGE

ROLE IN PROJECT:
Provides the standardized state vocabulary for browser-state detection and decision-making.

It allows browser-related components to represent conditions using explicit enum values instead of arbitrary strings.

123
***

124. FILE: decision.py
PATH: core/decision.py

WORKFLOW:
The Decision class represents the result of a decision-making step in RUBY.

INITIALIZATION:
__init__(action="continue", reason=""):
→ Stores the supplied action.
→ Stores the supplied reason.
→ Defaults the action to "continue".
→ Defaults the reason to an empty string.

__repr__():
→ Produces a textual representation of the Decision.
→ Includes the action and reason values.

FUNCTIONS:
__init__(action="continue", reason="")
→ Creates a Decision object containing an action and explanation.

__repr__()
→ Returns a string representation containing the decision action and reason.

CONNECTIONS:
DecisionEngine
→ Creates Decision objects to represent decisions such as continuing, waiting, retrying, requesting user input, or aborting.

PipelineExecutor
→ Reads decision.action and decision.reason.
→ Uses the action to determine whether the capability execution is considered successful.
→ Includes both values in its returned decision data.

ROLE IN PROJECT:
Provides the basic data structure used to represent a decision made during RUBY's reasoning and execution flow.

It separates:
→ What should happen: action
→ Why it should happen: reason

124
***

125. FILE: personality.py
PATH: modules/configs/personality.py

WORKFLOW:
The file defines RUBY's assistant identity and behavioral instructions as configuration values.

ASSISTANT_NAME:
→ Stores the assistant name as "Ruby".

PERSONALITY:
→ Stores RUBY's behavioral instructions as a multiline string.
→ Defines RUBY as an AI assistant created by Ahilan.
→ Establishes an intelligent, practical, and conversational personality.
→ Instructs RUBY not to claim real-world experiences.
→ Explicitly prevents claims of going outside, traveling, exercising, meeting people, or having a body.
→ Instructs RUBY to respond to the user's actual intent.
→ Instructs RUBY to adapt to the user's tone.
→ Sets concise responses as the default.
→ Allows expansion when requested.
→ Instructs RUBY to use conversation history when relevant.
→ Prevents forced humor, excitement, teasing, roleplay, or playful behavior.
→ Instructs RUBY to avoid generic assistant phrases.
→ Instructs RUBY to avoid repetition.
→ Instructs RUBY to remain consistent with previous conversation context.
→ Instructs RUBY to answer questions directly.

FUNCTIONS:
None.

The file contains configuration constants only.

CONNECTIONS:
ASSISTANT_NAME
→ Provides the configured assistant name "Ruby".

PERSONALITY
→ Provides the behavioral/personality instruction text for components that consume this configuration.

The previously documented `modules/llm/chat_client.py` was identified as the dependency that imports this personality configuration.

ROLE IN PROJECT:
Provides centralized personality and identity configuration for RUBY's conversational behavior.

It separates personality instructions from the implementation of the LLM/chat system.

125
***

126. FILE: state.py
PATH: modules/voice/state.py

WORKFLOW:
The file defines shared state flags for RUBY's voice output system.

assistant_speaking:
→ Stores whether RUBY is currently speaking.
→ Initialized as False.

just_finished_speaking:
→ Stores whether RUBY has just finished speaking.
→ Initialized as False.

FUNCTIONS:
None.

The file contains shared state variables only.

CONNECTIONS:
Voice components can read or modify:
→ assistant_speaking
→ just_finished_speaking

The provided source does not show which specific components consume or modify these variables.

ROLE IN PROJECT:
Provides shared voice-state flags that can be used by RUBY's voice system to track whether the assistant is speaking or has just finished speaking.

126
***

127. FILE: browser.py
PATH: modules/interpreters/browser.py

WORKFLOW:
The BrowserInterpreter converts a browser Observation into an Interpretation containing a browser state, confidence, reason, success status, and the original observation.

interpret(observation):
→ Combines all values in observation.visible_text into a single lowercase string.
→ Prints the combined visible text for diagnostic output.
→ Initializes the browser state as BrowserState.UNKNOWN.
→ Initializes the reason as "Unknown browser state."
→ Initializes confidence to 0.50.
→ Takes observation.success as the interpretation success value.
→ Checks whether observation.url is available.
→ If the URL contains "google.com/search":
  → Sets state to BrowserState.SEARCH_RESULTS.
  → Sets the reason to "Google search results detected."
  → Sets confidence to 0.98.
→ Otherwise, if the URL contains "google.com":
  → Sets state to BrowserState.GOOGLE_HOME.
  → Sets the reason to "Google homepage detected."
  → Sets confidence to 0.95.
→ Otherwise, if the URL contains "youtube.com":
  → Sets state to BrowserState.YOUTUBE_HOME.
  → Sets the reason to "YouTube page detected."
  → Sets confidence to 0.95.
→ Creates and returns an Interpretation containing the determined values and original observation.

FUNCTIONS:
interpret(observation)
→ Interprets browser observation data and classifies the browser into a known BrowserState when its URL matches supported patterns.

CONNECTIONS:
Browser observation
→ BrowserInterpreter.interpret()
→ URL-based browser-state detection
→ BrowserState
→ Interpretation

BrowserState:
→ SEARCH_RESULTS for Google search URLs.
→ GOOGLE_HOME for other Google URLs.
→ YOUTUBE_HOME for YouTube URLs.
→ UNKNOWN when none of the supported URL patterns match.

Observation:
→ observation.visible_text is combined and printed.
→ observation.success becomes Interpretation.success.
→ observation.url is used for browser-state classification.
→ The complete observation is stored inside the resulting Interpretation.

INTERPRETATION OUTPUT:
→ success
→ confidence
→ state
→ reason
→ observation

ROLE IN PROJECT:
Acts as the browser-specific interpretation layer between browser observations and higher-level decision logic.

It converts raw Observation data into a structured Interpretation that identifies the current browser state and provides a confidence/reason explanation.

The provided implementation currently performs state classification primarily from the URL. The visible text is collected and printed but is not used for the actual state classification.

127
***

128. FILE: interpretation.py
PATH: core/interpretation.py

WORKFLOW:
The Interpretation class stores the structured result produced after an observation has been interpreted.

INITIALIZATION:
__init__(success=False, confidence=0.0, state="", reason="", observation=None)
→ Stores whether the interpretation was successful.
→ Stores the confidence associated with the interpretation.
→ Stores the interpreted state.
→ Stores the reason explaining the interpretation.
→ Stores the original observation that produced the interpretation.

FUNCTIONS:
__init__(success=False, confidence=0.0, state="", reason="", observation=None)
→ Initializes an Interpretation object with success, confidence, state, reason, and observation data.

CONNECTIONS:
BrowserInterpreter
→ Creates an Interpretation from a browser Observation.
→ Supplies:
  → success
  → confidence
  → state
  → reason
  → observation

INTERPRETATION DATA FLOW:
Observation
→ BrowserInterpreter.interpret()
→ Interpretation
→ Higher-level decision logic can consume the structured interpretation.

ROLE IN PROJECT:
Provides the data structure used to represent the result of interpreting an Observation.

It groups:
→ Interpretation success
→ Confidence level
→ Detected state
→ Explanation/reason
→ Original observation

128
***

129. FILE: base.py
PATH: modules/interpreters/base.py

WORKFLOW:
Base class for interpreter implementations.

The Interpreter class defines the common interface that concrete interpreters are expected to implement.

interpret(observation)
→ Receives an observation as input.
→ Raises NotImplementedError by default.
→ Concrete interpreter classes are expected to override this method with their own interpretation logic.

FUNCTIONS:
interpret(observation)
→ Abstract-style interface method for interpreting an observation.
→ No actual interpretation is performed in the base class.

CONNECTIONS:
BrowserInterpreter inherits from Interpreter and overrides interpret().
→ modules/interpreters/browser.py

ROLE IN PROJECT:
Provides the base interface for the interpreter layer.
It establishes the expected interpret(observation) method that specialized interpreters can implement.

129
***

FILE: agent_controller.py
PATH: core/agent_controller.py

WORKFLOW:
AgentController is a high-level controller that receives a command and routes it into either a conversational response path or an execution/planning path.

When AgentController is created, it initializes:
→ ChatAgent for direct conversational replies.
→ AdaptivePlanner for recovering/building a plan from a command.
→ ResponseAgent for converting execution results into user-facing responses.

When process(command) is called:
→ initialize_runtime() is called first to initialize the runtime.
→ A list of conversational command starters is checked against the beginning of the command.
→ The command is converted to lowercase for this prefix check.
→ If the command starts with one of the configured chat starters, ChatAgent.reply(command) is called.
→ The resulting reply is printed as the assistant response.
→ Processing returns without entering the planning/execution path.

If the command does not match a chat starter:
→ self.planner.recover(command) is called.
→ The returned plan is inspected through plan.tasks.

If the recovered plan contains no tasks:
→ A start timestamp is recorded.
→ A new ChatAgent instance is created locally.
→ ChatAgent.reply(command) generates a conversational reply.
→ The reply is printed.
→ speak(reply) is started in a daemon background thread.
→ The elapsed processing time is printed.
→ Processing returns.

If the recovered plan contains tasks:
→ Each task in plan.tasks is processed sequentially.
→ execute_intent(task) executes the task.
→ The returned execution result is passed to self.response_agent.respond(result).
→ The resulting response is printed.
→ speak(response) provides spoken output.
→ The loop continues until all tasks in the plan have been processed.

FUNCTIONS:
__init__()
→ Creates the controller's ChatAgent, AdaptivePlanner, and ResponseAgent instances.

process(command)
→ Initializes the runtime, classifies the command using chat-starter prefixes, handles direct conversation, recovers a plan when necessary, executes planned tasks through execute_intent(), generates responses through ResponseAgent, and produces spoken output.

CONNECTIONS:
Input:
→ command passed to process()

Runtime initialization:
→ core.bootstrap.initialize_runtime()

Direct conversation path:
→ modules.agents.chat_agent.ChatAgent.reply()
→ printed assistant response

Planning path:
→ modules.agents.adaptive_planner.AdaptivePlanner.recover()
→ returned plan
→ plan.tasks

Task execution path:
→ core.intent_executor.execute_intent(task)
→ execution result
→ modules.agents.response_agent.ResponseAgent.respond(result)
→ printed response
→ modules.voice.tts.speak(response)

No-task fallback path:
→ new ChatAgent instance
→ ChatAgent.reply(command)
→ printed response
→ speak(reply) executed in a daemon thread

BACKGROUND SYSTEMS:
→ The no-task fallback starts speech output using threading.Thread with daemon=True.
→ The task execution path calls speak(response) directly rather than creating a background thread.
→ Execution timing is measured only in the no-task fallback path.

ROLE IN PROJECT:
AgentController acts as a high-level bridge between incoming commands and the existing conversational, planning, intent-execution, response, and voice-output systems.

It does not itself implement planning or intent execution. It delegates planning to AdaptivePlanner, task execution to execute_intent(), response generation to ResponseAgent, conversation to ChatAgent, runtime initialization to bootstrap, and speech output to the TTS system.

130
***

FILE: diagnostics.py
PATH: core/diagnostics.py

WORKFLOW:

run_diagnostics()
→ Creates an empty report list.

→ Reads telemetry["plugin_failures"] into failures.

→ Iterates through each plugin and its failure count.

→ If a plugin has 3 or more recorded failures:
   → Adds "UNSTABLE PLUGIN: <plugin>" to the report.

→ Reads telemetry["execution_times"] into execution_times.

→ Iterates through each intent and its recorded execution duration.

→ If an execution duration is greater than 5:
   → Adds "SLOW EXECUTION: <intent>" to the report.

→ If no diagnostic problems were added:
   → Adds "SYSTEM HEALTHY" to the report.

→ Returns the completed report list.

FUNCTIONS:

run_diagnostics()
→ Checks plugin failure counts stored in telemetry.
→ Reports plugins with at least 3 failures as unstable.
→ Checks recorded execution times.
→ Reports intents whose execution time exceeds 5.
→ Returns "SYSTEM HEALTHY" when no issues meet either threshold.

CONNECTIONS:

core/telemetry.py
→ Imports the module-level telemetry dictionary.
→ Reads:
   → telemetry["plugin_failures"]
   → telemetry["execution_times"]

BACKGROUND SYSTEMS:

telemetry
→ Provides the in-memory execution and plugin statistics used by diagnostics.

ROLE IN PROJECT:

core/diagnostics.py
→ Provides a simple diagnostic report based on existing telemetry data.
→ It does not record telemetry itself.
→ It only reads telemetry and returns diagnostic messages.

131
***

FILE: experience_memory.py
PATH: core/experience_memory.py

WORKFLOW:
The module provides persistent storage and retrieval of past strategy outcomes for goals.

EXPERIENCE_FILE:
→ Uses "data/experience_memory.json" as the persistent experience-memory file.

load_experiences():
→ Checks whether EXPERIENCE_FILE exists.
→ If the file does not exist, returns an empty dictionary.
→ If it exists, opens it in read mode and loads the JSON contents.
→ Returns the loaded experience dictionary.

save_experiences(experiences):
→ Opens EXPERIENCE_FILE in write mode.
→ Serializes the supplied experiences dictionary to JSON.
→ Uses an indentation level of 4 when writing the JSON file.

record_success(goal, strategy):
→ Loads the existing experiences.
→ Creates an empty strategy list for the goal if the goal has no recorded experience.
→ Searches the goal's existing entries for the supplied strategy.
→ If the strategy already exists, increments its "successes" counter and saves the updated experiences.
→ If the strategy does not exist, creates a new entry with:
  → "strategy": supplied strategy
  → "successes": 1
  → "failures": 0
→ Saves the updated experiences.

record_failure(goal, strategy):
→ Loads the existing experiences.
→ Creates an empty strategy list for the goal if the goal has no recorded experience.
→ Searches the goal's existing entries for the supplied strategy.
→ If the strategy already exists, increments its "failures" counter and saves the updated experiences.
→ If the strategy does not exist, creates a new entry with:
  → "strategy": supplied strategy
  → "successes": 0
  → "failures": 1
→ Saves the updated experiences.

get_experience(goal):
→ Loads all stored experiences.
→ Returns the list of recorded strategy entries for the specified goal.
→ Returns None when the goal does not exist in the stored experiences.

success_rate(successes, failures):
→ Calculates the total number of attempts from successes + failures.
→ Returns 0 when the total is zero.
→ Otherwise returns successes / total.

select_best_strategy(strategies):
→ Receives a collection of strategy entries.
→ Uses success_rate() as the comparison value.
→ Returns the strategy entry with the highest calculated success rate.

get_best_strategy(goal):
→ Loads all stored experiences.
→ Returns None if the goal has no recorded experience.
→ Retrieves the strategy entries associated with the goal.
→ Selects the entry with the highest success rate.
→ Returns only the selected entry's "strategy" value.

CONNECTIONS:
→ record_success() and record_failure() both use load_experiences() to retrieve persistent experience data.
→ record_success() and record_failure() both use save_experiences() to persist updated results.
→ get_experience() uses load_experiences() to retrieve a goal's history.
→ select_best_strategy() uses success_rate() to compare strategies.
→ get_best_strategy() uses load_experiences() and select_best_strategy() to choose the highest-success-rate strategy.
→ Persistent data is stored in data/experience_memory.json.

BACKGROUND SYSTEMS:
→ JSON file persistence.
→ No background thread, loop, scheduler, or asynchronous system is defined in this file.

ROLE IN PROJECT:
→ Provides a persistent experience-memory mechanism for associating goals with strategies and tracking their successes and failures.
→ Supports strategy selection by calculating the success rate of previously recorded strategies.
→ This file does not itself execute strategies or goals; it only records, retrieves, and evaluates stored strategy outcomes.

132
***