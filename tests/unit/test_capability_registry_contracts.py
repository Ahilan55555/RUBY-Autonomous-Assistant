import unittest

from core.capability_registry_v2 import (
    capabilities,
    register_capability,
    get_capability_definition,
)


class TestCapabilityRegistryContracts(unittest.TestCase):

    def setUp(self):
        self.intent = "test_contract_registry"
        capabilities.pop(self.intent, None)

    def tearDown(self):
        capabilities.pop(self.intent, None)

    def test_registers_parameter_schema(self):
        schema = {
            "query": {
                "type": "string",
                "required": True,
                "allow_empty": False,
            }
        }

        register_capability(
            intent=self.intent,
            target="read",
            capability=object(),
            parameters=schema,
        )

        definition = get_capability_definition(
            self.intent,
            "read",
        )

        self.assertEqual(definition["parameters"], schema)

    def test_legacy_registration_is_marked_undeclared(self):
        register_capability(
            self.intent,
            object(),
            "legacy",
        )

        definition = get_capability_definition(
            self.intent,
            "legacy",
        )

        self.assertIsNone(definition["parameters"])

    def test_unknown_capability_returns_none(self):
        self.assertIsNone(
            get_capability_definition(
                self.intent,
                "unknown",
            )
        )


    def test_registered_file_capabilities_have_descriptive_planner_metadata(self):
        # Import performs the normal Runtime V2 capability registrations.
        import core.register_capabilities  # noqa: F401

        for target in ("read", "list"):
            definition = get_capability_definition("file", target)
            self.assertIsNotNone(definition)
            self.assertTrue(definition["purpose"], target)
            self.assertTrue(definition["limitations"], target)
            self.assertTrue(definition["examples"], target)


if __name__ == "__main__":
    unittest.main()
