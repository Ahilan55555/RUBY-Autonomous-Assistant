from modules.agents.reasoning_agent import ReasoningAgent

agent = ReasoningAgent()


def make_element(name="Search", role="entry", bounds=None, states=None):
    return {
        "name": name,
        "role": role,
        "bounds": bounds if bounds is not None else {
            "x": 100, "y": 100, "width": 300, "height": 35
        },
        "states": states if states is not None else [
            "showing", "visible", "enabled", "editable"
        ],
    }


# 1. A valid text input should be selected.
valid = make_element(name="Search query")
result = agent.find_best_element([valid], role="text_input")
assert result is valid, result
print("PASS: valid text input is selected")

# 2. An element with missing geometry must be skipped.
missing_bounds = make_element(bounds=None)
missing_bounds["bounds"] = None
assert agent.find_best_element([missing_bounds], role="text_input") is None
print("PASS: missing bounds are rejected")

# 3. An element with a missing coordinate must be skipped.
incomplete_bounds = make_element(bounds={
    "x": 100, "y": 100, "width": 300
})
assert agent.find_best_element([incomplete_bounds]) is None
print("PASS: incomplete bounds are rejected")

# 4. Non-numeric coordinates must be skipped.
bad_bounds = make_element(bounds={
    "x": "left", "y": 100, "width": 300, "height": 35
})
assert agent.find_best_element([bad_bounds]) is None
print("PASS: non-numeric coordinates are rejected")

# 5. Zero-width geometry must be skipped.
zero_width = make_element(bounds={
    "x": 100, "y": 100, "width": 0, "height": 35
})
assert agent.find_best_element([zero_width]) is None
print("PASS: zero-width geometry is rejected")

# 6. A hidden input must be skipped.
hidden = make_element(states=["visible", "enabled", "editable"])
assert agent.find_best_element([hidden], role="text_input") is None
print("PASS: hidden text input is rejected")

# 7. A malformed entry among valid elements must not crash selection.
result = agent.find_best_element([
    None,
    {"name": "Broken"},
    make_element(name="Valid input"),
], role="text_input")
assert result is not None and result["name"] == "Valid input", result
print("PASS: malformed elements do not block valid candidates")

print("\nAll find_best_element regression tests passed.")
