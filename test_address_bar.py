from modules.automation.accessibility import (
    find_application,
    get_ui_elements,
)


def main():
    app = find_application("firefox")

    if app is None:
        raise SystemExit("Firefox not found")

    for element in get_ui_elements(app):
        if (
            element.get("role") == "combo box"
            and element.get("name") == "Search with Google or enter address"
        ):
            node = element["node"]
            actions = node.queryAction()

            print("Address bar found")
            print("Action count:", actions.nActions)

            for index in range(actions.nActions):
                action_name = actions.getName(index)
                print("Action:", action_name)

                if action_name == "activate":
                    result = actions.doAction(index)
                    print("Activation result:", result)
                    return

            print("No activate action found")
            return

    print("Address bar not found")


if __name__ == "__main__":
    main()