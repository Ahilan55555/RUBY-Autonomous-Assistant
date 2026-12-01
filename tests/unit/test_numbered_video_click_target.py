import unittest

from modules.agents.iterative_gui import IterativeGUIExecutor


class FakeRect:
    def __init__(self, x, y, width, height):
        self.x = x
        self.y = y
        self.width = width
        self.height = height


class FakeComponent:
    def __init__(self, bounds):
        self.bounds = bounds

    def getExtents(self, _coordinate_type):
        return FakeRect(**self.bounds)


class FakeNode:
    def __init__(self, role, name="", bounds=None, children=None):
        self.role = role
        self.name = name
        self.bounds = bounds
        self.children = list(children or [])
        self.childCount = len(self.children)

    def getRoleName(self):
        return self.role

    def getChildAtIndex(self, index):
        return self.children[index]

    def queryComponent(self):
        return FakeComponent(self.bounds)


def make_video_link():
    heading = FakeNode(
        "heading",
        "Learn Math from START to FINISH",
        {"x": 1134, "y": 799, "width": 371, "height": 37},
    )
    section = FakeNode(
        "section",
        "",
        {"x": 1134, "y": 773, "width": 188, "height": 26},
        children=[
            FakeNode(
                "static",
                "",
                {"x": 1134, "y": 774, "width": 188, "height": 22},
            )
        ],
    )
    name = "Learn Math from START to FINISH www.youtube.com › watch"
    node = FakeNode(
        "link",
        name,
        {"x": 1134, "y": 775, "width": 371, "height": 48},
        children=[heading, section],
    )
    return {
        "role": "link",
        "name": name,
        "bounds": {"x": 1134, "y": 775, "width": 371, "height": 48},
        "node": node,
    }


class FakeUI:
    def __init__(self, element):
        self.element = element
        self.clicked_element = None

    def find_best_in_verified_browser_page(self, **_kwargs):
        return self.element

    def click(self, element):
        self.clicked_element = element
        bounds = element["bounds"]
        return {
            "success": True,
            "x": bounds["x"] + bounds["width"] // 2,
            "y": bounds["y"] + bounds["height"] // 2,
            "verified": False,
        }


class TestNumberedVideoClickTarget(unittest.TestCase):
    def test_refines_parent_centre_to_matching_heading_centre(self):
        element = make_video_link()
        refined = IterativeGUIExecutor._refine_numbered_video_click_target(element)

        self.assertIsNot(refined, element)
        self.assertEqual(refined["_click_target_refinement"], "matching_heading")
        self.assertEqual(
            refined["bounds"],
            {"x": 1134, "y": 799, "width": 371, "height": 37},
        )
        self.assertEqual(
            (
                refined["bounds"]["x"] + refined["bounds"]["width"] // 2,
                refined["bounds"]["y"] + refined["bounds"]["height"] // 2,
            ),
            (1319, 817),
        )
        self.assertGreaterEqual(817, element["bounds"]["y"])
        self.assertLess(817, element["bounds"]["y"] + element["bounds"]["height"])

    def test_falls_back_when_heading_centre_is_outside_parent(self):
        heading = FakeNode(
            "heading",
            "Learn Math from START to FINISH",
            {"x": 1134, "y": 820, "width": 371, "height": 37},
        )
        name = "Learn Math from START to FINISH www.youtube.com › watch"
        node = FakeNode(
            "link", name,
            {"x": 1134, "y": 775, "width": 371, "height": 48},
            [heading],
        )
        element = {"role": "link", "name": name, "bounds": node.bounds, "node": node}
        self.assertIs(
            IterativeGUIExecutor._refine_numbered_video_click_target(element),
            element,
        )

    def test_falls_back_when_no_matching_heading_exists(self):
        child = FakeNode(
            "heading",
            "Unrelated heading",
            {"x": 1134, "y": 799, "width": 371, "height": 37},
        )
        name = "Learn Math from START to FINISH www.youtube.com › watch"
        node = FakeNode(
            "link", name,
            {"x": 1134, "y": 775, "width": 371, "height": 48},
            [child],
        )
        element = {"role": "link", "name": name, "bounds": node.bounds, "node": node}
        self.assertIs(
            IterativeGUIExecutor._refine_numbered_video_click_target(element),
            element,
        )

    def test_falls_back_when_multiple_matching_headings_exist(self):
        name = "Learn Math from START to FINISH www.youtube.com › watch"
        one = FakeNode(
            "heading", "Learn Math from START to FINISH",
            {"x": 1134, "y": 799, "width": 371, "height": 37},
        )
        two = FakeNode(
            "heading", "Learn Math from START to FINISH",
            {"x": 1134, "y": 800, "width": 371, "height": 37},
        )
        node = FakeNode(
            "link", name,
            {"x": 1134, "y": 775, "width": 371, "height": 48},
            [one, two],
        )
        element = {"role": "link", "name": name, "bounds": node.bounds, "node": node}
        self.assertIs(
            IterativeGUIExecutor._refine_numbered_video_click_target(element),
            element,
        )

    def test_does_not_refine_non_link(self):
        element = make_video_link()
        element["role"] = "push button"
        self.assertIs(
            IterativeGUIExecutor._refine_numbered_video_click_target(element),
            element,
        )

    def test_executor_uses_refined_heading_only_for_numbered_link(self):
        element = make_video_link()
        executor = IterativeGUIExecutor.__new__(IterativeGUIExecutor)
        executor._verified_page = lambda _window_id=None: {"success": True}
        executor.ui = FakeUI(element)

        result = executor.execute({
            "intent": "browser",
            "target": "click_element",
            "query": "link|Learn Math from START to FINISH www.youtube.com › watch",
            "result_ordinal": 3,
            "result_href": "https://www.youtube.com/watch?v=abcdefghijk",
        })

        self.assertTrue(result["success"])
        self.assertEqual(result["click_target_refinement"], "matching_heading")
        self.assertEqual((result["x"], result["y"]), (1319, 817))
        self.assertIsNot(executor.ui.clicked_element, element)

    def test_executor_keeps_existing_centre_for_ordinary_link(self):
        element = make_video_link()
        executor = IterativeGUIExecutor.__new__(IterativeGUIExecutor)
        executor._verified_page = lambda _window_id=None: {"success": True}
        executor.ui = FakeUI(element)

        result = executor.execute({
            "intent": "browser",
            "target": "click_element",
            "query": "link|Learn Math from START to FINISH www.youtube.com › watch",
        })

        self.assertTrue(result["success"])
        self.assertNotIn("click_target_refinement", result)
        self.assertIs(executor.ui.clicked_element, element)
        self.assertEqual((result["x"], result["y"]), (1319, 799))


if __name__ == "__main__":
    unittest.main()
