def create_ui_element(
    source,
    name,
    role,
    bounds,
    states=None,
    node=None,
    application=None,
    document=None
):

    return {
        "source": source,
        "name": name,
        "role": role,
        "bounds": bounds,
        "states": states,
        "node": node,
        "application": application,
        "document": document
    }