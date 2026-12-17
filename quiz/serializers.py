from rest_framework import serializers

from .models import Category, Question, Scoreboard


class CategorySerializer(serializers.ModelSerializer):
    question_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "color_hex",
            "icon",
            "question_count",
        ]


class QuestionPublicSerializer(serializers.ModelSerializer):
    """Question representation sent to clients; hides correct_option."""

    options = serializers.DictField(read_only=True)

    class Meta:
        model = Question
        fields = ["id", "text", "options"]
        read_only_fields = fields


class StartSessionSerializer(serializers.Serializer):
    category_slug = serializers.CharField(max_length=100)


class AnswerSerializer(serializers.Serializer):
    question_id = serializers.IntegerField()
    selected_option = serializers.ChoiceField(
        choices=["A", "B", "C", "D"], allow_null=True
    )


class SubmitScoreSerializer(serializers.Serializer):
    player_name = serializers.CharField(min_length=2, max_length=30)


class ScoreboardEntrySerializer(serializers.ModelSerializer):
    category = serializers.CharField(source="category.name", read_only=True)

    class Meta:
        model = Scoreboard
        fields = ["player_name", "category", "score", "correct_count", "created_at"]
        read_only_fields = fields
