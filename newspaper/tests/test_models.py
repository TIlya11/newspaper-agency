from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from newspaper.models import Newspaper, Topic


class ModelsTest(TestCase):
    def test_topic_str(self) -> None:
        topic = Topic.objects.create(name="Technology")
        self.assertEqual(str(topic), "Technology")

    def test_topic_ordering_by_name(self) -> None:
        Topic.objects.create(name="Sports")
        Topic.objects.create(name="Business")
        names = list(Topic.objects.values_list("name", flat=True))
        self.assertEqual(names, ["Business", "Sports"])

    def test_redactor_str(self) -> None:
        redactor = get_user_model().objects.create_user(
            username="ivan",
            password="StrongPassword123!",
            first_name="Ivan",
            last_name="Petrenko",
            years_of_experience=5,
        )
        self.assertEqual(str(redactor), "ivan (Ivan Petrenko)")

    def test_redactor_get_absolute_url(self) -> None:
        redactor = get_user_model().objects.create_user(
            username="ivan",
            password="StrongPassword123!",
            years_of_experience=5,
        )
        self.assertEqual(
            redactor.get_absolute_url(),
            reverse("newspaper:redactor-detail", kwargs={"pk": redactor.pk}),
        )

    def test_redactor_username_is_unique(self) -> None:
        user_model = get_user_model()
        user_model.objects.create_user(
            username="unique_editor",
            password="StrongPassword123!",
            years_of_experience=3,
        )
        with self.assertRaises(IntegrityError), transaction.atomic():
            user_model.objects.create_user(
                username="unique_editor",
                password="StrongPassword123!",
                years_of_experience=4,
            )

    def test_newspaper_str(self) -> None:
        topic = Topic.objects.create(name="Technology")
        newspaper = Newspaper.objects.create(
            title="Django 5 Guide",
            content="Article body",
            published_date="2026-12-13",
            topic=topic,
        )
        self.assertEqual(str(newspaper), "Django 5 Guide")
        self.assertIsNotNone(newspaper.pk)
