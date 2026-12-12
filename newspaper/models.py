from django.db import models
from django.contrib.auth.models import AbstractUser
from django.urls import reverse



class Topic(models.Model):
    name = models.CharField(max_length=255, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Redactor(AbstractUser):
    years_of_experience = models.IntegerField(default=0)

    class Meta:
        ordering = ["username"]

    def __str__(self):
        full_name = f"{self.first_name} {self.last_name}".strip()
        return f"{self.username} ({full_name})" if full_name else self.username


class Newspaper(models.Model):
    title = models.CharField(max_length=255)
    content = models.TextField()
    published_date = models.DateField()
    topic = models.ForeignKey(
        Topic,
        on_delete=models.CASCADE,
        related_name="newspapers",
    )
    publishers = models.ManyToManyField(
        Redactor,
        related_name="newspapers",
    )

    class Meta:
        ordering = ["-published_date", "title"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("newspaper:newspaper-detail", kwargs={"pk": self.pk})
