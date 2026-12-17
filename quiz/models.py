import uuid

from django.db import models


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    description = models.TextField(blank=True, default="")
    color_hex = models.CharField(max_length=7, default="#3B82F6")
    icon = models.CharField(max_length=50, blank=True, default="")
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["id"]

    def __str__(self) -> str:
        return self.name


class Question(models.Model):
    class CorrectOption(models.TextChoices):
        A = "A", "A"
        B = "B", "B"
        C = "C", "C"
        D = "D", "D"

    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name="questions"
    )
    text = models.TextField()
    option_a = models.CharField(max_length=255)
    option_b = models.CharField(max_length=255)
    option_c = models.CharField(max_length=255)
    option_d = models.CharField(max_length=255)
    correct_option = models.CharField(
        max_length=1, choices=CorrectOption.choices
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self) -> str:
        return self.text[:60]

    @property
    def options(self) -> dict[str, str]:
        return {
            "A": self.option_a,
            "B": self.option_b,
            "C": self.option_c,
            "D": self.option_d,
        }


class QuizSession(models.Model):
    id = models.UUIDField(
        primary_key=True, default=uuid.uuid4, editable=False
    )
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name="sessions"
    )
    question_ids = models.JSONField(default=list)
    # Zero-based index of the question currently awaiting an answer.
    current_index = models.IntegerField(default=0)
    correct_count = models.IntegerField(default=0)
    wrong_count = models.IntegerField(default=0)
    timeout_count = models.IntegerField(default=0)
    total_score = models.IntegerField(default=0)
    question_started_at = models.DateTimeField(null=True, blank=True)
    is_completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.id} ({self.category.slug})"

    @property
    def total_questions(self) -> int:
        return len(self.question_ids)

    @property
    def is_last_question(self) -> bool:
        return self.current_index >= len(self.question_ids) - 1


class Scoreboard(models.Model):
    session = models.OneToOneField(
        QuizSession, on_delete=models.CASCADE, related_name="scoreboard_entry"
    )
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name="scores"
    )
    player_name = models.CharField(max_length=40)
    score = models.IntegerField()
    correct_count = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-score", "created_at", "id"]
        indexes = [
            models.Index(
                fields=["category", "-score", "created_at"],
                name="scoreboard_cat_rank_idx",
            ),
            models.Index(
                fields=["-score", "created_at"], name="scoreboard_score_idx"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.player_name} - {self.score}"
