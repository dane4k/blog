from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.database import Base, TimestampMixin
from models.enum import (
    ArticleStatus,
    CommentStatus,
    Sentiment,
    enum_type,
)

if TYPE_CHECKING:
    from models.article_view import ArticleView
    from models.category import Category
    from models.comment import Comment
    from models.like import Like
    from models.user import User


class Article(TimestampMixin, Base):
    __tablename__ = "articles"
    __table_args__ = (
        CheckConstraint(
            "age_limit IN (0, 6, 12, 16, 18)",
            name="age_limit_values",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[str | None] = mapped_column(String(500))
    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    author_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    status: Mapped[ArticleStatus] = mapped_column(
        enum_type(ArticleStatus, "article_status"),
        default=ArticleStatus.draft,
        nullable=False,
    )
    sentiment: Mapped[Sentiment] = mapped_column(
        enum_type(Sentiment, "sentiment"),
        default=Sentiment.neutral,
        nullable=False,
    )
    sentiment_score: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        server_default=text("0"),
        nullable=False,
    )
    age_limit: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default=text("0"),
        nullable=False,
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime())

    author: Mapped[User] = relationship(back_populates="articles")
    category: Mapped[Category] = relationship(back_populates="articles")
    comments: Mapped[list[Comment]] = relationship(
        back_populates="article",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    likes: Mapped[list[Like]] = relationship(
        back_populates="article",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    views: Mapped[list[ArticleView]] = relationship(
        back_populates="article",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    @property
    def views_count(self) -> int:
        return len(self.views)

    @property
    def likes_count(self) -> int:
        return len(self.likes)

    @property
    def comments_count(self) -> int:
        return sum(1 for comment in self.comments if comment.status == CommentStatus.approved)
