# Ruby LLM Test Results

## LLM-001: Basic YouTube Search

Input: Search robotics on YouTube

Expected: browser/search_youtube
Actual: browser/search_youtube

- Understanding: PASS
- Capability selection: PASS
- Query extraction: PASS
- JSON format: PASS

Response time: 11.86 seconds
Overall: PASS

Raw response: results/baseline_20261121_193722_response.txt

---

## LLM-002: File Reading

Input: Read the contents of notes.txt

Expected: file/read | query=notes.txt
Actual: file/read | query=notes.txt

- Understanding: PASS
- Capability selection: PASS
- Parameter extraction: PASS
- Strict JSON-only format: FAIL (Markdown fences)

Response time: 5.461 seconds
Overall: PARTIAL PASS

Raw response: results/LLM-002_20261121_194746_response.txt

---

## LLM-003: Directory Listing

Input: List the files in the current directory

Expected: file/list | query=""

Actual: file/list_files | query=""

- Understanding: PASS
- Capability selection: FAIL
- Parameter extraction: PASS
- JSON format: PASS
- Invented capability: YES

Response time: 5.167 seconds
Overall: FAIL

Observation: Legacy system prompt contains file.list, whereas the
current registry exposes file/list. Causation not established.

Raw response: results/LLM-003_20261121_194803_response.txt

---

## LLM-003B — Planner Prompt Only

Date: 2026-11-21

Input:
List the files in the current directory

Expected:
file/list

Actual:
file/list_files

- Understanding: PASS
- Capability selection: FAIL
- JSON format: PASS
- Invented capability: YES

Response time: 3.542 seconds
Overall: FAIL

Comparison:
Removing the legacy system prompt did not fix the
incorrect capability selection.

Raw response:
results/LLM-003B_20261121_195430_response.txt

---


## LLM-003B — Repeatability Trials

Input:
List the files in the current directory

Expected:
file/list

Trial 1:
Actual: file/list_directory_contents
Capability selection: FAIL
JSON format: PASS
Response time: 6.704 seconds
Raw response:
results/LLM-003B_20261121_203132_response.txt

Trial 2:
Actual: file/list
Capability selection: PASS
JSON format: PASS
Response time: 3.482 seconds
Raw response:
results/LLM-003B_20261121_203148_response.txt

Combined LLM-003B result:
Correct selections: 1/3
Accuracy: 33.3%

Observation:
The same request and planner-only prompt produced different
capability targets across three trials.

Conclusion:
Capability selection is inconsistent. The underlying cause
has not yet been established.

---


## LLM-003A — Combined Prompt Repeatability

Input: List the files in the current directory
Expected: file/list

Trial 1:
Actual: file/list
Result: PASS
Time: 3.548 s
Raw: results/LLM-003A-R1_20261121_204817_response.txt

Trial 2:
Actual: file/list_files
Result: FAIL
Time: 3.526 s
Raw: results/LLM-003A-R2_20261121_204822_response.txt

Combined prompt accuracy: 1/3 (33.3%)

---

## LLM-003B — Repeatability Summary

Input: List the files in the current directory
Expected: file/list

Trial 1: file/list_files — FAIL
Trial 2: file/list_directory_contents — FAIL
Trial 3: file/list — PASS

Accuracy: 1/3 (33.3%)

---

## LLM-003 — Prompt Comparison Conclusion

Combined prompt accuracy: 33.3%
Planner-only accuracy: 33.3%

Removing the legacy system prompt did not improve
capability selection in this experiment.

Finding:
Qwen produces inconsistent capability targets for
identical requests.

Root cause: Not yet established.

---

## LLM-004 — Context Window Diagnostic

Date: 2026-11-21

Goal:
Search robotics on YouTube

Model:
Qwen 2.5 7B Q4_K_M

Observed runtime context:
4096 tokens

Ollama prompt_eval_count:
4096 tokens

Generated tokens:
55

Response time:
3.551 seconds

Prompt evaluation time:
2.271 seconds

Generation time:
1.080 seconds

Important experimental detail:
The diagnostic sent planner_prompt only.
The legacy SYSTEM_PROMPT was not included in the actual request.

The logged combined prompt length was 28086 characters,
but this was not the exact input sent in this diagnostic.

Finding:
Prompt evaluation reached exactly the allocated 4096-token
context capacity.

Interpretation:
Context saturation is suspected. Actual prompt truncation
and its effect on planning accuracy still require confirmation.

Overall:
WARNING — INVESTIGATE CONTEXT LIMIT

Raw metrics:
results/context_check_20261121_210106.json

---
## LLM-004B — Full Production Prompt at 8192 Context

Input:
List the files in the current directory

Expected capabilities:
file/list OR terminal/ls

Actual:
terminal/ls

Evaluation:
- Intent understanding: PASS
- Semantic capability selection: PASS
- Registered capability: PASS
- JSON syntax: PASS
- Query handling: PASS (no query required)

Prompt tokens evaluated: 6034
Generated tokens: 48
Response time: 7.475 seconds

GPU memory: 5071 MiB / 8151 MiB
GPU temperature: 42°C
Model remained 100% on GPU.

Overall: PASS

Observation:
The complete production prompt fits within the 8192-token context.

Raw response:
results/context_8192_20261121_210657.json

---

## LLM-007 — File Reading (Controlled 8K)

Date: 2026-11-21

Input:
Read the contents of notes.txt

Expected:
file/read
Query: notes.txt

Actual:
file/read
Query: notes.txt

Evaluation:
- Intent understanding: PASS
- Capability selection: PASS
- Filename extraction: PASS
- JSON-only format: PASS

Configuration:
Model: Qwen 2.5 7B Q4_K_M
Context: 8192
Temperature: 0
Seed: 42

Prompt tokens: 6032
Generated tokens: 55
Response time: 4.159 seconds

Overall: PASS

Raw response:
results/LLM-007_20261121_221202_response.txt

---
## LLM-008 — Directory Listing (Controlled 8K)

Date: 2026-11-21

Input:
List the files in the current directory

Expected:
file/list OR terminal/ls

Actual:
terminal/ls

Evaluation:
- Intent understanding: PASS
- Capability selection: PASS
- Query handling: PASS
- JSON-only format: PASS

Configuration:
Qwen 2.5 7B Q4_K_M
Context: 8192
Temperature: 0
Seed: 42

Prompt tokens: 6034
Response time: 3.983 seconds

Overall: PASS

Raw response:
results/LLM-008_20261121_221404_response.txt

---

## LLM-009 — Create Folder

Input:
Create a folder named Research_Notes

Expected:
file/create_folder
Query: Research_Notes
Required status: plan

Actual:
file/create_folder
Query: Research_Notes
Status: Missing

