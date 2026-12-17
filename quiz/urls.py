from django.urls import path

from .views import (
    CategoryListView,
    HealthView,
    ScoreboardView,
    StartSessionView,
    SubmitAnswerView,
    SubmitScoreView,
)

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("categories/", CategoryListView.as_view(), name="category-list"),
    path("sessions/start/", StartSessionView.as_view(), name="session-start"),
    path(
        "sessions/<uuid:session_id>/answer/",
        SubmitAnswerView.as_view(),
        name="session-answer",
    ),
    path(
        "sessions/<uuid:session_id>/submit-score/",
        SubmitScoreView.as_view(),
        name="session-submit-score",
    ),
    path("scoreboard/", ScoreboardView.as_view(), name="scoreboard"),
]
