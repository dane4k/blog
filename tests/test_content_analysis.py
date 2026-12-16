import pytest

from models import Sentiment
from services.content_analysis import ContentAnalyzer


@pytest.fixture
def analyzer() -> ContentAnalyzer:
    return ContentAnalyzer()


def test_positive_text(analyzer):
    result = analyzer.analyze("Отличная статья, очень полезно")

    assert result.sentiment == Sentiment.positive
    assert result.score > 0


def test_negative_text(analyzer):
    result = analyzer.analyze("Ужасный сервис. одни ошибки и плохая поддержка.")

    assert result.sentiment == Sentiment.negative
    assert result.score < 0


def test_neutral_text(analyzer):
    result = analyzer.analyze("Нейтральный отзыв. Спокойный.")

    assert result.sentiment == Sentiment.neutral
    assert result.score == 0
    assert result.age_limit == 0


def test_negation_changes_sentiment(analyzer):
    result = analyzer.analyze("Это не плохо, это отлично")

    assert result.sentiment == Sentiment.positive


def test_english_words_are_supported(analyzer):
    result = analyzer.analyze("wonderful product thx")

    assert result.sentiment == Sentiment.positive
    assert result.score == 1


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Текст c казино и азартными играми", 18),
        ("Статья про автомобили и мотоциклы", 16),
        ("История про войну и опасность, риск", 12),
        ("Дети поссорились и обиделись", 6),
        ("Заметка о книгах и музыке", 0),
    ],
)
def test_age_limit_markers(analyzer, text, expected):
    assert analyzer.analyze(text).age_limit == expected


def test_explicit_age_marker(analyzer):
    assert analyzer.analyze("Только для 18+").age_limit == 18


def test_highest_age_marker_wins(analyzer):
    result = analyzer.analyze("Текст про войну, мотоциклы и казино, риск")

    assert result.age_limit == 18