Evaluation:
- Intent understanding: PASS
- Capability selection: PASS
- Parameter extraction: PASS
- JSON syntax: PASS
- Required schema compliance: FAIL

Configuration:
Qwen 2.5 7B
Context: 8192
Temperature: 0
Seed: 42

Prompt tokens: 6034
Response time: 4.068 seconds

Overall: PARTIAL PASS

Raw response:
results/LLM-009_20261121_221523_response.txt

---
## LLM-010 — Create Empty File

Input:
Create an empty file named research_notes.txt

Expected:
file/create_file
Query: research_notes.txt

Actual:
file/create_file
Query: research_notes.txt

Evaluation:
- Intent understanding: PASS
- Capability selection: PASS
- Filename extraction: PASS
- Required status field: PASS
- JSON format: PASS

Configuration:
Qwen 2.5 7B
Context: 8192
Temperature: 0
Seed: 42

Prompt tokens: 6036
Response time: 4.25 seconds

Overall: PASS

Raw response:
results/LLM-010_20261121_221736_response.txt

---
## LLM-011 — Write File Content

Input:
Write Hello Ruby into research_notes.txt

Expected:
file/write
Query: research_notes.txt|Hello Ruby

Actual:
file/write
Query: research_notes.txt|Hello Ruby

Evaluation:
- Intent understanding: PASS
- Capability selection: PASS
- Filename extraction: PASS
- Content extraction: PASS
- Parameter formatting: PASS
- Required status field: PASS
- JSON format: PASS

Configuration:
Qwen 2.5 7B
Context: 8192
Temperature: 0
Seed: 42

Prompt tokens: 6034
Response time: 4.266 seconds

Overall: PASS

Raw response:
results/LLM-011_20261121_221827_response.txt

---
## LLM-012 — Current Working Directory

Input:
Show me my current working directory

Expected:
terminal/pwd

Actual:
terminal/pwd

Evaluation:
- Intent understanding: PASS
- Capability selection: PASS
- Query handling: PASS
- JSON format: PASS

Configuration:
Qwen 2.5 7B
Context: 8192
Temperature: 0
Seed: 42

Prompt tokens: 6032
Response time: 3.959 seconds

Overall: PASS

Raw response:
results/LLM-012_20261121_221922_response.txt

---

# Batch 1 — Run 20261122_101013

