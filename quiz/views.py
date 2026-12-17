import random
from uuid import UUID

from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Category, Question, QuizSession, Scoreboard
from .serializers import (
    AnswerSerializer,
    CategorySerializer,
    QuestionPublicSerializer,
    ScoreboardEntrySerializer,
    StartSessionSerializer,
    SubmitScoreSerializer,
)

TIME_LIMIT_SECONDS = 5
NETWORK_TOLERANCE_SECONDS = 0.8
BASE_POINTS = 100
SPEED_BONUS_MAX = 50
QUESTIONS_PER_SESSION = 20
SCOREBOARD_LIMIT = 10


def _public_question_payload(question: Question) -> dict:
    return QuestionPublicSerializer(question).data


class HealthView(APIView):
    authentication_classes = []
    throttle_classes = []

    @extend_schema(responses={200: dict})
    def get(self, request):
        return Response({"status": "ok"})


class CategoryListView(APIView):
    @extend_schema(responses={200: CategorySerializer(many=True)})
    def get(self, request):
        categories = (
            Category.objects.filter(is_active=True)
            .annotate(question_count=Count("questions"))
            .order_by("id")
        )
        return Response(CategorySerializer(categories, many=True).data)


class StartSessionView(APIView):
    @extend_schema(
        request=StartSessionSerializer,
        responses={201: dict},
    )
    def post(self, request):
        serializer = StartSessionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        category = Category.objects.filter(
            slug=serializer.validated_data["category_slug"], is_active=True
        ).first()
        if category is None:
            return Response(
                {"detail": "Kategori bulunamadı."},
                status=status.HTTP_404_NOT_FOUND,
            )

        all_ids = list(
            category.questions.order_by("id").values_list("id", flat=True)
        )
        if not all_ids:
            return Response(
                {"detail": "Bu kategoride henüz soru bulunmuyor."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        question_ids = random.sample(
            all_ids, min(QUESTIONS_PER_SESSION, len(all_ids))
        )
        now = timezone.now()
        session = QuizSession.objects.create(
            category=category,
            question_ids=question_ids,
            question_started_at=now,
        )
        first_question = Question.objects.get(pk=question_ids[0])

        return Response(
            {
                "session_id": str(session.id),
                "category": category.name,
                "total_questions": len(question_ids),
                "time_limit_seconds": TIME_LIMIT_SECONDS,
                "current_index": 1,
                "question": _public_question_payload(first_question),
            },
            status=status.HTTP_201_CREATED,
        )


class SubmitAnswerView(APIView):
    @extend_schema(
        request=AnswerSerializer,
        responses={200: dict},
    )
    def post(self, request, session_id: UUID):
        session = get_object_or_404(QuizSession, pk=session_id)
        if session.is_completed:
            return Response(
                {"detail": "Bu oturum zaten tamamlandı."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = AnswerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        question_id = serializer.validated_data["question_id"]
        selected_option = serializer.validated_data["selected_option"]

        if session.current_index >= len(session.question_ids):
            return Response(
                {"detail": "Bu oturumda cevaplanacak soru kalmadı."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        expected_question_id = session.question_ids[session.current_index]
        if question_id != expected_question_id:
            return Response(
                {
                    "detail": "Soru kimliği beklenen soruyla eşleşmiyor.",
                    "expected_question_id": expected_question_id,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        question = get_object_or_404(
            Question.objects.select_related("category"), pk=expected_question_id
        )
        now = timezone.now()

        if session.question_started_at is None:
            elapsed = TIME_LIMIT_SECONDS + NETWORK_TOLERANCE_SECONDS + 1
        else:
            elapsed = (now - session.question_started_at).total_seconds()

        correct_option = question.correct_option
        timed_out = False
        is_correct = False
        earned_points = 0

        if selected_option is None:
            timed_out = True
            session.timeout_count += 1
        elif elapsed > TIME_LIMIT_SECONDS + NETWORK_TOLERANCE_SECONDS:
            timed_out = True
            session.timeout_count += 1
        elif selected_option == correct_option:
            is_correct = True
            remaining_ms = max(
                0.0, TIME_LIMIT_SECONDS * 1000 - elapsed * 1000
            )
            speed_bonus = int(
                (remaining_ms / (TIME_LIMIT_SECONDS * 1000)) * SPEED_BONUS_MAX
            )
            speed_bonus = min(speed_bonus, SPEED_BONUS_MAX)
            earned_points = BASE_POINTS + speed_bonus
            session.correct_count += 1
            session.total_score += earned_points
        else:
            session.wrong_count += 1

        session.current_index += 1

        if session.current_index >= len(session.question_ids):
            session.is_completed = True
            session.completed_at = now
            session.question_started_at = None
            session.save()
            return Response(
                {
                    "is_correct": is_correct,
                    "correct_option": correct_option,
                    "timed_out": timed_out,
                    "earned_points": earned_points,
                    "total_score": session.total_score,
                    "is_completed": True,
                    "summary": {
                        "total_score": session.total_score,
                        "correct_count": session.correct_count,
                        "wrong_count": session.wrong_count,
                        "timeout_count": session.timeout_count,
                    },
                }
            )

        session.question_started_at = now
        session.save()
        next_question = Question.objects.get(
            pk=session.question_ids[session.current_index]
        )
        return Response(
            {
                "is_correct": is_correct,
                "correct_option": correct_option,
                "timed_out": timed_out,
                "earned_points": earned_points,
                "total_score": session.total_score,
                "is_completed": False,
                "current_index": session.current_index + 1,
                "next_question": _public_question_payload(next_question),
            }
        )


class SubmitScoreView(APIView):
    @extend_schema(
        request=SubmitScoreSerializer,
        responses={201: dict},
    )
    def post(self, request, session_id: UUID):
        session = get_object_or_404(
            QuizSession.objects.select_related("category"), pk=session_id
        )
        if not session.is_completed:
            return Response(
                {"detail": "Skor yalnızca tamamlanan oturumlar için kaydedilebilir."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = SubmitScoreSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        player_name = serializer.validated_data["player_name"]

        try:
            with transaction.atomic():
                entry = Scoreboard.objects.create(
                    session=session,
                    category=session.category,
                    player_name=player_name,
                    score=session.total_score,
                    correct_count=session.correct_count,
                )
        except IntegrityError:
            return Response(
                {"detail": "Bu oturumun skoru zaten kaydedildi."},
                status=status.HTTP_409_CONFLICT,
            )

        better_scores = Scoreboard.objects.filter(
            category=session.category
        ).filter(
            Q(score__gt=entry.score)
            | Q(score=entry.score, created_at__lt=entry.created_at)
            | Q(
                score=entry.score,
                created_at=entry.created_at,
                id__lt=entry.id,
            )
        )
        rank = better_scores.count() + 1

        return Response(
            {
                "rank": rank,
                "score": entry.score,
                "player_name": entry.player_name,
            },
            status=status.HTTP_201_CREATED,
        )


class ScoreboardView(APIView):
    @extend_schema(
        parameters=[
            OpenApiParameter(
                name="category",
                description="Kategori slug'ı; boş bırakılırsa genel Top 10.",
                required=False,
                type=str,
            )
        ],
        responses={200: ScoreboardEntrySerializer(many=True)},
    )
    def get(self, request):
        queryset = Scoreboard.objects.select_related("category").all()
        category_slug = request.query_params.get("category")
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)

        entries = queryset.order_by("-score", "created_at", "id")[
            :SCOREBOARD_LIMIT
        ]
        results = []
        for rank, entry in enumerate(entries, start=1):
            item = ScoreboardEntrySerializer(entry).data
            results.append({"rank": rank, **item})
        return Response(results)
