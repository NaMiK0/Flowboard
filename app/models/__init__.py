"""ORM models package.

Importing every model here ensures they are all registered on ``Base.metadata``
before Alembic autogeneration or ``create_all`` runs.
"""

from app.models.board import Board, BoardMember, BoardRole, Column
from app.models.card import Card, card_assignees
from app.models.comment import Comment
from app.models.user import User

__all__ = [
    "Board",
    "BoardMember",
    "BoardRole",
    "Column",
    "Card",
    "card_assignees",
    "Comment",
    "User",
]
