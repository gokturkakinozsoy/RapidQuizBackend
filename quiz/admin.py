from django.contrib import admin

from .models import Category, Question, QuizSession, Scoreboard


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "color_hex", "icon", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("short_text", "category", "correct_option", "created_at")
    list_filter = ("category", "correct_option")
    search_fields = ("text",)
    list_select_related = ("category",)

    @admin.display(description="Soru")
    def short_text(self, obj: Question) -> str:
        return obj.text[:70]


@admin.register(QuizSession)
class QuizSessionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "category",
        "current_index",
        "total_score",
        "is_completed",
        "created_at",
    )
    list_filter = ("category", "is_completed")
    readonly_fields = (
        "id",
        "category",
        "question_ids",
        "current_index",
        "correct_count",
        "wrong_count",
        "timeout_count",
        "total_score",
        "question_started_at",
        "is_completed",
        "created_at",
        "completed_at",
    )

    def has_add_permission(self, request):
        return False


@admin.register(Scoreboard)
class ScoreboardAdmin(admin.ModelAdmin):
    list_display = (
        "player_name",
        "category",
        "score",
        "correct_count",
        "created_at",
    )
    list_filter = ("category",)
    search_fields = ("player_name",)
    list_select_related = ("category",)
