from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from newspaper.models import Newspaper, Topic


class BaseNewspaperTestCase(TestCase):
    def setUp(self) -> None:
        self.redactor = get_user_model().objects.create_user(
            username="ivan_redactor",
            password="StrongPassword123!",
            first_name="Ivan",
            last_name="Petrenko",
            years_of_experience=5,
        )
        self.topic = Topic.objects.create(name="Technology")
        self.newspaper = Newspaper.objects.create(
            title="Django 5 Guide",
            content="Article body",
            published_date="2026-12-13",
            topic=self.topic,
        )


class PublicAccessTest(BaseNewspaperTestCase):
    def test_guest_redirected_to_login(self) -> None:
        for url in [
            reverse("newspaper:index"),
            reverse("newspaper:newspaper-list"),
            reverse("newspaper:redactor-list"),
            reverse("newspaper:topic-list"),
            reverse(
                "newspaper:newspaper-detail",
                kwargs={"pk": self.newspaper.pk},
            ),
            reverse(
                "newspaper:redactor-detail",
                kwargs={"pk": self.redactor.pk},
            ),
        ]:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse("login"), response["Location"])


class PrivateViewsTest(BaseNewspaperTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.client.force_login(self.redactor)

    def test_main_pages_open(self) -> None:
        for url_name in [
            "newspaper:index",
            "newspaper:topic-list",
            "newspaper:newspaper-list",
            "newspaper:redactor-list",
            "newspaper:newspaper-create",
            "newspaper:redactor-create",
            "newspaper:topic-create",
        ]:
            with self.subTest(url_name=url_name):
                response = self.client.get(reverse(url_name))
                self.assertEqual(response.status_code, 200)

    def test_index_counters_and_visits(self) -> None:
        response = self.client.get(reverse("newspaper:index"))
        self.assertEqual(response.context["num_redactors"], 1)
        self.assertEqual(response.context["num_newspapers"], 1)
        self.assertEqual(response.context["num_topics"], 1)
        self.assertEqual(response.context["num_visits"], 1)

        response = self.client.get(reverse("newspaper:index"))
        self.assertEqual(response.context["num_visits"], 2)

    def test_detail_pages(self) -> None:
        response = self.client.get(
            reverse(
                "newspaper:newspaper-detail",
                kwargs={"pk": self.newspaper.pk},
            )
        )
        self.assertContains(response, "Django 5 Guide")
        response = self.client.get(
            reverse(
                "newspaper:redactor-detail",
                kwargs={"pk": self.redactor.pk},
            )
        )
        self.assertContains(response, "5")

    def test_pagination_is_5_per_page(self) -> None:
        for i in range(7):
            Newspaper.objects.create(
                title=f"Article {i}",
                content="Content",
                published_date="2026-12-13",
                topic=self.topic,
            )
        response = self.client.get(reverse("newspaper:newspaper-list"))
        self.assertTrue(response.context["is_paginated"])
        self.assertEqual(len(response.context["newspaper_list"]), 5)
        response = self.client.get(
            reverse("newspaper:newspaper-list"), {"page": 2}
        )
        self.assertEqual(len(response.context["newspaper_list"]), 3)

    def test_create_topic(self) -> None:
        response = self.client.post(
            reverse("newspaper:topic-create"),
            {"name": "Science"},
        )
        self.assertRedirects(response, reverse("newspaper:topic-list"))
        self.assertTrue(Topic.objects.filter(name="Science").exists())

    def test_create_newspaper(self) -> None:
        response = self.client.post(
            reverse("newspaper:newspaper-create"),
            {
                "title": "New Release",
                "content": "Some text",
                "published_date": "2026-12-14",
                "topic": self.topic.pk,
                "publishers": [self.redactor.pk],
            },
        )
        self.assertRedirects(response, reverse("newspaper:newspaper-list"))
        newspaper = Newspaper.objects.get(title="New Release")
        self.assertIn(self.redactor, newspaper.publishers.all())

    def test_create_redactor(self) -> None:
        response = self.client.post(
            reverse("newspaper:redactor-create"),
            {
                "username": "new_redactor",
                "first_name": "Oleh",
                "last_name": "Koval",
                "years_of_experience": 4,
                "password1": "StrongPassword123!",
                "password2": "StrongPassword123!",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(
            get_user_model().objects.filter(username="new_redactor").exists()
        )

    def test_update_redactor_years_of_experience(self) -> None:
        response = self.client.post(
            reverse(
                "newspaper:redactor-update",
                kwargs={"pk": self.redactor.pk},
            ),
            {"years_of_experience": 10},
        )
        self.assertRedirects(response, reverse("newspaper:redactor-list"))
        self.redactor.refresh_from_db()
        self.assertEqual(self.redactor.years_of_experience, 10)

    def test_delete_redactor_redirects_to_list(self) -> None:
        staff_user = get_user_model().objects.create_user(
            username="staff_editor",
            password="StrongPassword123!",
            is_staff=True,
            years_of_experience=3,
        )
        other = get_user_model().objects.create_user(
            username="other_redactor",
            password="StrongPassword123!",
            years_of_experience=2,
        )
        self.client.force_login(staff_user)
        response = self.client.post(
            reverse("newspaper:redactor-delete", kwargs={"pk": other.pk})
        )
        self.assertRedirects(response, reverse("newspaper:redactor-list"))
        self.assertFalse(
            get_user_model().objects.filter(pk=other.pk).exists()
        )

    def test_delete_newspaper(self) -> None:
        response = self.client.post(
            reverse(
                "newspaper:newspaper-delete",
                kwargs={"pk": self.newspaper.pk},
            )
        )
        self.assertRedirects(response, reverse("newspaper:newspaper-list"))
        self.assertFalse(
            Newspaper.objects.filter(pk=self.newspaper.pk).exists()
        )

    def test_toggle_assign_to_newspaper(self) -> None:
        url = reverse(
            "newspaper:toggle-newspaper-assign",
            kwargs={"pk": self.newspaper.pk},
        )

        self.client.post(url)
        self.assertIn(self.redactor, self.newspaper.publishers.all())

        self.client.post(url)
        self.assertNotIn(self.redactor, self.newspaper.publishers.all())

    def test_toggle_assign_to_missing_newspaper_returns_404(self) -> None:
        response = self.client.post(
            reverse(
                "newspaper:toggle-newspaper-assign",
                kwargs={"pk": 9999},
            )
        )
        self.assertEqual(response.status_code, 404)

    def test_search_redactors_by_username(self) -> None:
        other_redactor = get_user_model().objects.create_user(
            username="petro_editor",
            password="StrongPassword123!",
            years_of_experience=2,
        )
        response = self.client.get(
            reverse("newspaper:redactor-list"), {"username": "ivan"}
        )
        self.assertEqual(response.status_code, 200)
        redactors = list(response.context["redactor_list"])
        self.assertIn(self.redactor, redactors)
        self.assertNotIn(other_redactor, redactors)

    def test_search_newspapers_by_title(self) -> None:
        other_topic = Topic.objects.create(name="Sports")
        other_newspaper = Newspaper.objects.create(
            title="Football News",
            content="Match details",
            published_date="2026-12-13",
            topic=other_topic,
        )
        response = self.client.get(
            reverse("newspaper:newspaper-list"), {"title": "Django"}
        )
        self.assertEqual(response.status_code, 200)
        newspapers = list(response.context["newspaper_list"])
        self.assertIn(self.newspaper, newspapers)
        self.assertNotIn(other_newspaper, newspapers)

    def test_search_topics_by_name(self) -> None:
        other_topic = Topic.objects.create(name="Sports")
        response = self.client.get(
            reverse("newspaper:topic-list"), {"name": "Tech"}
        )
        self.assertEqual(response.status_code, 200)
        topics = list(response.context["topic_list"])
        self.assertIn(self.topic, topics)
        self.assertNotIn(other_topic, topics)
