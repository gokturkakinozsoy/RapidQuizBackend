from datetime import timedelta

from django.core.cache import cache
from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Category, Question, QuizSession, Scoreboard
from .views import (
    BASE_POINTS,
    QUESTIONS_PER_SESSION,
    TIME_LIMIT_SECONDS,
)

API = "/api/v1"


@override_settings(
    REST_FRAMEWORK={
        "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
        "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
        "DEFAULT_AUTHENTICATION_CLASSES": [],
        "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
        "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
        "DEFAULT_THROTTLE_CLASSES": [],
        "DEFAULT_THROTTLE_RATES": {"anon": "10000/min"},
    }
)
class QuizAPITestCase(APITestCase):
    def setUp(self):
        cache.clear()
        self.category = Category.objects.create(
            name="Yazılım",
            slug="yazilim",
            description="Yazılım soruları",
            color_hex="#3B82F6",
            icon="code",
        )
        self.questions = []
        for i in range(25):
            self.questions.append(
                Question.objects.create(
                    category=self.category,
                    text=f"Soru {i + 1}",
                    option_a="A seçeneği",
                    option_b="B seçeneği",
                    option_c="C seçeneği",
                    option_d="D seçeneği",
                    correct_option="C",
                )
            )

    def start_session(self, slug="yazilim"):
        response = self.client.post(
            f"{API}/sessions/start/",
            {"category_slug": slug},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        return response.data

    def make_session_completed(self, count_correct=1):
        """Creates a completed session directly with a given score."""
        session = QuizSession.objects.create(
            category=self.category,
            question_ids=[q.id for q in self.questions[:20]],
            current_index=20,
            correct_count=count_correct,
            wrong_count=20 - count_correct,
            timeout_count=0,
            total_score=count_correct * 150,
            is_completed=True,
            completed_at=timezone.now(),
        )
        return session

    # --- Health & Categories ---
    def test_health(self):
        response = self.client.get(f"{API}/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_category_list_returns_active_categories_with_counts(self):
        Category.objects.create(
            name="Pasif", slug="pasif", color_hex="#000000", is_active=False
        )
        response = self.client.get(f"{API}/categories/")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data), 1)
        entry = data[0]
        self.assertEqual(entry["slug"], "yazilim")
        self.assertEqual(entry["question_count"], 25)
        self.assertEqual(entry["color_hex"], "#3B82F6")
        self.assertIn("icon", entry)

    # --- Start Session ---
    def test_start_session_hides_correct_option_and_returns_20_questions(self):
        response = self.client.post(
            f"{API}/sessions/start/",
            {"category_slug": "yazilim"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data["category"], "Yazılım")
        self.assertEqual(data["total_questions"], QUESTIONS_PER_SESSION)
        self.assertEqual(data["time_limit_seconds"], TIME_LIMIT_SECONDS)
        self.assertEqual(data["current_index"], 1)
        question = data["question"]
        self.assertEqual(set(question.keys()), {"id", "text", "options"})
        self.assertEqual(set(question["options"].keys()), {"A", "B", "C", "D"})
        self.assertNotIn("correct_option", question)
        self.assertNotIn("correct_option", question["options"])

        session = QuizSession.objects.get(pk=data["session_id"])
        self.assertEqual(len(session.question_ids), QUESTIONS_PER_SESSION)
        self.assertEqual(len(set(session.question_ids)), QUESTIONS_PER_SESSION)
        self.assertIsNotNone(session.question_started_at)

    def test_start_session_unknown_or_inactive_category(self):
        response = self.client.post(
            f"{API}/sessions/start/",
            {"category_slug": "yok"},
            format="json",
        )
        self.assertEqual(response.status_code, 404)

        Category.objects.create(
            name="Pasif", slug="pasif", color_hex="#000000", is_active=False
        )
        response = self.client.post(
            f"{API}/sessions/start/",
            {"category_slug": "pasif"},
            format="json",
        )
        self.assertEqual(response.status_code, 404)

    def test_start_session_requires_slug(self):
        response = self.client.post(f"{API}/sessions/start/", {}, format="json")
        self.assertEqual(response.status_code, 400)

    # --- Answering ---
    def _session_and_current_question(self):
        started = self.start_session()
        session = QuizSession.objects.get(pk=started["session_id"])
        question_id = session.question_ids[session.current_index]
        return session, question_id

    def test_correct_answer_awards_base_plus_speed_bonus(self):
        session, question_id = self._session_and_current_question()
        session.question_started_at = timezone.now() - timedelta(milliseconds=2000)
        session.save(update_fields=["question_started_at"])

        response = self.client.post(
            f"{API}/sessions/{session.id}/answer/",
            {"question_id": question_id, "selected_option": "C"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["is_correct"])
        self.assertEqual(data["correct_option"], "C")
        self.assertFalse(data["timed_out"])
        # 3s kaldı -> 100 + 30 = 130
        self.assertGreaterEqual(data["earned_points"], 125)
        self.assertLessEqual(data["earned_points"], 135)
        self.assertEqual(data["total_score"], data["earned_points"])
        self.assertFalse(data["is_completed"])
        self.assertEqual(data["current_index"], 2)
        self.assertEqual(set(data["next_question"].keys()), {"id", "text", "options"})

        session.refresh_from_db()
        self.assertEqual(session.correct_count, 1)
        self.assertEqual(session.current_index, 1)

    def test_wrong_answer_scores_zero(self):
        session, question_id = self._session_and_current_question()
        response = self.client.post(
            f"{API}/sessions/{session.id}/answer/",
            {"question_id": question_id, "selected_option": "A"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data["is_correct"])
        self.assertEqual(data["correct_option"], "C")
        self.assertEqual(data["earned_points"], 0)
        self.assertEqual(data["total_score"], 0)
        session.refresh_from_db()
        self.assertEqual(session.wrong_count, 1)

    def test_timeout_with_null_option(self):
        session, question_id = self._session_and_current_question()
        response = self.client.post(
            f"{API}/sessions/{session.id}/answer/",
            {"question_id": question_id, "selected_option": None},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["timed_out"])
        self.assertFalse(data["is_correct"])
        self.assertEqual(data["correct_option"], "C")
        self.assertEqual(data["earned_points"], 0)
        session.refresh_from_db()
        self.assertEqual(session.timeout_count, 1)
        self.assertEqual(session.wrong_count, 0)

    def test_answer_after_tolerance_is_timed_out_even_if_correct(self):
        session, question_id = self._session_and_current_question()
        session.question_started_at = timezone.now() - timedelta(
            seconds=TIME_LIMIT_SECONDS + 1.5
        )
        session.save(update_fields=["question_started_at"])

        response = self.client.post(
            f"{API}/sessions/{session.id}/answer/",
            {"question_id": question_id, "selected_option": "C"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["timed_out"])
        self.assertFalse(data["is_correct"])
        self.assertEqual(data["earned_points"], 0)
        session.refresh_from_db()
        self.assertEqual(session.timeout_count, 1)
        self.assertEqual(session.correct_count, 0)

    def test_answer_within_tolerance_gets_base_points_no_bonus(self):
        session, question_id = self._session_and_current_question()
        session.question_started_at = timezone.now() - timedelta(seconds=5.3)
        session.save(update_fields=["question_started_at"])

        response = self.client.post(
            f"{API}/sessions/{session.id}/answer/",
            {"question_id": question_id, "selected_option": "C"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data["timed_out"])
        self.assertTrue(data["is_correct"])
        self.assertEqual(data["earned_points"], BASE_POINTS)

    def test_answer_rejects_wrong_question_id_and_invalid_option(self):
        session, question_id = self._session_and_current_question()
        other_id = next(
            qid for qid in session.question_ids if qid != question_id
        )
        response = self.client.post(
            f"{API}/sessions/{session.id}/answer/",
            {"question_id": other_id, "selected_option": "C"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

        response = self.client.post(
            f"{API}/sessions/{session.id}/answer/",
            {"question_id": question_id, "selected_option": "E"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_answer_unknown_session_returns_404(self):
        response = self.client.post(
            f"{API}/sessions/00000000-0000-0000-0000-000000000000/answer/",
            {"question_id": 1, "selected_option": "A"},
            format="json",
        )
        self.assertEqual(response.status_code, 404)

    def test_completing_last_question_returns_summary(self):
        single_category = Category.objects.create(
            name="Tek Soru", slug="tek-soru", color_hex="#111111"
        )
        question = Question.objects.create(
            category=single_category,
            text="Tek soru?",
            option_a="a",
            option_b="b",
            option_c="c",
            option_d="d",
            correct_option="A",
        )
        started = self.client.post(
            f"{API}/sessions/start/",
            {"category_slug": "tek-soru"},
            format="json",
        ).json()
        session = QuizSession.objects.get(pk=started["session_id"])

        response = self.client.post(
            f"{API}/sessions/{session.id}/answer/",
            {"question_id": question.id, "selected_option": "A"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["is_completed"])
        self.assertTrue(data["is_correct"])
        summary = data["summary"]
        self.assertEqual(summary["correct_count"], 1)
        self.assertEqual(summary["wrong_count"], 0)
        self.assertEqual(summary["timeout_count"], 0)
        self.assertEqual(summary["total_score"], data["total_score"])
        session.refresh_from_db()
        self.assertTrue(session.is_completed)
        self.assertIsNotNone(session.completed_at)
        self.assertIsNone(session.question_started_at)

        # Answering a completed session is rejected.
        again = self.client.post(
            f"{API}/sessions/{session.id}/answer/",
            {"question_id": question.id, "selected_option": "A"},
            format="json",
        )
        self.assertEqual(again.status_code, 400)

    # --- Submit score ---
    def test_submit_score_requires_completed_session(self):
        started = self.start_session()
        response = self.client.post(
            f"{API}/sessions/{started['session_id']}/submit-score/",
            {"player_name": "Akın"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_submit_score_validates_player_name(self):
        session = self.make_session_completed()
        for bad_name in ["", "A", "x" * 31, "   "]:
            response = self.client.post(
                f"{API}/sessions/{session.id}/submit-score/",
                {"player_name": bad_name},
                format="json",
            )
            self.assertEqual(
                response.status_code, 400, msg=f"Name should fail: {bad_name!r}"
            )

    def test_submit_score_returns_rank_and_is_unique_per_session(self):
        existing = self.make_session_completed(count_correct=19)
        Scoreboard.objects.create(
            session=existing,
            category=self.category,
            player_name="Elif",
            score=2850,
            correct_count=19,
        )
        session = self.make_session_completed(count_correct=16)

        response = self.client.post(
            f"{API}/sessions/{session.id}/submit-score/",
            {"player_name": "  Akın  "},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual(data["player_name"], "Akın")
        self.assertEqual(data["score"], 2400)
        self.assertEqual(data["rank"], 2)

        duplicate = self.client.post(
            f"{API}/sessions/{session.id}/submit-score/",
            {"player_name": "Akın"},
            format="json",
        )
        self.assertEqual(duplicate.status_code, 409)
        self.assertEqual(Scoreboard.objects.filter(session=session).count(), 1)

    def test_submit_score_rank_is_scoped_to_category(self):
        other_category = Category.objects.create(
            name="Fizik", slug="fizik", color_hex="#F97316"
        )
        other_session = QuizSession.objects.create(
            category=other_category,
            question_ids=[],
            current_index=0,
            is_completed=True,
            completed_at=timezone.now(),
        )
        Scoreboard.objects.create(
            session=other_session,
            category=other_category,
            player_name="Başka",
            score=9999,
            correct_count=20,
        )
        session = self.make_session_completed(count_correct=10)
        response = self.client.post(
            f"{API}/sessions/{session.id}/submit-score/",
            {"player_name": "Akın"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["rank"], 1)

    # --- Scoreboard ---
    def test_scoreboard_top10_filtering_and_ordering(self):
        now = timezone.now()
        created_sessions = []
        for i in range(12):
            session = QuizSession.objects.create(
                category=self.category,
                question_ids=[],
                is_completed=True,
                completed_at=now,
            )
            created_sessions.append(session)
            Scoreboard.objects.create(
                session=session,
                category=self.category,
                player_name=f"Oyuncu {i}",
                score=1000 + i * 10,
                correct_count=10,
            )

        response = self.client.get(f"{API}/scoreboard/?category=yazilim")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data), 10)
        self.assertEqual(data[0]["player_name"], "Oyuncu 11")
        self.assertEqual(data[0]["rank"], 1)
        self.assertEqual(data[9]["rank"], 10)
        self.assertEqual(
            set(data[0].keys()),
            {
                "rank",
                "player_name",
                "category",
                "score",
                "correct_count",
                "created_at",
            },
        )
        self.assertEqual(data[0]["category"], "Yazılım")

        empty = self.client.get(f"{API}/scoreboard/?category=fizik")
        self.assertEqual(empty.status_code, 200)
        self.assertEqual(empty.json(), [])

        overall = self.client.get(f"{API}/scoreboard/")
        self.assertEqual(overall.status_code, 200)
        self.assertEqual(len(overall.json()), 10)

    # --- Seed & Docs ---
    def test_seed_questions_command_is_idempotent(self):
        QuizSession.objects.all().delete()
        Question.objects.all().delete()
        Category.objects.all().delete()
        call_command("seed_questions")
        self.assertEqual(Category.objects.count(), 5)
        self.assertEqual(Question.objects.count(), 100)
        for category in Category.objects.all():
            self.assertEqual(category.questions.count(), 20)

        call_command("seed_questions")
        self.assertEqual(Category.objects.count(), 5)
        self.assertEqual(Question.objects.count(), 100)

    def test_openapi_schema_and_docs(self):
        schema = self.client.get("/api/schema/")
        self.assertEqual(schema.status_code, 200)
        docs = self.client.get("/api/docs/")
        self.assertEqual(docs.status_code, 200)

    def test_root_returns_api_index(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["health"], "/api/v1/health/")
        self.assertEqual(data["docs"], "/api/docs/")

    def test_favicon_no_content(self):
        response = self.client.get("/favicon.ico")
        self.assertEqual(response.status_code, 204)