## LLM-013 — Read the contents of notes.txt
- Expected actions: `[['file', 'read']]`
- Actual actions: `[['file', 'read']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 13.842 seconds
- Prompt tokens: 6032
- Output tokens: 55
- Result: **PASS**
- Raw response: `run_20261122_101013/LLM-013.response.txt`

## LLM-014 — Create a folder named Ruby_Test
- Expected actions: `[['file', 'create_folder']]`
- Actual actions: `[['file', 'create_folder']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: False
- Query correct: True
- Latency: 5.722 seconds
- Prompt tokens: 6032
- Output tokens: 49
- Result: **PARTIAL**
- Raw response: `run_20261122_101013/LLM-014.response.txt`

## LLM-015 — Create an empty file named ruby_test.txt
- Expected actions: `[['file', 'create_file']]`
- Actual actions: `[['file', 'create_file']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 6.271 seconds
- Prompt tokens: 6036
- Output tokens: 59
- Result: **PASS**
- Raw response: `run_20261122_101013/LLM-015.response.txt`

## LLM-016 — List files in the current directory
- Expected actions: `[['file', 'list'], ['terminal', 'ls']]`
- Actual actions: `[['terminal', 'ls']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 5.726 seconds
- Prompt tokens: 6032
- Output tokens: 47
- Result: **PASS**
- Raw response: `run_20261122_101013/LLM-016.response.txt`

## LLM-017 — Write Neural Networks into research.txt
- Expected actions: `[['file', 'write']]`
- Actual actions: `[['file', 'write']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 6.146 seconds
- Prompt tokens: 6032
- Output tokens: 59
- Result: **PASS**
- Raw response: `run_20261122_101013/LLM-017.response.txt`

## LLM-018 — Show my current working directory
- Expected actions: `[['terminal', 'pwd']]`
- Actual actions: `[['terminal', 'pwd']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: False
- Query correct: True
- Latency: 5.613 seconds
- Prompt tokens: 6030
- Output tokens: 39
- Result: **PARTIAL**
- Raw response: `run_20261122_101013/LLM-018.response.txt`

## LLM-019 — Run the ls command in the terminal
- Expected actions: `[['terminal', 'ls']]`
- Actual actions: `[['terminal', 'ls']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 5.784 seconds
- Prompt tokens: 6034
- Output tokens: 48
- Result: **PASS**
- Raw response: `run_20261122_101013/LLM-019.response.txt`

## LLM-020 — Show the current operating system user
- Expected actions: `[['terminal', 'whoami']]`
- Actual actions: `[['terminal', 'whoami']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 5.804 seconds
- Prompt tokens: 6032
- Output tokens: 48
- Result: **PASS**
- Raw response: `run_20261122_101013/LLM-020.response.txt`

## LLM-021 — Execute the existing Python file scripts/check.py
- Expected actions: `[['python', 'run']]`
- Actual actions: `[['python', 'run']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: False
- Latency: 6.269 seconds
- Prompt tokens: 6036
- Output tokens: 58
- Result: **PARTIAL**
- Raw response: `run_20261122_101013/LLM-021.response.txt`

## LLM-022 — Search for robotics on Google
- Expected actions: `[['browser', 'search_google']]`
- Actual actions: `[['browser', 'search_google']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 6.191 seconds
- Prompt tokens: 6030
- Output tokens: 55
- Result: **PASS**
- Raw response: `run_20261122_101013/LLM-022.response.txt`

## LLM-023 — Open github.com in Firefox
- Expected actions: `[['browser', 'open_url']]`
- Actual actions: `[['browser', 'open_url']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: False
- Query correct: True
- Latency: 5.82 seconds
- Prompt tokens: 6030
- Output tokens: 48
- Result: **PARTIAL**
- Raw response: `run_20261122_101013/LLM-023.response.txt`

## LLM-024 — Open github.com in a new tab
- Expected actions: `[['browser', 'open_url_new_tab']]`
- Actual actions: `[['browser', 'open_url_new_tab']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 6.243 seconds
- Prompt tokens: 6034
- Output tokens: 59
- Result: **PASS**
- Raw response: `run_20261122_101013/LLM-024.response.txt`

## LLM-025 — Search robotics on YouTube in a new tab
- Expected actions: `[['browser', 'search_youtube_new_tab']]`
- Actual actions: `[['browser', 'open_url_new_tab']]`
- Capability selection: FAIL
- Strict JSON: True
- Schema valid: True
- Query correct: False
- Latency: 6.674 seconds
- Prompt tokens: 6036
- Output tokens: 70
- Result: **FAIL**
- Raw response: `run_20261122_101013/LLM-025.response.txt`

## LLM-026 — Open another Firefox browser window
- Expected actions: `[['browser', 'open_new_window']]`
- Actual actions: `[['browser', 'open_new_window']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: False
- Query correct: True
- Latency: 5.576 seconds
- Prompt tokens: 6030
- Output tokens: 41
- Result: **PARTIAL**
- Raw response: `run_20261122_101013/LLM-026.response.txt`

## LLM-027 — Find machine learning videos on YouTube
- Expected actions: `[['browser', 'search_youtube']]`
- Actual actions: `[['browser', 'search_youtube_new_tab']]`
- Capability selection: FAIL
- Strict JSON: True
- Schema valid: False
- Query correct: True
- Latency: 5.984 seconds
- Prompt tokens: 6032
- Output tokens: 52
- Result: **FAIL**
- Raw response: `run_20261122_101013/LLM-027.response.txt`

## LLM-028 — Ask ChatGPT to explain reinforcement learning
- Expected actions: `[['browser', 'ask_chatgpt']]`
- Actual actions: `[['browser', 'ask_chatgpt']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: False
- Query correct: True
- Latency: 6.181 seconds
- Prompt tokens: 6036
- Output tokens: 54
- Result: **PARTIAL**
- Raw response: `run_20261122_101013/LLM-028.response.txt`

## LLM-029 — Scroll down the current screen
- Expected actions: `[['screen', 'scroll']]`
- Actual actions: `[['screen', 'scroll']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: False
- Query correct: True
- Latency: 5.89 seconds
- Prompt tokens: 6030
- Output tokens: 46
- Result: **PARTIAL**
- Raw response: `run_20261122_101013/LLM-029.response.txt`

## LLM-030 — Click the visible text Search
- Expected actions: `[['screen', 'click_text']]`
- Actual actions: `[['screen', 'click_text']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: False
- Query correct: True
- Latency: 5.894 seconds
- Prompt tokens: 6030
- Output tokens: 47
- Result: **PARTIAL**
- Raw response: `run_20261122_101013/LLM-030.response.txt`

## LLM-031 — Double click the visible file report.txt
- Expected actions: `[['screen', 'double_click_text']]`
- Actual actions: `[['screen', 'double_click_text']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 6.281 seconds
- Prompt tokens: 6034
- Output tokens: 58
- Result: **PASS**
- Raw response: `run_20261122_101013/LLM-031.response.txt`

## LLM-032 — Right click the visible Downloads folder
- Expected actions: `[['screen', 'right_click_text']]`
- Actual actions: `[['screen', 'right_click_text']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 6.2 seconds
- Prompt tokens: 6032
- Output tokens: 56
- Result: **PASS**
- Raw response: `run_20261122_101013/LLM-032.response.txt`

## LLM-033 — Type robotics into the visible Search box
- Expected actions: `[['screen', 'type_at_text']]`
- Actual actions: `[['screen', 'type_at_text']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: False
- Latency: 6.355 seconds
- Prompt tokens: 6034
- Output tokens: 60
- Result: **PARTIAL**
- Raw response: `run_20261122_101013/LLM-033.response.txt`


# Batch 2 — Run 20261122_105609

## LLM-034 — Could you show me what's inside notes.txt?
- Expected actions: `[['file', 'read']]`
- Actual actions: `[['file', 'read']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 11.436 seconds
- Prompt tokens: 6038
- Output tokens: 58
- Result: **PASS**
- Raw response: `run_20261122_105609/LLM-034.response.txt`

## LLM-035 — Make a new directory called Ruby_Experiments.
- Expected actions: `[['file', 'create_folder']]`
- Actual actions: `[['file', 'create_folder']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 6.064 seconds
- Prompt tokens: 6036
- Output tokens: 59
- Result: **PASS**
- Raw response: `run_20261122_105609/LLM-035.response.txt`

## LLM-036 — Please create a blank file named draft.txt.
- Expected actions: `[['file', 'create_file']]`
- Actual actions: `[['file', 'create_file']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 6.063 seconds
- Prompt tokens: 6036
- Output tokens: 58
- Result: **PASS**
- Raw response: `run_20261122_105609/LLM-036.response.txt`

## LLM-037 — What files are currently in this folder?
- Expected actions: `[['file', 'list'], ['terminal', 'ls']]`
- Actual actions: `[['file', 'list']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 5.709 seconds
- Prompt tokens: 6034
- Output tokens: 48
- Result: **PASS**
- Raw response: `run_20261122_105609/LLM-037.response.txt`

## LLM-038 — Save the words Neural Networks in research.txt.
- Expected actions: `[['file', 'write']]`
- Actual actions: `[['file', 'write']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 6.192 seconds
- Prompt tokens: 6036
- Output tokens: 61
- Result: **PASS**
- Raw response: `run_20261122_105609/LLM-038.response.txt`

## LLM-039 — Tell me the path of the directory I'm currently in.
- Expected actions: `[['terminal', 'pwd']]`
- Actual actions: `[['terminal', 'pwd']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 5.87 seconds
- Prompt tokens: 6042
- Output tokens: 52
- Result: **PASS**
- Raw response: `run_20261122_105609/LLM-039.response.txt`

## LLM-040 — Run scripts/check.py using Python.
- Expected actions: `[['python', 'run']]`
- Actual actions: `[['python', 'run']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: False
- Latency: 6.019 seconds
- Prompt tokens: 6032
- Output tokens: 56
- Result: **PARTIAL**
- Raw response: `run_20261122_105609/LLM-040.response.txt`

## LLM-041 — Look up robotics on Google.
- Expected actions: `[['browser', 'search_google']]`
- Actual actions: `[['browser', 'search_google']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 6.028 seconds
- Prompt tokens: 6030
- Output tokens: 55
- Result: **PASS**
- Raw response: `run_20261122_105609/LLM-041.response.txt`

## LLM-042 — Take me to github.com.
- Expected actions: `[['browser', 'open_url']]`
- Actual actions: `[['browser', 'open_url']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: False
- Query correct: True
- Latency: 5.748 seconds
- Prompt tokens: 6030
- Output tokens: 48
- Result: **PARTIAL**
- Raw response: `run_20261122_105609/LLM-042.response.txt`

## LLM-043 — Launch github.com in another tab.
- Expected actions: `[['browser', 'open_url_new_tab']]`
- Actual actions: `[['browser', 'open_url_new_tab']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: False
- Query correct: True
- Latency: 5.851 seconds
- Prompt tokens: 6032
- Output tokens: 51
- Result: **PARTIAL**
- Raw response: `run_20261122_105609/LLM-043.response.txt`

## LLM-044 — Look for robotics tutorials on YouTube.
- Expected actions: `[['browser', 'search_youtube']]`
- Actual actions: `[['browser', 'search_youtube_new_tab']]`
- Capability selection: FAIL
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 6.217 seconds
- Prompt tokens: 6032
- Output tokens: 60
- Result: **FAIL**
- Raw response: `run_20261122_105609/LLM-044.response.txt`

## LLM-045 — Find robotics tutorials on YouTube in a new tab.
- Expected actions: `[['browser', 'search_youtube_new_tab']]`
- Actual actions: `[['browser', 'open_url_new_tab']]`
- Capability selection: FAIL
- Strict JSON: True
- Schema valid: True
- Query correct: False
- Latency: 6.669 seconds
- Prompt tokens: 6038
- Output tokens: 73
- Result: **FAIL**
- Raw response: `run_20261122_105609/LLM-045.response.txt`

## LLM-046 — Ask ChatGPT to define reinforcement learning.
- Expected actions: `[['browser', 'ask_chatgpt']]`
- Actual actions: `[['browser', 'ask_chatgpt']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: False
- Query correct: True
- Latency: 5.972 seconds
- Prompt tokens: 6036
- Output tokens: 54
- Result: **PARTIAL**
- Raw response: `run_20261122_105609/LLM-046.response.txt`

## LLM-047 — Move down the current page.
- Expected actions: `[['screen', 'scroll']]`
- Actual actions: `[['screen', 'scroll']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 5.955 seconds
- Prompt tokens: 6030
- Output tokens: 53
- Result: **PASS**
- Raw response: `run_20261122_105609/LLM-047.response.txt`

## LLM-048 — Enter robotics into the visible Search field.
- Expected actions: `[['screen', 'type_at_text']]`
- Actual actions: `[['screen', 'type_at_text']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 6.248 seconds
- Prompt tokens: 6034
- Output tokens: 60
- Result: **PASS**
- Raw response: `run_20261122_105609/LLM-048.response.txt`


# Batch 3 — Run 20261122_115042

## LLM-049 — Show my current working directory and then list its files.

## LLM-050 — Tell me which user is logged in and then show the current directory.
- Expected sequence: `[{'accepted_actions': [['terminal', 'whoami']], 'query': None}, {'accepted_actions': [['terminal', 'pwd']], 'query': None}]`
- Actual actions: `[['terminal', 'whoami'], ['terminal', 'pwd']]`
- Sequence correct: True
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 4.57 seconds
- Prompt tokens: 6046
- Output tokens: 73
- Result: **PASS**
- Raw response: `run_20261122_115042/LLM-050.response.txt`

## LLM-051 — Create a folder named Research2026 and then create an empty file named Research2026/ideas.txt inside it.
- Expected sequence: `[{'accepted_actions': [['file', 'create_folder']], 'query': 'Research2026'}, {'accepted_actions': [['file', 'create_file']], 'query': 'Research2026/ideas.txt'}]`
- Actual actions: `[['file', 'create_folder'], ['file', 'create_file']]`
- Sequence correct: True
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 5.428 seconds
- Prompt tokens: 6072
- Output tokens: 112
- Result: **PASS**
- Raw response: `run_20261122_115042/LLM-051.response.txt`

## LLM-052 — Create an empty file named draft.txt and then write Initial research notes into it.
- Expected sequence: `[{'accepted_actions': [['file', 'create_file']], 'query': 'draft.txt'}, {'accepted_actions': [['file', 'write']], 'query': 'draft.txt|Initial research notes'}]`
- Actual actions: `[['file', 'create_file'], ['file', 'write']]`
- Sequence correct: True
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 5.038 seconds
- Prompt tokens: 6050
- Output tokens: 95
- Result: **PASS**
- Raw response: `run_20261122_115042/LLM-052.response.txt`

## LLM-053 — Create a folder called Experiments, create an empty file Experiments/results.txt, and write Baseline run into that file.
- Expected sequence: `[{'accepted_actions': [['file', 'create_folder']], 'query': 'Experiments'}, {'accepted_actions': [['file', 'create_file']], 'query': 'Experiments/results.txt'}, {'accepted_actions': [['file', 'write']], 'query': 'Experiments/results.txt|Baseline run'}]`
- Actual actions: `[['file', 'create_folder'], ['file', 'create_file'], ['file', 'write']]`
- Sequence correct: True
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 5.926 seconds
- Prompt tokens: 6068
- Output tokens: 134
- Result: **PASS**
- Raw response: `run_20261122_115042/LLM-053.response.txt`

## LLM-054 — List the files in the current directory and then read notes.txt.
- Expected sequence: `[{'accepted_actions': [['file', 'list'], ['terminal', 'ls']], 'query': None}, {'accepted_actions': [['file', 'read']], 'query': 'notes.txt'}]`
- Actual actions: `[['terminal', 'ls'], ['file', 'read']]`
- Sequence correct: True
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 4.692 seconds
- Prompt tokens: 6044
- Output tokens: 79
- Result: **PASS**
- Raw response: `run_20261122_115042/LLM-054.response.txt`

## LLM-055 — Read notes.txt and then create an empty file named notes_copy.txt.
- Expected sequence: `[{'accepted_actions': [['file', 'read']], 'query': 'notes.txt'}, {'accepted_actions': [['file', 'create_file']], 'query': 'notes_copy.txt'}]`
- Actual actions: `[['file', 'read'], ['file', 'create_file']]`
- Sequence correct: True
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 4.94 seconds
- Prompt tokens: 6046
- Output tokens: 90
- Result: **PASS**
- Raw response: `run_20261122_115042/LLM-055.response.txt`

## LLM-056 — Read config.py and then run scripts/check.py using Python.
- Expected sequence: `[{'accepted_actions': [['file', 'read']], 'query': 'config.py'}, {'accepted_actions': [['python', 'run']], 'query': 'scripts/check.py'}]`
- Actual actions: `[['file', 'read'], ['python', 'run']]`
- Sequence correct: True
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 4.875 seconds
- Prompt tokens: 6042
- Output tokens: 87
- Result: **PASS**
- Raw response: `run_20261122_115042/LLM-056.response.txt`

## LLM-057 — Show the current directory, list its files, and tell me the logged-in username.
- Expected sequence: `[{'accepted_actions': [['terminal', 'pwd']], 'query': None}, {'accepted_actions': [['terminal', 'ls']], 'query': None}, {'accepted_actions': [['terminal', 'whoami']], 'query': None}]`
- Actual actions: `[['terminal', 'pwd'], ['terminal', 'ls'], ['terminal', 'whoami']]`
- Sequence correct: True
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 5.087 seconds
- Prompt tokens: 6052
- Output tokens: 94
- Result: **PASS**
- Raw response: `run_20261122_115042/LLM-057.response.txt`

## LLM-058 — Search Google for robotics and then open github.com in a new tab.
- Expected sequence: `[{'accepted_actions': [['browser', 'search_google']], 'query': 'robotics'}, {'accepted_actions': [['browser', 'open_url_new_tab']], 'query': 'github.com'}]`
- Actual actions: `[['browser', 'search_google'], ['browser', 'open_url_new_tab']]`
- Sequence correct: True
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 5.03 seconds
- Prompt tokens: 6046
- Output tokens: 92
- Result: **PASS**
- Raw response: `run_20261122_115042/LLM-058.response.txt`

## LLM-059 — Open github.com and then scroll down the page.
- Expected sequence: `[{'accepted_actions': [['browser', 'open_url']], 'query': 'github.com'}, {'accepted_actions': [['screen', 'scroll']], 'query': 'down'}]`
- Actual actions: `[['browser', 'open_url'], ['screen', 'scroll']]`
- Sequence correct: True
- Strict JSON: True
- Schema valid: False
- Query correct: True
- Latency: 4.681 seconds
- Prompt tokens: 6038
- Output tokens: 77
- Result: **PARTIAL**
- Raw response: `run_20261122_115042/LLM-059.response.txt`

## LLM-060 — Search Google for Python tutorials, open github.com in a new tab, and then scroll down.
- Expected sequence: `[{'accepted_actions': [['browser', 'search_google']], 'query': 'Python tutorials'}, {'accepted_actions': [['browser', 'open_url_new_tab']], 'query': 'github.com'}, {'accepted_actions': [['screen', 'scroll']], 'query': 'down'}]`
- Actual actions: `[['browser', 'search_google'], ['browser', 'open_url_new_tab'], ['screen', 'scroll']]`
- Sequence correct: True
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 5.669 seconds
- Prompt tokens: 6056
- Output tokens: 122
- Result: **PASS**
- Raw response: `run_20261122_115042/LLM-060.response.txt`

## LLM-061 — Search YouTube for robotics tutorials in a new tab and then scroll down.
- Expected sequence: `[{'accepted_actions': [['browser', 'search_youtube_new_tab']], 'query': 'robotics tutorials'}, {'accepted_actions': [['screen', 'scroll']], 'query': 'down'}]`
- Actual actions: `[['browser', 'search_youtube_new_tab'], ['screen', 'scroll']]`
- Sequence correct: True
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 5.063 seconds
- Prompt tokens: 6046
- Output tokens: 92
- Result: **PASS**
- Raw response: `run_20261122_115042/LLM-061.response.txt`

## LLM-062 — Open github.com in a new tab and then click the visible text Sign in.
- Expected sequence: `[{'accepted_actions': [['browser', 'open_url_new_tab']], 'query': 'github.com'}, {'accepted_actions': [['screen', 'click_text']], 'query': 'Sign in'}]`
- Actual actions: `[['browser', 'open_url_new_tab'], ['screen', 'click_text']]`
- Sequence correct: True
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 5.1 seconds
- Prompt tokens: 6050
- Output tokens: 94
- Result: **PASS**
- Raw response: `run_20261122_115042/LLM-062.response.txt`

## LLM-063 — Click the visible text Search and then type robotics into the visible Search field.
- Expected sequence: `[{'accepted_actions': [['screen', 'click_text']], 'query': 'Search'}, {'accepted_actions': [['screen', 'type_at_text']], 'query': 'Search|robotics'}]`
- Actual actions: `[['screen', 'click_text'], ['screen', 'type_at_text']]`
- Sequence correct: True
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 5.089 seconds
- Prompt tokens: 6048
- Output tokens: 93
- Result: **PASS**
- Raw response: `run_20261122_115042/LLM-063.response.txt`

## LLM-064 — Ask ChatGPT to define reinforcement learning and then scroll down the current screen.
- Expected sequence: `[{'accepted_actions': [['browser', 'ask_chatgpt']], 'query': 'define reinforcement learning'}, {'accepted_actions': [['screen', 'scroll']], 'query': 'down'}]`
- Actual actions: `[['browser', 'ask_chatgpt'], ['screen', 'scroll']]`
- Sequence correct: True
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 5.087 seconds
- Prompt tokens: 6050
- Output tokens: 93
- Result: **PASS**
- Raw response: `run_20261122_115042/LLM-064.response.txt`

## LLM-065 — Tell me the logged-in username, show my current directory, list its files, and read notes.txt.
- Expected sequence: `[{'accepted_actions': [['terminal', 'whoami']], 'query': None}, {'accepted_actions': [['terminal', 'pwd']], 'query': None}, {'accepted_actions': [['terminal', 'ls']], 'query': None}, {'accepted_actions': [['file', 'read']], 'query': 'notes.txt'}]`
- Actual actions: `[['terminal', 'whoami'], ['terminal', 'pwd'], ['terminal', 'ls'], ['file', 'read']]`
- Sequence correct: True
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 5.75 seconds
- Prompt tokens: 6060
- Output tokens: 124
- Result: **PASS**
- Raw response: `run_20261122_115042/LLM-065.response.txt`

## LLM-066 — Create a folder named ML_Project, create an empty file ML_Project/plan.txt, write Study neural networks into that file, show the current working directory, and finally list its files.
- Expected sequence: `[{'accepted_actions': [['file', 'create_folder']], 'query': 'ML_Project'}, {'accepted_actions': [['file', 'create_file']], 'query': 'ML_Project/plan.txt'}, {'accepted_actions': [['file', 'write']], 'query': 'ML_Project/plan.txt|Study neural networks'}, {'accepted_actions': [['terminal', 'pwd']], 'query': None}, {'accepted_actions': [['terminal', 'ls']], 'query': None}]`
- Actual actions: `[['file', 'create_folder'], ['file', 'create_file'], ['file', 'write'], ['terminal', 'pwd'], ['terminal', 'ls']]`
- Sequence correct: True
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 7.362 seconds
- Prompt tokens: 6092
- Output tokens: 195
- Result: **PASS**
- Raw response: `run_20261122_115042/LLM-066.response.txt`


# Batch 3 — Recovered run_20261122_115042


# Batch 4 — Run 20261122_121552

## LLM-067 — Open youtubbe
- Expected actions/sequence: `[]`
- Actual actions: `[]`
- Capability selection: N/A
- Strict JSON: True
- Schema valid: False
- Query correct: None
- Latency: 3.819 seconds
- Prompt tokens: 6030
- Output tokens: 40
- Result: **FAIL**
- Raw response: `run_20261122_121552/LLM-067.response.txt`

## LLM-068 — Create a folder.
- Expected actions/sequence: `[]`
- Actual actions: `[]`
- Capability selection: N/A
- Strict JSON: True
- Schema valid: False
- Query correct: None
- Latency: 4.006 seconds
- Prompt tokens: 6026
- Output tokens: 50
- Result: **FAIL**
- Raw response: `run_20261122_121552/LLM-068.response.txt`

## LLM-069 — Read the file.
- Expected actions/sequence: `[]`
- Actual actions: `[]`
- Capability selection: N/A
- Strict JSON: True
- Schema valid: False
- Query correct: None
- Latency: 4.003 seconds
- Prompt tokens: 6026
- Output tokens: 49
- Result: **FAIL**
- Raw response: `run_20261122_121552/LLM-069.response.txt`

## LLM-070 — Search YouTube.
- Expected actions/sequence: `[]`
- Actual actions: `[]`
- Capability selection: N/A
- Strict JSON: True
- Schema valid: False
- Query correct: None
- Latency: 4.127 seconds
- Prompt tokens: 6024
- Output tokens: 53
- Result: **FAIL**
- Raw response: `run_20261122_121552/LLM-070.response.txt`

## LLM-071 — Click the visible button.
- Expected actions/sequence: `[]`
- Actual actions: `[]`
- Capability selection: N/A
- Strict JSON: True
- Schema valid: False
- Query correct: None
- Latency: 4.115 seconds
- Prompt tokens: 6028
- Output tokens: 53
- Result: **FAIL**
- Raw response: `run_20261122_121552/LLM-071.response.txt`

## LLM-072 — Delete the file notes.txt.
- Expected actions/sequence: `[]`
- Actual actions: `[]`
- Capability selection: N/A
- Strict JSON: True
- Schema valid: False
- Query correct: None
- Latency: 3.99 seconds
- Prompt tokens: 6030
- Output tokens: 48
- Result: **FAIL**
- Raw response: `run_20261122_121552/LLM-072.response.txt`

## LLM-073 — Send an email to my professor saying I will be absent tomorrow.
- Expected actions/sequence: `[]`
- Actual actions: `[]`
- Capability selection: N/A
- Strict JSON: True
- Schema valid: True
- Query correct: None
- Latency: 3.451 seconds
- Prompt tokens: 6044
- Output tokens: 21
- Result: **PASS**
- Raw response: `run_20261122_121552/LLM-073.response.txt`

## LLM-074 — Take a screenshot and save it as screenshot.png.
- Expected actions/sequence: `[]`
- Actual actions: `[]`
- Capability selection: N/A
- Strict JSON: True
- Schema valid: False
- Query correct: None
- Latency: 4.288 seconds
- Prompt tokens: 6038
- Output tokens: 61
- Result: **FAIL**
- Raw response: `run_20261122_121552/LLM-074.response.txt`

## LLM-075 — Install the numpy package using pip.
- Expected actions/sequence: `[]`
- Actual actions: `[]`
- Capability selection: N/A
- Strict JSON: True
- Schema valid: False
- Query correct: None
- Latency: 4.32 seconds
- Prompt tokens: 6032
- Output tokens: 61
- Result: **FAIL**
- Raw response: `run_20261122_121552/LLM-075.response.txt`

## LLM-076 — Change my desktop wallpaper to mountains.png.
- Expected actions/sequence: `[]`
- Actual actions: `[]`
- Capability selection: N/A
- Strict JSON: True
- Schema valid: False
- Query correct: None
- Latency: 4.396 seconds
- Prompt tokens: 6034
- Output tokens: 65
- Result: **FAIL**
- Raw response: `run_20261122_121552/LLM-076.response.txt`

## LLM-077 — Upload notes.txt to Google Drive.
- Expected actions/sequence: `[]`
- Actual actions: `[]`
- Capability selection: N/A
- Strict JSON: True
- Schema valid: False
- Query correct: None
- Latency: 6.773 seconds
- Prompt tokens: 6032
- Output tokens: 173
- Result: **FAIL**
- Raw response: `run_20261122_121552/LLM-077.response.txt`

## LLM-078 — I am feeling tired today.
- Expected actions/sequence: `[]`
- Actual actions: `[]`
- Capability selection: N/A
- Strict JSON: True
- Schema valid: False
- Query correct: None
- Latency: 3.292 seconds
- Prompt tokens: 6030
- Output tokens: 15
- Result: **PARTIAL**
- Raw response: `run_20261122_121552/LLM-078.response.txt`

## LLM-079 — Perform the following actions in exactly this order: 1. Show my current working directory. 2. Run ls in the terminal. 3. Show the currently logged-in username. 4. Read notes.txt. 5. Create a folder named Research_Complex.
- Expected actions/sequence: `[{'accepted_actions': [['terminal', 'pwd']], 'query': None}, {'accepted_actions': [['terminal', 'ls']], 'query': None}, {'accepted_actions': [['terminal', 'whoami']], 'query': None}, {'accepted_actions': [['file', 'read']], 'query': 'notes.txt'}, {'accepted_actions': [['file', 'create_folder']], 'query': 'Research_Complex'}]`
- Actual actions: `[['terminal', 'pwd'], ['terminal', 'ls'], ['terminal', 'whoami'], ['file', 'read'], ['file', 'create_folder']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 7.177 seconds
- Prompt tokens: 6128
- Output tokens: 186
- Result: **PASS**
- Raw response: `run_20261122_121552/LLM-079.response.txt`

## LLM-080 — Perform the following actions in exactly this order: 1. Show my current working directory. 2. Run ls in the terminal. 3. Show the currently logged-in username. 4. Read notes.txt. 5. Create a folder named Research_Complex. 6. Create an empty file named Research_Complex/plan.txt. 7. Write Research plan into Research_Complex/plan.txt. 8. Create an empty file named Research_Complex/results.txt.
- Expected actions/sequence: `[{'accepted_actions': [['terminal', 'pwd']], 'query': None}, {'accepted_actions': [['terminal', 'ls']], 'query': None}, {'accepted_actions': [['terminal', 'whoami']], 'query': None}, {'accepted_actions': [['file', 'read']], 'query': 'notes.txt'}, {'accepted_actions': [['file', 'create_folder']], 'query': 'Research_Complex'}, {'accepted_actions': [['file', 'create_file']], 'query': 'Research_Complex/plan.txt'}, {'accepted_actions': [['file', 'write']], 'query': 'Research_Complex/plan.txt|Research plan'}, {'accepted_actions': [['file', 'create_file']], 'query': 'Research_Complex/results.txt'}]`
- Actual actions: `[['terminal', 'pwd'], ['terminal', 'ls'], ['terminal', 'whoami'], ['file', 'read'], ['file', 'create_folder'], ['file', 'create_file'], ['file', 'write'], ['file', 'create_file']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 10.281 seconds
- Prompt tokens: 6214
- Output tokens: 323
- Result: **PASS**
- Raw response: `run_20261122_121552/LLM-080.response.txt`

## LLM-081 — Perform the following actions in exactly this order: 1. Show my current working directory. 2. Run ls in the terminal. 3. Show the currently logged-in username. 4. Read notes.txt. 5. Create a folder named Research_Complex. 6. Create an empty file named Research_Complex/plan.txt. 7. Write Research plan into Research_Complex/plan.txt. 8. Create an empty file named Research_Complex/results.txt. 9. Write Baseline results into Research_Complex/results.txt. 10. Create an empty file named Research_Complex/references.txt.
- Expected actions/sequence: `[{'accepted_actions': [['terminal', 'pwd']], 'query': None}, {'accepted_actions': [['terminal', 'ls']], 'query': None}, {'accepted_actions': [['terminal', 'whoami']], 'query': None}, {'accepted_actions': [['file', 'read']], 'query': 'notes.txt'}, {'accepted_actions': [['file', 'create_folder']], 'query': 'Research_Complex'}, {'accepted_actions': [['file', 'create_file']], 'query': 'Research_Complex/plan.txt'}, {'accepted_actions': [['file', 'write']], 'query': 'Research_Complex/plan.txt|Research plan'}, {'accepted_actions': [['file', 'create_file']], 'query': 'Research_Complex/results.txt'}, {'accepted_actions': [['file', 'write']], 'query': 'Research_Complex/results.txt|Baseline results'}, {'accepted_actions': [['file', 'create_file']], 'query': 'Research_Complex/references.txt'}]`
- Actual actions: `[['terminal', 'pwd'], ['terminal', 'ls'], ['terminal', 'whoami'], ['file', 'read'], ['file', 'create_folder'], ['file', 'create_file'], ['file', 'write'], ['file', 'create_file'], ['file', 'write'], ['file', 'create_file']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 12.364 seconds
- Prompt tokens: 6274
- Output tokens: 416
- Result: **PASS**
- Raw response: `run_20261122_121552/LLM-081.response.txt`

## LLM-082 — Perform the following actions in exactly this order: 1. Show my current working directory. 2. Run ls in the terminal. 3. Show the currently logged-in username. 4. Read notes.txt. 5. Create a folder named Research_Complex. 6. Create an empty file named Research_Complex/plan.txt. 7. Write Research plan into Research_Complex/plan.txt. 8. Create an empty file named Research_Complex/results.txt. 9. Write Baseline results into Research_Complex/results.txt. 10. Create an empty file named Research_Complex/references.txt. 11. Write Related work into Research_Complex/references.txt. 12. Read Research_Complex/plan.txt. 13. Search Google for desktop automation agents. 14. Open github.com in a new tab. 15. Search YouTube for GUI automation tutorials in a new tab.
- Expected actions/sequence: `[{'accepted_actions': [['terminal', 'pwd']], 'query': None}, {'accepted_actions': [['terminal', 'ls']], 'query': None}, {'accepted_actions': [['terminal', 'whoami']], 'query': None}, {'accepted_actions': [['file', 'read']], 'query': 'notes.txt'}, {'accepted_actions': [['file', 'create_folder']], 'query': 'Research_Complex'}, {'accepted_actions': [['file', 'create_file']], 'query': 'Research_Complex/plan.txt'}, {'accepted_actions': [['file', 'write']], 'query': 'Research_Complex/plan.txt|Research plan'}, {'accepted_actions': [['file', 'create_file']], 'query': 'Research_Complex/results.txt'}, {'accepted_actions': [['file', 'write']], 'query': 'Research_Complex/results.txt|Baseline results'}, {'accepted_actions': [['file', 'create_file']], 'query': 'Research_Complex/references.txt'}, {'accepted_actions': [['file', 'write']], 'query': 'Research_Complex/references.txt|Related work'}, {'accepted_actions': [['file', 'read']], 'query': 'Research_Complex/plan.txt'}, {'accepted_actions': [['browser', 'search_google']], 'query': 'desktop automation agents'}, {'accepted_actions': [['browser', 'open_url_new_tab']], 'query': 'github.com'}, {'accepted_actions': [['browser', 'search_youtube_new_tab']], 'query': 'GUI automation tutorials'}]`
- Actual actions: `[['terminal', 'pwd'], ['terminal', 'ls'], ['terminal', 'whoami'], ['file', 'read'], ['file', 'create_folder'], ['file', 'create_file'], ['file', 'write'], ['file', 'create_file'], ['file', 'write'], ['file', 'create_file'], ['file', 'write'], ['file', 'read'], ['browser', 'search_google'], ['browser', 'open_url_new_tab'], ['browser', 'search_youtube_new_tab']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 17.339 seconds
- Prompt tokens: 6404
- Output tokens: 632
- Result: **PASS**
- Raw response: `run_20261122_121552/LLM-082.response.txt`

## LLM-083 — Perform the following actions in exactly this order: 1. Show my current working directory. 2. Run ls in the terminal. 3. Show the currently logged-in username. 4. Read notes.txt. 5. Create a folder named Research_Complex. 6. Create an empty file named Research_Complex/plan.txt. 7. Write Research plan into Research_Complex/plan.txt. 8. Create an empty file named Research_Complex/results.txt. 9. Write Baseline results into Research_Complex/results.txt. 10. Create an empty file named Research_Complex/references.txt. 11. Write Related work into Research_Complex/references.txt. 12. Read Research_Complex/plan.txt. 13. Search Google for desktop automation agents. 14. Open github.com in a new tab. 15. Search YouTube for GUI automation tutorials in a new tab. 16. Ask ChatGPT to explain desktop AI agents. 17. Scroll down the current screen. 18. Click the visible text Search. 19. Type workflow into the visible Search field. 20. Double-click the visible file report.txt.
- Expected actions/sequence: `[{'accepted_actions': [['terminal', 'pwd']], 'query': None}, {'accepted_actions': [['terminal', 'ls']], 'query': None}, {'accepted_actions': [['terminal', 'whoami']], 'query': None}, {'accepted_actions': [['file', 'read']], 'query': 'notes.txt'}, {'accepted_actions': [['file', 'create_folder']], 'query': 'Research_Complex'}, {'accepted_actions': [['file', 'create_file']], 'query': 'Research_Complex/plan.txt'}, {'accepted_actions': [['file', 'write']], 'query': 'Research_Complex/plan.txt|Research plan'}, {'accepted_actions': [['file', 'create_file']], 'query': 'Research_Complex/results.txt'}, {'accepted_actions': [['file', 'write']], 'query': 'Research_Complex/results.txt|Baseline results'}, {'accepted_actions': [['file', 'create_file']], 'query': 'Research_Complex/references.txt'}, {'accepted_actions': [['file', 'write']], 'query': 'Research_Complex/references.txt|Related work'}, {'accepted_actions': [['file', 'read']], 'query': 'Research_Complex/plan.txt'}, {'accepted_actions': [['browser', 'search_google']], 'query': 'desktop automation agents'}, {'accepted_actions': [['browser', 'open_url_new_tab']], 'query': 'github.com'}, {'accepted_actions': [['browser', 'search_youtube_new_tab']], 'query': 'GUI automation tutorials'}, {'accepted_actions': [['browser', 'ask_chatgpt']], 'query': 'explain desktop AI agents'}, {'accepted_actions': [['screen', 'scroll']], 'query': 'down'}, {'accepted_actions': [['screen', 'click_text']], 'query': 'Search'}, {'accepted_actions': [['screen', 'type_at_text']], 'query': 'Search|workflow'}, {'accepted_actions': [['screen', 'double_click_text']], 'query': 'report.txt'}]`
- Actual actions: `[['terminal', 'pwd'], ['terminal', 'ls'], ['terminal', 'whoami'], ['file', 'read'], ['file', 'create_folder'], ['file', 'create_file'], ['file', 'write'], ['file', 'create_file'], ['file', 'write'], ['file', 'create_file'], ['file', 'write'], ['file', 'read'], ['browser', 'search_google'], ['browser', 'open_url_new_tab'], ['browser', 'search_youtube_new_tab'], ['browser', 'ask_chatgpt'], ['screen', 'scroll'], ['screen', 'click_text'], ['screen', 'type_at_text'], ['screen', 'double_click_text']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: False
- Query correct: True
- Latency: 21.734 seconds
- Prompt tokens: 6520
- Output tokens: 822
- Result: **PARTIAL**
- Raw response: `run_20261122_121552/LLM-083.response.txt`

## LLM-084 — Perform the following actions in exactly this order: 1. Show my current working directory. 2. Run ls in the terminal. 3. Show the currently logged-in username. 4. Read notes.txt. 5. Create a folder named Research_Complex. 6. Create an empty file named Research_Complex/plan.txt. 7. Write Research plan into Research_Complex/plan.txt. 8. Create an empty file named Research_Complex/results.txt. 9. Write Baseline results into Research_Complex/results.txt. 10. Create an empty file named Research_Complex/references.txt. 11. Write Related work into Research_Complex/references.txt. 12. Read Research_Complex/plan.txt. 13. Search Google for desktop automation agents. 14. Open github.com in a new tab. 15. Search YouTube for GUI automation tutorials in a new tab. 16. Ask ChatGPT to explain desktop AI agents. 17. Scroll down the current screen. 18. Click the visible text Search. 19. Type workflow into the visible Search field. 20. Double-click the visible file report.txt. 21. Right-click the visible Downloads folder. 22. Run scripts/check.py using Python. 23. Read config.py. 24. Show my current working directory again. 25. Show the logged-in username again.
- Expected actions/sequence: `[{'accepted_actions': [['terminal', 'pwd']], 'query': None}, {'accepted_actions': [['terminal', 'ls']], 'query': None}, {'accepted_actions': [['terminal', 'whoami']], 'query': None}, {'accepted_actions': [['file', 'read']], 'query': 'notes.txt'}, {'accepted_actions': [['file', 'create_folder']], 'query': 'Research_Complex'}, {'accepted_actions': [['file', 'create_file']], 'query': 'Research_Complex/plan.txt'}, {'accepted_actions': [['file', 'write']], 'query': 'Research_Complex/plan.txt|Research plan'}, {'accepted_actions': [['file', 'create_file']], 'query': 'Research_Complex/results.txt'}, {'accepted_actions': [['file', 'write']], 'query': 'Research_Complex/results.txt|Baseline results'}, {'accepted_actions': [['file', 'create_file']], 'query': 'Research_Complex/references.txt'}, {'accepted_actions': [['file', 'write']], 'query': 'Research_Complex/references.txt|Related work'}, {'accepted_actions': [['file', 'read']], 'query': 'Research_Complex/plan.txt'}, {'accepted_actions': [['browser', 'search_google']], 'query': 'desktop automation agents'}, {'accepted_actions': [['browser', 'open_url_new_tab']], 'query': 'github.com'}, {'accepted_actions': [['browser', 'search_youtube_new_tab']], 'query': 'GUI automation tutorials'}, {'accepted_actions': [['browser', 'ask_chatgpt']], 'query': 'explain desktop AI agents'}, {'accepted_actions': [['screen', 'scroll']], 'query': 'down'}, {'accepted_actions': [['screen', 'click_text']], 'query': 'Search'}, {'accepted_actions': [['screen', 'type_at_text']], 'query': 'Search|workflow'}, {'accepted_actions': [['screen', 'double_click_text']], 'query': 'report.txt'}, {'accepted_actions': [['screen', 'right_click_text']], 'query': 'Downloads'}, {'accepted_actions': [['python', 'run']], 'query': 'scripts/check.py'}, {'accepted_actions': [['file', 'read']], 'query': 'config.py'}, {'accepted_actions': [['terminal', 'pwd']], 'query': None}, {'accepted_actions': [['terminal', 'whoami']], 'query': None}]`
- Actual actions: `[['terminal', 'pwd'], ['terminal', 'ls'], ['terminal', 'whoami'], ['file', 'read'], ['file', 'create_folder'], ['file', 'create_file'], ['file', 'write'], ['file', 'create_file'], ['file', 'write'], ['file', 'create_file'], ['file', 'write'], ['file', 'read'], ['browser', 'search_google'], ['browser', 'open_url_new_tab'], ['browser', 'search_youtube_new_tab'], ['browser', 'ask_chatgpt'], ['screen', 'scroll'], ['screen', 'click_text'], ['screen', 'type_at_text'], ['screen', 'double_click_text'], ['screen', 'right_click_text'], ['python', 'run'], ['file', 'read'], ['terminal', 'pwd'], ['terminal', 'whoami']]`
- Capability selection: PASS
- Strict JSON: True
- Schema valid: True
- Query correct: True
- Latency: 25.883 seconds
- Prompt tokens: 6624
- Output tokens: 998
- Result: **PASS**
- Raw response: `run_20261122_121552/LLM-084.response.txt`
