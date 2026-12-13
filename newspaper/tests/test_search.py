from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from newspaper.models import Newspaper, Topic


class SearchTestCase(TestCase):
    def setUp(self) -> None:
        user_model = get_user_model()
        self.redactor_ivan = user_model.objects.create_user(
            username="ivan_redactor",
            password="StrongPassword123!",
            years_of_experience=5,
        )
        self.redactor_petro = user_model.objects.create_user(
            username="petro_editor",
            password="StrongPassword123!",
            years_of_experience=2,
        )
        self.client.force_login(self.redactor_ivan)

        self.tech = Topic.objects.create(name="Technology")
        self.sports = Topic.objects.create(name="Sports")

        self.article_one = Newspaper.objects.create(
            title="Python Released",
            content="New release details",
            published_date="2026-12-01",
            topic=self.tech,
        )
        self.article_two = Newspaper.objects.create(
            title="Champions Final",
            content="Match summary",
            published_date="2026-12-02",
            topic=self.sports,
        )


class RedactorSearchTest(SearchTestCase):
    url = reverse("newspaper:redactor-list")

    def test_no_query_returns_all(self) -> None:
        response = self.client.get(self.url)
        self.assertEqual(len(response.context["redactor_list"]), 2)

    def test_empty_query_returns_all(self) -> None:
        response = self.client.get(self.url, {"username": ""})
        self.assertEqual(len(response.context["redactor_list"]), 2)

    def test_partial_match(self) -> None:
        response = self.client.get(self.url, {"username": "ivan"})
        self.assertEqual(
            list(response.context["redactor_list"]), [self.redactor_ivan]
        )

    def test_case_insensitive(self) -> None:
        response = self.client.get(self.url, {"username": "PETRO"})
        self.assertEqual(
            list(response.context["redactor_list"]), [self.redactor_petro]
        )

    def test_matches_several(self) -> None:
        response = self.client.get(self.url, {"username": "r"})
        self.assertEqual(len(response.context["redactor_list"]), 2)

    def test_no_results(self) -> None:
        response = self.client.get(self.url, {"username": "nobody"})
        self.assertEqual(len(response.context["redactor_list"]), 0)
        self.assertContains(response, "No redactors found.")

    def test_searches_only_by_username(self) -> None:
        response = self.client.get(self.url, {"username": "5"})
        self.assertEqual(len(response.context["redactor_list"]), 0)

    def test_form_keeps_query(self) -> None:
        response = self.client.get(self.url, {"username": "ivan"})
        self.assertEqual(
            response.context["search_form"].initial["username"], "ivan"
        )
        self.assertContains(response, 'value="ivan"')


class NewspaperSearchTest(SearchTestCase):
    url = reverse("newspaper:newspaper-list")

    def test_no_query_returns_all(self) -> None:
        response = self.client.get(self.url)
        self.assertEqual(len(response.context["newspaper_list"]), 2)

    def test_partial_match(self) -> None:
        response = self.client.get(self.url, {"title": "Python"})
        self.assertEqual(
            list(response.context["newspaper_list"]), [self.article_one]
        )

    def test_case_insensitive(self) -> None:
        response = self.client.get(self.url, {"title": "cHaMpIoNs"})
        self.assertEqual(
            list(response.context["newspaper_list"]), [self.article_two]
        )

    def test_no_results(self) -> None:
        response = self.client.get(self.url, {"title": "Space"})
        self.assertEqual(len(response.context["newspaper_list"]), 0)
        self.assertContains(response, "No newspapers found.")

    def test_searches_only_by_title(self) -> None:
        response = self.client.get(self.url, {"title": "Technology"})
        self.assertEqual(len(response.context["newspaper_list"]), 0)

    def test_form_keeps_query(self) -> None:
        response = self.client.get(self.url, {"title": "Python"})
        self.assertContains(response, 'value="Python"')


class TopicSearchTest(SearchTestCase):
    url = reverse("newspaper:topic-list")

    def test_no_query_returns_all(self) -> None:
        response = self.client.get(self.url)
        self.assertEqual(len(response.context["topic_list"]), 2)

    def test_partial_match(self) -> None:
        response = self.client.get(self.url, {"name": "Tech"})
        self.assertEqual(list(response.context["topic_list"]), [self.tech])

    def test_case_insensitive(self) -> None:
        response = self.client.get(self.url, {"name": "SPORTS"})
        self.assertEqual(list(response.context["topic_list"]), [self.sports])

    def test_no_results(self) -> None:
        response = self.client.get(self.url, {"name": "Science"})
        self.assertEqual(len(response.context["topic_list"]), 0)
        self.assertContains(response, "No topics found.")

    def test_form_keeps_query(self) -> None:
        response = self.client.get(self.url, {"name": "Tech"})
        self.assertContains(response, 'value="Tech"')


class SearchPaginationTest(SearchTestCase):
    def test_pagination_keeps_search_query(self) -> None:
        for i in range(7):
            Newspaper.objects.create(
                title=f"Digest {i}",
                content="Body",
                published_date="2026-12-03",
                topic=self.tech,
            )
        url = reverse("newspaper:newspaper-list")

        response = self.client.get(url, {"title": "Digest"})
        self.assertEqual(len(response.context["newspaper_list"]), 5)
        self.assertContains(response, "?title=Digest&amp;page=2")

        response = self.client.get(url, {"title": "Digest", "page": 2})
        self.assertEqual(len(response.context["newspaper_list"]), 2)
        self.assertContains(response, "?title=Digest&amp;page=1")

    def test_special_characters_are_escaped_in_pagination(self) -> None:
        for i in range(6):
            Newspaper.objects.create(
                title=f"Q&A {i}",
                content="Body",
                published_date="2026-12-03",
                topic=self.tech,
            )
        response = self.client.get(
            reverse("newspaper:newspaper-list"), {"title": "Q&A"}
        )
        self.assertContains(response, "?title=Q%26A&amp;page=2")
