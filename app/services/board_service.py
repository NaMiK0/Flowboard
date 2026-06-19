from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas.board import (
    BoardCreate,
    BoardMemberAdd,
    BoardUpdate,
    ColumnCreate,
)
from app.core.exceptions import ConflictError, NotFoundError
from app.models.board import Board, BoardMember, BoardRole, Column
from app.models.user import User
from app.repositories.board_repo import BoardRepository, ColumnRepository
from app.services.permissions import effective_role, require_role

_DEFAULT_COLUMNS = ["To Do", "In Progress", "Done"]
# Spacing between integer-ish positions so fractional inserts have room.
POSITION_STEP = 1000.0


class BoardService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.boards = BoardRepository(session)
        self.columns = ColumnRepository(session)

    # ----- helpers ---------------------------------------------------------

    async def _get_board_or_404(self, board_id: int) -> Board:
        board = await self.boards.get_with_relations(board_id)
        if board is None:
            raise NotFoundError("Board not found")
        return board

    async def _role_for(self, board: Board, user_id: int) -> BoardRole | None:
        member = next((m for m in board.members if m.user_id == user_id), None)
        return effective_role(board, user_id, member)

    async def get_board_checked(
        self, board_id: int, user: User, minimum: BoardRole = BoardRole.VIEWER
    ) -> Board:
        """Fetch a board and assert the user holds at least ``minimum`` role."""
        board = await self._get_board_or_404(board_id)
        require_role(await self._role_for(board, user.id), minimum)
        return board

    # ----- boards ----------------------------------------------------------

    async def create_board(self, data: BoardCreate, owner: User) -> Board:
        board = Board(
            title=data.title,
            description=data.description,
            is_public=data.is_public,
            owner_id=owner.id,
        )
        for index, name in enumerate(_DEFAULT_COLUMNS):
            board.columns.append(Column(title=name, position=index * POSITION_STEP))
        self.session.add(board)
        await self.session.commit()
        return await self._get_board_or_404(board.id)

    async def list_boards(self, user: User) -> list[Board]:
        return await self.boards.list_for_user(user.id)

    async def update_board(
        self, board_id: int, data: BoardUpdate, user: User
    ) -> Board:
        board = await self.get_board_checked(board_id, user, BoardRole.ADMIN)
        await self.boards.update(
            board, **data.model_dump(exclude_unset=True)
        )
        await self.session.commit()
        return await self._get_board_or_404(board.id)

    async def delete_board(self, board_id: int, user: User) -> None:
        board = await self._get_board_or_404(board_id)
        # Only the owner may delete a board.
        if board.owner_id != user.id:
            require_role(None, BoardRole.ADMIN)  # always raises
        await self.boards.delete(board)
        await self.session.commit()

    # ----- members ---------------------------------------------------------

    async def add_member(
        self, board_id: int, data: BoardMemberAdd, user: User
    ) -> BoardMember:
        board = await self.get_board_checked(board_id, user, BoardRole.ADMIN)
        if data.user_id == board.owner_id:
            raise ConflictError("The owner is already an implicit board admin")
        target = await self.session.get(User, data.user_id)
        if target is None:
            raise NotFoundError("User to add not found")
        if await self.boards.get_member(board_id, data.user_id):
            raise ConflictError("User is already a member of this board")

        member = BoardMember(board_id=board_id, user_id=data.user_id, role=data.role)
        self.session.add(member)
        await self.session.commit()
        await self.session.refresh(member, ["user"])
        return member

    async def remove_member(self, board_id: int, user_id: int, user: User) -> None:
        await self.get_board_checked(board_id, user, BoardRole.ADMIN)
        member = await self.boards.get_member(board_id, user_id)
        if member is None:
            raise NotFoundError("Member not found")
        await self.session.delete(member)
        await self.session.commit()

    # ----- columns ---------------------------------------------------------

    async def create_column(
        self, board_id: int, data: ColumnCreate, user: User
    ) -> Column:
        board = await self.get_board_checked(board_id, user, BoardRole.EDITOR)
        position = data.position
        if position is None:
            position = (len(board.columns)) * POSITION_STEP
        column = Column(title=data.title, position=position, board_id=board_id)
        self.session.add(column)
        await self.session.commit()
        await self.session.refresh(column)
        return column
