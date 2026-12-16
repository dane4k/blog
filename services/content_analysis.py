import json
import re
from dataclasses import dataclass
from pathlib import Path

from models.enum import Sentiment

WORDS_PATH = Path(__file__).with_name("content_words.json")
WORDS = json.loads(WORDS_PATH.read_text(encoding="utf-8"))

POSITIVE_STEMS = frozenset(WORDS["positive"])
NEGATIVE_STEMS = frozenset(WORDS["negative"])
NEGATIONS = frozenset(WORDS["negations"])
INTENSIFIERS = frozenset(WORDS["intensifiers"])
AGE_MARKERS = {int(age): frozenset(words) for age, words in WORDS["age"].items()}
TOKEN_PATTERN = re.compile(r"[а-яёa-z0-9]+", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class ContentAnalysis:
    sentiment: Sentiment
    score: float
    age_limit: int


class ContentAnalyzer:
    def analyze(self, text: str) -> ContentAnalysis:
        lowered = text.lower()
        tokens = TOKEN_PATTERN.findall(lowered)
        positive = 0.0
        negative = 0.0

        for index, token in enumerate(tokens):
            weight = 1.0
            if index > 0 and tokens[index - 1] in INTENSIFIERS:
                weight = 1.5

            if self._matches(token, POSITIVE_STEMS):
                if self._is_negated(tokens, index):
                    negative += weight
                else:
                    positive += weight
            elif self._matches(token, NEGATIVE_STEMS):
                if self._is_negated(tokens, index):
                    positive += weight
                else:
                    negative += weight

        total = positive + negative
        score = (positive - negative) / total if total else 0.0
        score = round(score, 2)

        if score >= 0.2:
            sentiment = Sentiment.positive
        elif score <= -0.2:
            sentiment = Sentiment.negative
        else:
            sentiment = Sentiment.neutral

        return ContentAnalysis(
            sentiment=sentiment,
            score=score,
            age_limit=self._age_limit(lowered, tokens),
        )

    def _matches(self, token: str, stems: frozenset[str]) -> bool:
        if token in stems:
            return True
        return any(len(stem) >= 4 and token.startswith(stem) for stem in stems)

    def _is_negated(self, tokens: list[str], index: int) -> bool:
        start = max(0, index - 2)
        return any(token in NEGATIONS for token in tokens[start:index])

    def _age_limit(self, text: str, tokens: list[str]) -> int:
        if "18+" in text:
            return 18

        for age in (18, 16, 12, 6):
            markers = AGE_MARKERS[age]
            if any(self._matches(token, markers) for token in tokens):
                return age
        return 0
