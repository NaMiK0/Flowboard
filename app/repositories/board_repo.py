from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.board import Board, BoardMember, Column
from app.repositories.base import BaseRepository


class BoardRepository(BaseRepository[Board]):
    model = Board

    async def get_with_relations(self, board_id: int) -> Board | None:
        """Load a board together with its columns, members and owner."""
        stmt = (
            select(Board)
            .where(Board.id == board_id)
            .options(
                selectinload(Board.columns),
                selectinload(Board.members),
                selectinload(Board.owner),
            )
            # Refresh relations even if this Board is already in the identity map.
            .execution_options(populate_existing=True)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_for_user(self, user_id: int) -> list[Board]:
        """Boards the user owns or is a member of, plus public boards."""
        stmt = (
            select(Board)
            .outerjoin(BoardMember, BoardMember.board_id == Board.id)
            .where(
                (Board.owner_id == user_id)
                | (BoardMember.user_id == user_id)
                | (Board.is_public.is_(True))
            )
            .distinct()
            .order_by(Board.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_member(self, board_id: int, user_id: int) -> BoardMember | None:
        stmt = select(BoardMember).where(
            BoardMember.board_id == board_id,
            BoardMember.user_id == user_id,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_column(self, column_id: int) -> Column | None:
        return await self.session.get(Column, column_id)


class ColumnRepository(BaseRepository[Column]):
    model = Column
