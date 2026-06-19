from fastapi import BackgroundTasks
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas.card import (
    CardCreate,
    CardMove,
    CardUpdate,
    CommentCreate,
)
from app.core.exceptions import NotFoundError
from app.core.tasks import send_assignee_email
from app.models.board import BoardRole, Column
from app.models.card import Card
from app.models.comment import Comment
from app.models.user import User
from app.repositories.card_repo import CardRepository
from app.services.board_service import POSITION_STEP, BoardService

# Smallest allowed gap between two adjacent positions before we rebalance the
# column. Float precision is finite, so repeated midpoint inserts eventually
# collapse — rebalancing restores headroom.
_MIN_GAP = 1e-4


class CardService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.cards = CardRepository(session)
        self.board_service = BoardService(session)

    # ----- helpers ---------------------------------------------------------

    async def _get_column_or_404(self, column_id: int) -> Column:
        column = await self.session.get(Column, column_id)
        if column is None:
            raise NotFoundError("Column not found")
        return column

    async def _get_card_or_404(self, card_id: int) -> Card:
        card = await self.cards.get_with_relations(card_id)
        if card is None:
            raise NotFoundError("Card not found")
        return card

    async def _check_board_access(
        self, column: Column, user: User, minimum: BoardRole
    ) -> None:
        await self.board_service.get_board_checked(column.board_id, user, minimum)

    async def _load_users(self, user_ids: list[int]) -> list[User]:
        if not user_ids:
            return []
        result = await self.session.execute(
            select(User).where(User.id.in_(user_ids))
        )
        return list(result.scalars().all())

    async def _board_title(self, column: Column) -> str:
        board = await self.board_service._get_board_or_404(column.board_id)
        return board.title

    def _notify_new_assignees(
        self,
        background_tasks: BackgroundTasks,
        new_assignees: list[User],
        card_title: str,
        board_title: str,
    ) -> None:
        for assignee in new_assignees:
            background_tasks.add_task(
                send_assignee_email,
                email=assignee.email,
                card_title=card_title,
                board_title=board_title,
            )

    # ----- CRUD ------------------------------------------------------------

    async def create_card(
        self, data: CardCreate, user: User, background_tasks: BackgroundTasks
    ) -> Card:
        column = await self._get_column_or_404(data.column_id)
        await self._check_board_access(column, user, BoardRole.EDITOR)

        last = await self.cards.last_position_in_column(column.id)
        position = (last + POSITION_STEP) if last is not None else POSITION_STEP

        assignees = await self._load_users(data.assignee_ids)
        card = Card(
            title=data.title,
            description=data.description,
            column_id=column.id,
            created_by_id=user.id,
            position=position,
            assignees=assignees,
        )
        self.session.add(card)
        await self.session.commit()

        if assignees:
            self._notify_new_assignees(
                background_tasks, assignees, card.title, await self._board_title(column)
            )
        return await self._get_card_or_404(card.id)

    async def get_card(self, card_id: int, user: User) -> Card:
        card = await self._get_card_or_404(card_id)
        column = await self._get_column_or_404(card.column_id)
        await self._check_board_access(column, user, BoardRole.VIEWER)
        return card

    async def update_card(
        self,
        card_id: int,
        data: CardUpdate,
        user: User,
        background_tasks: BackgroundTasks,
    ) -> Card:
        card = await self._get_card_or_404(card_id)
        column = await self._get_column_or_404(card.column_id)
        await self._check_board_access(column, user, BoardRole.EDITOR)

        if data.title is not None:
            card.title = data.title
        if data.description is not None:
            card.description = data.description

        new_assignees: list[User] = []
        if data.assignee_ids is not None:
            existing_ids = {u.id for u in card.assignees}
            desired = await self._load_users(data.assignee_ids)
            card.assignees = desired
            # Notify only users who are newly added.
            new_assignees = [u for u in desired if u.id not in existing_ids]

        await self.session.commit()

        if new_assignees:
            self._notify_new_assignees(
                background_tasks, new_assignees, card.title, await self._board_title(column)
            )
        return await self._get_card_or_404(card.id)

    async def delete_card(self, card_id: int, user: User) -> None:
        card = await self._get_card_or_404(card_id)
        column = await self._get_column_or_404(card.column_id)
        await self._check_board_access(column, user, BoardRole.EDITOR)
        await self.session.delete(card)
        await self.session.commit()

    # ----- drag & drop -----------------------------------------------------

    async def move_card(self, card_id: int, data: CardMove, user: User) -> Card:
        """Move a card to another column / position using fractional indexing.

        The heavy O(n) "renumber everything" approach is avoided: in the common
        case this is a single-row UPDATE. Positions only get renumbered when
        adjacent floats collide (``_rebalance``).
        """
        card = await self._get_card_or_404(card_id)
        dest_column = await self._get_column_or_404(data.column_id)
        await self._check_board_access(dest_column, user, BoardRole.EDITOR)

        new_position = await self._resolve_position(
            dest_column.id, data.target_position, exclude_card_id=card.id
        )

        card.column_id = dest_column.id
        card.position = new_position
        await self.session.flush()

        if await self._needs_rebalance(dest_column.id):
            await self._rebalance(dest_column.id)

        await self.session.commit()
        return await self._get_card_or_404(card.id)

    async def _resolve_position(
        self, column_id: int, target_position: float | None, exclude_card_id: int
    ) -> float:
        """Compute the stored position for a move.

        * ``target_position is None``  -> append to the end of the column.
        * otherwise -> place at the midpoint between the cards immediately
          below and above ``target_position`` (index_new = (prev + next) / 2).
        """
        if target_position is None:
            last = await self.cards.last_position_in_column(column_id)
            return (last + POSITION_STEP) if last is not None else POSITION_STEP

        prev, nxt = await self.cards.neighbour_positions(
            column_id, target_position, exclude_card_id
        )
        if prev is None and nxt is None:
            return POSITION_STEP
        if prev is None:  # moved to the very top
            return nxt - POSITION_STEP
        if nxt is None:  # moved to the very bottom
            return prev + POSITION_STEP
        return (prev + nxt) / 2

    async def _needs_rebalance(self, column_id: int) -> bool:
        cards = await self.cards.list_in_column(column_id)
        for earlier, later in zip(cards, cards[1:]):
            if (later.position - earlier.position) < _MIN_GAP:
                return True
        return False

    async def _rebalance(self, column_id: int) -> None:
        """Re-space every card in the column with even integer gaps."""
        cards = await self.cards.list_in_column(column_id)
        for index, card in enumerate(cards, start=1):
            card.position = index * POSITION_STEP
        await self.session.flush()

    # ----- comments --------------------------------------------------------

    async def add_comment(
        self, card_id: int, data: CommentCreate, user: User
    ) -> Comment:
        card = await self._get_card_or_404(card_id)
        column = await self._get_column_or_404(card.column_id)
        # Any member who can view the board may comment.
        await self._check_board_access(column, user, BoardRole.VIEWER)

        comment = Comment(content=data.content, card_id=card_id, author_id=user.id)
        self.session.add(comment)
        await self.session.commit()
        await self.session.refresh(comment)
        return comment
