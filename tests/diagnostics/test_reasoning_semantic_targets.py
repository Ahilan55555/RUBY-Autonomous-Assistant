from modules.agents.reasoning_agent import ReasoningAgent


def make_element(name, role="push button", x=100, y=100,
                 width=80, height=30,
                 states=None):
    return {
        "name": name,
        "role": role,
        "bounds": {
            "x": x,
            "y": y,
            "width": width,
            "height": height,
        },
        "states": states or ["showing", "visible", "enabled"],
    }


agent = ReasoningAgent()

# Test 1: An unrelated button must not block a valid search button.
elements = [
    make_element("New chat"),
    make_element("Search"),
]
result = agent.find_semantic_target(elements, "search button")
assert result["success"], result
assert result["element"]["name"] == "Search", result
print("PASS: unrelated button does not block search-button matching")

# Test 2: A send button must be identified after unrelated buttons.
elements = [
    make_element("Add files"),
    make_element("Send message"),
]
result = agent.find_semantic_target(elements, "send button")
assert result["success"], result
assert result["element"]["name"] == "Send message", result
print("PASS: unrelated button does not block send-button matching")

# Test 3: A button without positive semantic evidence must not match.
elements = [
    make_element("New chat"),
    make_element("Voice input"),
]
result = agent.find_semantic_target(elements, "search button")
assert not result["success"], result
print("PASS: search-button matching rejects unrelated buttons")

# Test 4: A hidden search button must not be selected.
elements = [
    make_element("Search", states=["visible", "enabled"]),
]
result = agent.find_semantic_target(elements, "search button")
assert not result["success"], result
print("PASS: hidden search button is rejected")

print("\nAll semantic-target regression tests passed.")
