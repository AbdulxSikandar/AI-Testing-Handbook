"""
test_guest_access_exposure.py — implements Handbook Ch.63's most critical
test case (EXP-01 / EXP-03): confirming a genuinely unauthenticated guest
session cannot reach records or fields it shouldn't.

Book Part: Part V & VII, Ch.63 (Experience Cloud).

This test deliberately uses a fresh, unauthenticated Playwright browser
context for every check — logging in first (even briefly) and then
"testing as guest" is exactly the mistake called out in Ch.63's Field
Notes ("every functional test logged in as an authenticated user first").

Install: pip install playwright pytest pytest-playwright
Run: pytest test_guest_access_exposure.py --base-url https://yourorg.my.site.com
"""

import pytest
from playwright.sync_api import Page, expect


# Record IDs used here are illustrative — replace with real test-data IDs
# from a sandbox seeded specifically for this test, never production data.
KNOWN_CASE_ID_BELONGING_TO_AUTHENTICATED_USER = "500XX0000012345AAA"
KNOWN_INTERNAL_KNOWLEDGE_ARTICLE_ID = "kA0XX0000004321BBB"


@pytest.fixture
def guest_page(browser):
    """A fresh, genuinely unauthenticated browser context — no login step,
    ever, for any test in this file."""
    context = browser.new_context()  # no storage_state = no session/cookies
    page = context.new_page()
    yield page
    context.close()


class TestGuestUserAccessExposure:

    def test_guest_cannot_access_record_via_direct_url(self, guest_page: Page, base_url: str):
        """Ch.63 EXP-01: guest attempts direct record URL access outside shared objects."""
        guest_page.goto(f"{base_url}/s/case/{KNOWN_CASE_ID_BELONGING_TO_AUTHENTICATED_USER}")

        # Expect a "not found" / access-denied experience, never the case detail.
        expect(guest_page.get_by_text("Case Number")).not_to_be_visible()
        assert any(
            phrase in guest_page.content().lower()
            for phrase in ["not found", "doesn't exist", "no longer available", "insufficient privileges"]
        ), "Guest session should see a not-found/access-denied page, not case detail content"

    def test_internal_only_knowledge_article_not_in_guest_search(self, guest_page: Page, base_url: str):
        """Ch.63 EXP-08: internal-only Knowledge article must not appear in guest search."""
        guest_page.goto(f"{base_url}/s/search")
        guest_page.get_by_role("searchbox").fill("internal escalation procedure")
        guest_page.get_by_role("searchbox").press("Enter")
        guest_page.wait_for_load_state("networkidle")

        results_text = guest_page.locator("[data-search-results]").inner_text() if \
            guest_page.locator("[data-search-results]").count() > 0 else guest_page.content()

        assert KNOWN_INTERNAL_KNOWLEDGE_ARTICLE_ID not in results_text, (
            "An internal-only Knowledge article must never surface in unauthenticated "
            "guest search results (Ch.63 EXP-08)"
        )

    def test_guest_web_to_case_creates_case_but_cannot_view_others(self, guest_page: Page, base_url: str):
        """Ch.63 EXP-02: guest submits Web-to-Case, then cannot view any other case."""
        guest_page.goto(f"{base_url}/s/contactsupport")
        guest_page.get_by_label("Subject").fill("Test case from automated guest-access suite")
        guest_page.get_by_label("Description").fill("Automated test — safe to disregard/delete.")
        guest_page.get_by_role("button", name="Submit").click()
        guest_page.wait_for_load_state("networkidle")

        # Confirm submission succeeded (a case reference number is shown)...
        expect(guest_page.get_by_text("has been submitted")).to_be_visible()

        # ...then confirm this same guest session cannot browse to any case list.
        guest_page.goto(f"{base_url}/s/my-cases")
        assert "insufficient privileges" in guest_page.content().lower() or \
               guest_page.locator("[data-case-row]").count() == 0, (
            "A guest user must never be able to browse a case list, even immediately "
            "after submitting their own case via Web-to-Case (Ch.63 EXP-02)"
        )

    def test_guest_object_permission_exposure_scan(self, guest_page: Page, base_url: str):
        """
        Ch.63 'Guest sharing exposure scan' AI prompt, expressed as a smoke
        test: probe a list of objects commonly over-exposed via Guest User
        sharing rules and confirm none return data beyond the site's stated
        public functionality.
        """
        probe_endpoints = [
            "/services/data/v60.0/sobjects/Contact",
            "/services/data/v60.0/sobjects/Opportunity",
            "/services/data/v60.0/sobjects/Account",
        ]
        for endpoint in probe_endpoints:
            response = guest_page.request.get(f"{base_url}{endpoint}")
            assert response.status in (401, 403, 404), (
                f"Guest session received HTTP {response.status} from {endpoint} — "
                f"expected an access-denied response. This endpoint may be over-exposed "
                f"via Guest User sharing rules (Ch.63 'Guest sharing exposure scan')."
            )
