from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.board import Column
from app.models.card import Card
from app.repositories.base import BaseRepository


class CardRepository(BaseRepository[Card]):
    model = Card

    async def get_with_relations(self, card_id: int) -> Card | None:
        stmt = (
            select(Card)
            .where(Card.id == card_id)
            .options(
                selectinload(Card.assignees),
                selectinload(Card.column),
                selectinload(Card.comments),
            )
            .execution_options(populate_existing=True)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_in_column(self, column_id: int) -> list[Card]:
        stmt = (
            select(Card)
            .where(Card.column_id == column_id)
            .order_by(Card.position)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def first_position_in_column(self, column_id: int) -> float | None:
        """Smallest position currently in the column (top of the list)."""
        stmt = (
            select(Card.position)
            .where(Card.column_id == column_id)
            .order_by(Card.position)
            .limit(1)
        )
        return await self.session.scalar(stmt)

    async def last_position_in_column(self, column_id: int) -> float | None:
        """Largest position currently in the column (bottom of the list)."""
        stmt = (
            select(Card.position)
            .where(Card.column_id == column_id)
            .order_by(Card.position.desc())
            .limit(1)
        )
        return await self.session.scalar(stmt)

    async def neighbour_positions(
        self, column_id: int, target_position: float, exclude_card_id: int
    ) -> tuple[float | None, float | None]:
        """Return the positions immediately below and above ``target_position``.

        Used to recompute a midpoint when a precise ``target_position`` is not
        supplied by the client.
        """
        prev_stmt = (
            select(Card.position)
            .where(
                Card.column_id == column_id,
                Card.id != exclude_card_id,
                Card.position < target_position,
            )
            .order_by(Card.position.desc())
            .limit(1)
        )
        next_stmt = (
            select(Card.position)
            .where(
                Card.column_id == column_id,
                Card.id != exclude_card_id,
                Card.position > target_position,
            )
            .order_by(Card.position)
            .limit(1)
        )
        prev = await self.session.scalar(prev_stmt)
        nxt = await self.session.scalar(next_stmt)
        return prev, nxt

    async def get_column(self, column_id: int) -> Column | None:
        return await self.session.get(Column, column_id)
