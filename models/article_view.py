from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.database import Base, CreatedAtMixin

if TYPE_CHECKING:
    from models.article import Article


class ArticleView(CreatedAtMixin, Base):
    __tablename__ = "article_views"

    id: Mapped[int] = mapped_column(primary_key=True)
    article_id: Mapped[int] = mapped_column(
        ForeignKey("articles.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    article: Mapped[Article] = relationship(back_populates="views")
