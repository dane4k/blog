from enum import Enum, IntEnum

from sqlalchemy import Enum as SAEnum


class UserRole(str, Enum):
    reader = "reader"
    author = "author"
    moderator = "moderator"
    admin = "admin"


class ArticleStatus(str, Enum):
    draft = "draft"
    published = "published"


class Sentiment(str, Enum):
    positive = "positive"
    neutral = "neutral"
    negative = "negative"


class CommentStatus(str, Enum):
    pending = "pending"
    approved = "approved"
    rejected = "rejected"


class AgeLimit(IntEnum):
    zero = 0
    six = 6
    twelve = 12
    sixteen = 16
    eighteen = 18


def enum_type(enum_class: type[Enum], name: str) -> SAEnum:
    return SAEnum(
        enum_class,
        name=name,
        native_enum=False,
        length=20,
        values_callable=lambda enum: [item.value for item in enum],
    )
