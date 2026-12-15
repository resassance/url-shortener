from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Link


class ShortLinkTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = get_user_model().objects.create_user(username="owner")
        cls.link = Link.objects.create(
            original_url="https://example.org/story?chapter=2", user=cls.owner
        )

    def test_redirect_counts_each_visit_without_fetching_destination(self):
        url = reverse("redirect_url", args=[self.link.short_code])
        for expected in (1, 2):
            response = self.client.get(url)
            self.assertRedirects(
                response, self.link.original_url, fetch_redirect_response=False
            )
            self.link.refresh_from_db()
            self.assertEqual(self.link.clicks_count, expected)

    def test_unknown_code(self):
        self.assertEqual(self.client.get("/not-a-code/").status_code, 404)

    def test_anonymous_user_cannot_create_links(self):
        response = self.client.post(
            reverse("index"), {"original_url": "https://example.org/anonymous"}
        )
        self.assertRedirects(response, reverse("login"))
        self.assertEqual(Link.objects.count(), 1)

    def test_account_only_lists_own_links(self):
        other = get_user_model().objects.create_user(username="reader")
        self.client.force_login(other)
        target = "https://example.org/other"
        response = self.client.post(reverse("index"), {"original_url": target})
        self.assertRedirects(response, reverse("index"))
        link = Link.objects.get(user=other, original_url=target)
        self.assertRegex(link.short_code, r"^[A-Za-z0-9]{6}$")
        page = self.client.get(reverse("index"))
        self.assertEqual(list(page.context["links"]), [link])
        self.assertNotContains(page, self.link.original_url)
