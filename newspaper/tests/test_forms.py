from django.contrib.auth import get_user_model
from django.test import TestCase

from newspaper.forms import (
    NewspaperSearchForm,
    RedactorCreationForm,
    RedactorSearchForm,
    RedactorYearsOfExperienceUpdateForm,
    TopicSearchForm,
    validate_years_of_experience,
)


class YearsOfExperienceValidationTest(TestCase):
    def test_valid_years_of_experience(self) -> None:
        self.assertEqual(validate_years_of_experience(5), 5)

    def test_invalid_years_of_experience(self) -> None:
        for value in [-1, -10]:
            with self.subTest(value=value):
                form = RedactorYearsOfExperienceUpdateForm(
                    data={"years_of_experience": value}
                )
                self.assertFalse(form.is_valid())
                self.assertIn("years_of_experience", form.errors)


class RedactorFormsTest(TestCase):
    def setUp(self) -> None:
        self.redactor = get_user_model().objects.create_user(
            username="ivan_redactor",
            password="StrongPassword123!",
            years_of_experience=5,
        )

    def test_years_of_experience_update_form_valid(self) -> None:
        form = RedactorYearsOfExperienceUpdateForm(
            data={"years_of_experience": 8}, instance=self.redactor
        )
        self.assertTrue(form.is_valid())

    def test_creation_form_valid(self) -> None:
        form = RedactorCreationForm(
            data={
                "username": "new_redactor",
                "first_name": "Oleh",
                "last_name": "Koval",
                "years_of_experience": 3,
                "password1": "StrongPassword123!",
                "password2": "StrongPassword123!",
            }
        )
        self.assertTrue(form.is_valid(), form.errors)

    def test_creation_form_invalid_years_of_experience(self) -> None:
        form = RedactorCreationForm(
            data={
                "username": "new_redactor",
                "years_of_experience": -2,
                "password1": "StrongPassword123!",
                "password2": "StrongPassword123!",
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn("years_of_experience", form.errors)


class SearchFormsTest(TestCase):
    def test_search_fields_are_optional(self) -> None:
        for form_class in (
            RedactorSearchForm,
            NewspaperSearchForm,
            TopicSearchForm,
        ):
            with self.subTest(form=form_class.__name__):
                self.assertTrue(form_class(data={}).is_valid())

    def test_search_form_fields(self) -> None:
        self.assertIn("username", RedactorSearchForm().fields)
        self.assertIn("title", NewspaperSearchForm().fields)
        self.assertIn("name", TopicSearchForm().fields)
