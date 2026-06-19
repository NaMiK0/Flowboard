from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Column as SAColumn
from sqlalchemy import ForeignKey, String, Table, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.board import Column
    from app.models.comment import Comment
    from app.models.user import User


card_assignees = Table(
    "card_assignees",
    Base.metadata,
    SAColumn(
        "card_id",
        ForeignKey("cards.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    SAColumn(
        "user_id",
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class Card(Base, TimestampMixin):
    __tablename__ = "cards"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)

    # Fractional position enabling O(1) drag-and-drop reordering.
    position: Mapped[float] = mapped_column(nullable=False, default=0.0)

    column_id: Mapped[int] = mapped_column(
        ForeignKey("columns.id", ondelete="CASCADE"), index=True, nullable=False
    )
    created_by_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    column: Mapped[Column] = relationship(back_populates="cards")
    assignees: Mapped[list[User]] = relationship(
        secondary=card_assignees,
        back_populates="assigned_cards",
    )
    comments: Mapped[list[Comment]] = relationship(
        back_populates="card",
        cascade="all, delete-orphan",
        order_by="Comment.created_at",
    )

    def __repr__(self) -> str:
        return f"<Card id={self.id} title={self.title!r} position={self.position}>"
