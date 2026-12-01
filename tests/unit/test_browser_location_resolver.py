import unittest
from modules.perception.browser_location import BrowserLocationResolver


class TestBrowserLocationResolver(unittest.TestCase):
    def resolve(self, address, document, selected=True):
        return BrowserLocationResolver.resolve(
            address, document, selected_document_verified=selected
        )

    def test_full_url_must_match_selected_document(self):
        result = self.resolve(
            "https://www.youtube.com/watch?v=abc",
            "https://www.youtube.com/watch?v=abc",
        )
        self.assertTrue(result["identity_verified"])
        self.assertEqual(result["representation"], "url")

    def test_scheme_less_url_matches_document(self):
        result = self.resolve(
            "www.chatgpt.com/c/example", "https://www.chatgpt.com/c/example"
        )
        self.assertTrue(result["identity_verified"])

    def test_full_url_mismatch_is_rejected(self):
        result = self.resolve(
            "https://www.youtube.com/watch?v=wrong",
            "https://www.youtube.com/watch?v=correct",
        )
        self.assertFalse(result["identity_verified"])

    def test_internal_page_is_navigation_context_only(self):
        result = self.resolve("about:newtab", "about:newtab")
        self.assertFalse(result["identity_verified"])
        self.assertTrue(result["navigation_context_verified"])
        self.assertEqual(result["representation"], "internal_page")

    def test_internal_page_mismatch_is_rejected(self):
        result = self.resolve("about:newtab", "about:home")
        self.assertFalse(result["navigation_context_verified"])

    def test_google_search_term_matches_single_q(self):
        result = self.resolve("math", "https://www.google.com/search?q=math&sca_esv=123")
        self.assertTrue(result["identity_verified"])
        self.assertEqual(result["representation"], "search_term")

    def test_google_search_term_matches_multiword_query(self):
        result = self.resolve("machine learning", "https://www.google.com/search?q=machine+learning")
        self.assertTrue(result["identity_verified"])

    def test_google_search_term_matches_decoded_unicode_query(self):
        result = self.resolve("café", "https://www.google.com/search?q=caf%C3%A9")
        self.assertTrue(result["identity_verified"])

    def test_google_search_term_mismatch_is_rejected(self):
        result = self.resolve("math", "https://www.google.com/search?q=physics")
        self.assertFalse(result["identity_verified"])

    def test_google_search_term_that_looks_like_a_domain_is_matched_first(self):
        result = self.resolve("math.com", "https://www.google.com/search?q=math.com")
        self.assertTrue(result["identity_verified"])
        self.assertEqual(result["representation"], "search_term")

    def test_search_term_requires_selected_document_verification(self):
        result = self.resolve("math", "https://www.google.com/search?q=math", selected=False)
        self.assertFalse(result["identity_verified"])

    def test_non_google_search_term_is_rejected(self):
        result = self.resolve("math", "https://www.bing.com/search?q=math")
        self.assertFalse(result["identity_verified"])

    def test_lookalike_google_domain_is_rejected(self):
        result = self.resolve("math", "https://www.google.com.attacker.example/search?q=math")
        self.assertFalse(result["identity_verified"])

    def test_search_term_requires_google_search_path(self):
        result = self.resolve("math", "https://www.google.com/images?q=math")
        self.assertFalse(result["identity_verified"])

    def test_search_term_requires_exactly_one_q_parameter(self):
        result = self.resolve("math", "https://www.google.com/search?q=math&q=math")
        self.assertFalse(result["identity_verified"])

    def test_search_term_requires_https(self):
        result = self.resolve("math", "http://www.google.com/search?q=math")
        self.assertFalse(result["identity_verified"])

    def test_empty_or_control_character_value_is_rejected(self):
        for value in ("", "  ", "math\n"):
            with self.subTest(value=repr(value)):
                self.assertFalse(
                    self.resolve(value, "https://www.google.com/search?q=math")["identity_verified"]
                )

    def test_raw_search_term_is_not_returned(self):
        result = self.resolve(
            "private search phrase",
            "https://www.google.com/search?q=private+search+phrase",
        )
        self.assertTrue(result["identity_verified"])
        self.assertNotIn("private search phrase", repr(result))


if __name__ == "__main__":
    unittest.main()
